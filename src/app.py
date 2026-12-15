"""
app.py – Streamlit aplikácia: chat nad PDF + ontológiou počítačového e-shopu.

Spustenie:  streamlit run src/app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
from ontology import get_ontology, pretty  # noqa: E402

st.set_page_config(page_title="RAG + ontológia | PC e-shop", page_icon="🖥️", layout="wide")

MODES = {
    "RAG + ontológia": "onto",
    "Čistý RAG": "plain",
    "Porovnanie (oba naraz)": "both",
}

EXAMPLES = [
    "Koľko stojí RTX 4090 a koľko má CUDA jadier?",
    "Aké úložiská máte v ponuke a aká je ich záruka?",
    "Čo obsahuje zostava Alienware Aurora R16?",
    "Ktoré produkty sú novinky?",
    "Akú rýchlosť čítania má Samsung 990 Pro?",
    "Aké pamäte podporuje server PowerEdge T160?",
    "S čím je kompatibilná pamäť Kingston Fury Beast?",
    "Aký je pomer strán a obnovovacia frekvencia monitora LG UltraGear?",
]


@st.cache_resource(show_spinner="Načítavam ontológiu a vektorovú databázu…")
def load_rag():
    from rag import RAG
    return RAG()


def status():
    import ollama
    ok_ollama, models = False, []
    try:
        models = [m.model for m in ollama.Client(host=config.OLLAMA_HOST).list().models]
        ok_ollama = True
    except Exception:
        pass
    return ok_ollama, models


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.header("⚙️ Nastavenia")
    mode_label = st.radio("Režim", list(MODES), index=0)
    mode = MODES[mode_label]
    k = st.slider("Počet úryvkov (top-k)", 2, 10, config.TOP_K)
    st.divider()
    ok, models = status()
    st.caption("Stav systému")
    st.write(("✅" if ok else "❌") + " Ollama server")
    for m in (config.LLM_MODEL, config.EMBED_MODEL):
        present = any(x.startswith(m) for x in models)
        st.write(("✅" if present else "❌") + f" model `{m}`")
    if not ok:
        st.error("Spusti Ollamu (aplikácia Ollama alebo `ollama serve`).")
    if st.button("🗑️ Vymazať chat"):
        st.session_state.messages = []

tab_chat, tab_onto, tab_docs, tab_about = st.tabs(["💬 Chat", "🧩 Ontológia", "📄 Dokumenty", "ℹ️ Ako to funguje"])


# --------------------------------------------------------------------- chat
def render_details(r):
    if r.use_ontology:
        with st.expander(f"🧩 Ontológia: {len(r.entities)} entít, {len(r.facts)} faktov"):
            if r.entities:
                st.markdown("**Rozpoznané entity:** " + ", ".join(
                    f"`{e.name}` ({'jedinec' if e.kind == 'individual' else 'trieda'}, „{e.matched_text}“)"
                    for e in r.entities))
            st.markdown("**Rozšírený dotaz:** " + r.expanded_query)
            if r.related:
                st.markdown("**Entity pre filter/boost:** " + ", ".join(pretty(x) for x in r.related))
            for f in r.facts:
                st.markdown(f"- {f}")
    with st.expander(f"📄 Zdroje ({len(r.chunks)} úryvkov)"):
        for i, c in enumerate(r.chunks, 1):
            badge = " 🏷️ entita" if c.boosted else ""
            st.markdown(f"**[{i}] {c.source}, str. {c.page}** — podobnosť {c.score:.2f}{badge}")
            st.caption(c.text[:700] + ("…" if len(c.text) > 700 else ""))


def answer(rag, question, use_onto, container):
    with container:
        stream, r = rag.stream(question, use_ontology=use_onto, k=k)
        text = st.write_stream(stream)
        render_details(r)
    return text, r


with tab_chat:
    st.title("🖥️ Asistent počítačového e-shopu")
    st.caption("RAG nad PDF dokumentmi výrobcov, prepojený s OWL ontológiou e-shopu · lokálne LLM cez Ollama")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    cols = st.columns(4)
    clicked = None
    for i, ex in enumerate(EXAMPLES):
        if cols[i % 4].button(ex, key=f"ex{i}", use_container_width=True):
            clicked = ex

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    question = st.chat_input("Opýtaj sa na produkt, kategóriu, ceny, parametre…") or clicked
    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        try:
            rag = load_rag()
        except Exception as e:
            st.error(f"Index nie je pripravený ({e}). Spusti najprv `python src/ingest.py`.")
            st.stop()
        with st.chat_message("assistant"):
            if mode == "both":
                c1, c2 = st.columns(2)
                c1.subheader("Čistý RAG")
                c2.subheader("RAG + ontológia")
                t1, _ = answer(rag, question, False, c1)
                t2, _ = answer(rag, question, True, c2)
                content = f"**Čistý RAG:**\n\n{t1}\n\n---\n**RAG + ontológia:**\n\n{t2}"
            else:
                content, _ = answer(rag, question, mode == "onto", st.container())
        st.session_state.messages.append({"role": "assistant", "content": content})

# ---------------------------------------------------------------- ontológia
with tab_onto:
    onto = get_ontology()
    st.subheader("Katalóg produktov (jedince ontológie + odvodené triedy)")
    st.dataframe(pd.DataFrame(onto.catalog_rows()), use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Hierarchia tried")

        def tree(cls, depth=0):
            n = len(onto.instances(cls))
            lines = [f"{'  ' * depth}- **{cls}**" + (f" ({n} jedincov)" if n else "")]
            for ch in sorted(onto.children.get(cls, ())):
                lines += tree(ch, depth + 1)
            return lines

        roots = [c for c in onto.classes if not onto.parents.get(c)]
        st.markdown("\n".join(sum((tree(r) for r in sorted(roots)), [])))
    with c2:
        st.subheader("Definované triedy (pravidlá pre odvodzovanie)")
        for d in onto.defined:
            conds = " ∧ ".join(f"{c.prop.split('#')[-1]} {c.facet} {c.value}" for c in d.conditions)
            st.markdown(f"- **{d.name}** ≡ {d.base} ∧ {conds}")
        st.subheader("Výrobcovia")
        st.dataframe(pd.DataFrame([{
            "výrobca": pretty(v), "krajina": onto.data[v].get("KrajinaVyrobcu"),
            "produkty": ", ".join(pretty(p) for p in sorted(onto.obj[v].get("JeVyrobcomProduktu", ())))}
            for v in onto.instances("Vyrobca")]), hide_index=True, use_container_width=True)

    st.subheader("SPARQL konzola")
    default_q = """SELECT ?produkt ?typ ?vyrobca ?cena WHERE {
  ?produkt a ?typ ; :MaVyrobcu ?vyrobca .
  OPTIONAL { ?produkt :Cena ?cena }
  ?typ rdfs:subClassOf* :Komponent .
} ORDER BY DESC(?cena)"""
    q = st.text_area("Dotaz (prefix `:` = ontológia e-shopu)", default_q, height=150)
    if st.button("Spustiť SPARQL"):
        try:
            rows = onto.sparql(q)
            st.dataframe(pd.DataFrame([[str(v).split("#")[-1] if v is not None else "" for v in row] for row in rows],
                                      columns=[str(v) for v in rows[0].labels] if rows else None),
                         hide_index=True, use_container_width=True)
        except Exception as e:
            st.error(str(e))

# ---------------------------------------------------------------- dokumenty
with tab_docs:
    st.subheader("Indexované PDF")
    try:
        rag = load_rag()
        metas = rag.col.get(include=["metadatas"])["metadatas"]
        df = pd.DataFrame(metas)
        summary = df.groupby("source").agg(chunky=("page", "size"), strany=("page", "max"),
                                           entity=("entities", lambda s: ", ".join(sorted({e for x in s for e in x.split('|') if e}))[:200]))
        st.dataframe(summary, use_container_width=True)
        st.caption(f"Spolu {len(df)} chunkov v kolekcii `{config.COLLECTION}` (ChromaDB, kosínusová vzdialenosť, embeddingy `{config.EMBED_MODEL}`).")
    except Exception as e:
        st.warning(f"Index ešte neexistuje: {e}. Spusti `python src/ingest.py`.")
        st.write(sorted(p.name for p in config.PDF_DIR.glob("*.pdf")))

# -------------------------------------------------------------- o aplikácii
with tab_about:
    st.markdown(f"""
### Architektúra
1. **Indexovanie** (`ingest.py`): PDF → text po stranách (PyMuPDF) → chunky ~{config.CHUNK_CHARS} znakov s prekryvom {config.CHUNK_OVERLAP}
   → každý chunk sa **označí jedincami z ontológie**, ktoré spomína → embedding `{config.EMBED_MODEL}` → ChromaDB.
2. **Otázka** (`rag.py`):
   - **rozpoznanie entít** (jedince aj triedy z ontológie, odolné voči skloňovaniu a diakritike),
   - **fakty z ontológie** – typ, hierarchia, výrobca, cena, rok, **odvodená** cenová trieda / novinka, zloženie, kompatibilita,
   - **rozšírenie dotazu** o podtriedy a jedince (napr. „úložiská“ → SSD, HDD, Samsung 990 Pro, WD Red Plus),
   - **vyhľadávanie** vo vektorovej DB + **filter/zvýhodnenie** chunkov podľa metadát entít,
   - **LLM** `{config.LLM_MODEL}` dostane fakty + úryvky a odpovie s citáciami.
3. **Režim porovnania** ukáže, čo pridáva ontológia oproti čistému RAG.
""")
