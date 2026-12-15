"""
rag.py – vyhľadávanie (retrieval) + zostavenie promptu + volanie LLM.

Dva režimy:
  * čistý RAG       – otázka -> embedding -> top-k chunkov -> LLM
  * RAG + ontológia – otázka -> entity z ontológie -> fakty (SPARQL/odvodzovanie)
                      -> rozšírený dotaz + filter/boost podľa metadát entít -> top-k -> LLM
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

import chromadb
import ollama

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
from ontology import Entity, get_ontology, pretty  # noqa: E402

_BASE = """Si asistent počítačového e-shopu. Odpovedáš VŽDY po slovensky, vecne a stručne.
Pravidlá:
- Odpovedaj IBA na základe poskytnutého kontextu. Ak odpoveď v kontexte nie je, povedz to otvorene („V dostupných podkladoch to nie je uvedené.“) a nič si nevymýšľaj.
- Technické parametre (výkon, rýchlosti, rozmery, záruka, spotreba…) ber z úryvkov dokumentov a cituj ich v tvare [1], [2] podľa čísla úryvku.
- Dokumenty sú v angličtine – odpoveď napíš po slovensky, čísla a jednotky prevezmi presne."""
_ONTO_RULES = """
- Sekcia „FAKTY Z ONTOLÓGIE“ obsahuje overené údaje e-shopu: cena v e-shope, rok vydania, výrobca, typ produktu, cenová kategória, novinka, zloženie zostáv a kompatibilita. Tieto údaje majú prednosť pred dokumentmi. Fakt z ontológie označ [ontológia].
- Ak sa otázka pýta na zoznam („ktoré produkty…“, „aké … máte“), vymenuj VŠETKY zodpovedajúce položky z faktov ontológie."""
SYSTEM_PROMPT = _BASE + _ONTO_RULES          # RAG + ontológia
SYSTEM_PROMPT_PLAIN = _BASE                  # čistý RAG


@dataclass
class Chunk:
    text: str
    source: str
    page: int
    score: float
    entities: list[str]
    boosted: bool = False


@dataclass
class Retrieval:
    question: str
    use_ontology: bool
    chunks: list[Chunk]
    entities: list[Entity] = field(default_factory=list)
    facts: list[str] = field(default_factory=list)
    related: list[str] = field(default_factory=list)
    expanded_query: str = ""


class RAG:
    def __init__(self):
        self.onto = get_ontology()
        self.llm = ollama.Client(host=config.OLLAMA_HOST)
        self.db = chromadb.PersistentClient(path=str(config.DB_DIR))
        self.col = self.db.get_collection(config.COLLECTION)

    # ------------------------------------------------------------ retrieval
    def _embed(self, text: str) -> list[float]:
        return self.llm.embed(model=config.EMBED_MODEL, input=[text])["embeddings"][0]

    def _query(self, vec, n, where=None) -> list[Chunk]:
        res = self.col.query(query_embeddings=[vec], n_results=n, where=where,
                             include=["documents", "metadatas", "distances"])
        out = []
        for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
            out.append(Chunk(doc, meta["source"], meta["page"], 1 - dist,
                             [e for e in meta.get("entities", "").split("|") if e]))
        return out

    def retrieve(self, question: str, use_ontology: bool = True, k: int = config.TOP_K) -> Retrieval:
        if not use_ontology:
            chunks = self._query(self._embed(question), k)
            return Retrieval(question, False, chunks, expanded_query=question)

        entities = self.onto.find_entities(question)
        facts = self.onto.facts_for(entities)
        related, terms = self.onto.expand(entities)
        expanded = question + (" | " + ", ".join(terms) if terms else "")
        vec = self._embed(expanded)

        candidates: dict[tuple, Chunk] = {}
        for c in self._query(vec, k * 3):
            candidates[(c.source, c.page, c.text[:50])] = c
        # filtrované vyhľadávanie podľa metadát: pre každú entitu zvlášť, aby jedna neprevalcovala ostatné
        per_entity = k * 2 if len(related) == 1 else 2
        for ent in related[:8]:
            try:
                for c in self._query(vec, per_entity, where={f"ent_{ent}": True}):
                    candidates.setdefault((c.source, c.page, c.text[:50]), c)
            except Exception:
                pass  # žiadny chunk s danou entitou
        rel = set(related)
        for c in candidates.values():
            if rel & set(c.entities):
                c.score += config.ENTITY_BOOST
                c.boosted = True
        ranked = sorted(candidates.values(), key=lambda c: -c.score)
        if len(rel) > 1:
            # otázka sa týka viacerých produktov -> rozmanitosť: každá entita dostane najprv 1 najlepší úryvok
            diverse, covered = [], set()
            for c in ranked:
                new = (rel & set(c.entities)) - covered
                if new:
                    diverse.append(c)
                    covered |= new
            ranked = diverse + [c for c in ranked if c not in diverse]
        chunks = ranked[:k]
        return Retrieval(question, True, chunks, entities, facts, related, expanded)

    # --------------------------------------------------------------- prompt
    @staticmethod
    def build_messages(r: Retrieval) -> list[dict]:
        parts = []
        if r.use_ontology:
            if r.facts:
                parts.append("FAKTY Z ONTOLÓGIE:\n" + "\n".join(f"- {f}" for f in r.facts))
            else:
                parts.append("FAKTY Z ONTOLÓGIE: (v otázke sa nenašla žiadna entita z ontológie)")
        docs = "\n\n".join(f"[{i}] (zdroj: {c.source}, strana {c.page})\n{c.text}" for i, c in enumerate(r.chunks, 1))
        parts.append("ÚRYVKY Z DOKUMENTOV:\n" + (docs or "(žiadne)"))
        cite = "Za každé tvrdenie daj citáciu [číslo úryvku]" + (" alebo [ontológia]" if r.use_ontology else "") + "."
        user = "\n\n".join(parts) + f"\n\nOTÁZKA: {r.question}\n\n(Odpovedz po slovensky. {cite})"
        system = SYSTEM_PROMPT if r.use_ontology else SYSTEM_PROMPT_PLAIN
        return [{"role": "system", "content": system}, {"role": "user", "content": user}]

    # ------------------------------------------------------------------ LLM
    def _stream_tokens(self, r: Retrieval) -> Iterator[str]:
        opts = {"temperature": config.TEMPERATURE, "num_ctx": config.NUM_CTX,
                "repeat_penalty": config.REPEAT_PENALTY, "repeat_last_n": config.REPEAT_LAST_N,
                "num_predict": config.MAX_TOKENS}
        msgs = self.build_messages(r)
        text = ""
        for part in self.llm.chat(model=config.LLM_MODEL, messages=msgs, stream=True, options=opts):
            piece = part["message"]["content"]
            text += piece
            yield piece
            if is_looping(text):
                # zatvorením streamu Ollama prestane generovať
                yield LOOP_NOTE
                return

    def generate(self, r: Retrieval, stream: bool = False):
        if stream:
            return self._stream_tokens(r)
        return strip_loop("".join(self._stream_tokens(r)))

    def ask(self, question: str, use_ontology: bool = True, k: int = config.TOP_K) -> tuple[str, Retrieval]:
        r = self.retrieve(question, use_ontology, k)
        return self.generate(r), r

    def stream(self, question: str, use_ontology: bool = True, k: int = config.TOP_K) -> tuple[Iterator[str], Retrieval]:
        r = self.retrieve(question, use_ontology, k)
        return self.generate(r, stream=True), r


LOOP_NOTE = "\n\n*(Odpoveď bola skrátená – model sa začal opakovať.)*"


def is_looping(text: str, window: int = 80) -> bool:
    """True, ak sa koniec textu skladá z tej istej skupiny 1–8 slov zopakovanej viackrát za sebou."""
    words = text.split()[-window:]
    for n in range(1, 9):
        reps = 6 if n <= 3 else 4
        if len(words) < n * reps:
            break
        tail = words[-n * reps:]
        gram = tail[-n:]
        if all(tail[i:i + n] == gram for i in range(0, len(tail), n)):
            return True
    return False


def strip_loop(text: str) -> str:
    """Pri neprúdovej odpovedi odstráni zopakovaný chvost (ponechá jeden výskyt)."""
    if not text.endswith(LOOP_NOTE):
        return text
    body = text[: -len(LOOP_NOTE)].split(" ")
    while len(body) > 1 and body[-1] == body[-2]:
        body.pop()
    return " ".join(body) + LOOP_NOTE


def sources_md(r: Retrieval) -> str:
    return "\n".join(f"[{i}] {c.source}, str. {c.page} (podobnosť {c.score:.2f}{', +entita' if c.boosted else ''})"
                     for i, c in enumerate(r.chunks, 1))


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "Koľko stojí RTX 4090 a koľko má CUDA jadier?"
    rag = RAG()
    for mode in (False, True):
        ans, r = rag.ask(q, use_ontology=mode)
        print(f"\n===== {'RAG + ONTOLÓGIA' if mode else 'ČISTÝ RAG'} =====")
        if mode:
            print("Entity:", [pretty(e.name) for e in r.entities])
            print("Rozšírený dotaz:", r.expanded_query)
        print(sources_md(r))
        print("\n" + ans)
