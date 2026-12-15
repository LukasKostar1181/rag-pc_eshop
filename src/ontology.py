"""
ontology.py – práca s ontológiou počítačového e-shopu.

Čo modul robí:
  1. načíta OWL (RDF/XML) cez rdflib,
  2. vykoná jednoduché odvodzovanie (rovnaké pravidlá ako HermiT):
       - nadtriedy (rdfs:subClassOf*),
       - definované triedy (owl:equivalentClass s dátovými obmedzeniami Cena / RokVydania)
         -> Nizka/Stredna/Vyssia/Premiova_trieda, Novinka,
       - inverzné vlastnosti (MaVyrobcu <-> JeVyrobcomProduktu),
       - symetrické vlastnosti (JeKompatibilnySo),
     Pravidlá sa NEPÍŠU ručne do kódu – čítajú sa priamo z axiómov ontológie,
  3. rozpozná entity (jedince, triedy) v otázke používateľa,
  4. vráti štruktúrované fakty pre prompt („Fakty z ontológie“),
  5. rozšíri dotaz (query expansion) o podtriedy a jedince.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from rdflib import OWL, RDF, RDFS, XSD, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection

ROOT = Path(__file__).resolve().parent.parent
OWL_PATH = ROOT / "ontology" / "pocitacovy-eshop-v2.owl"
EX = Namespace("http://www.semanticweb.org/lukas/ontologies/2026/9/pocitacovy-eshop#")

# ---------------------------------------------------------------------------
# Ľudské (slovenské) názvy tried – IRI sú bez diakritiky, do promptu dáme pekné názvy
# ---------------------------------------------------------------------------
CLASS_LABELS = {
    "Typ_produktu": "produkt",
    "Pocitac": "počítač",
    "Stolny_pocitac": "stolný počítač",
    "Notebook": "notebook",
    "Server": "server",
    "Komponent": "komponent",
    "Procesor": "procesor",
    "Graficka_karta": "grafická karta",
    "Operacna_pamat": "operačná pamäť (RAM)",
    "Ulozisko": "úložisko",
    "SSD": "SSD disk",
    "HDD": "HDD (pevný disk)",
    "Periferia": "periféria",
    "Monitor": "monitor",
    "Klavesnica": "klávesnica",
    "Mys": "myš",
    "Vyrobca": "výrobca",
    "Cenova_kategoria": "cenová kategória",
    "Dostupne_produkty": "dostupné produkty",
    "Drahe_produkty": "drahé produkty",
    "Nizka_trieda": "nízka cenová trieda (< 300 €)",
    "Stredna_trieda": "stredná cenová trieda (300 – 999 €)",
    "Vyssia_trieda": "vyššia cenová trieda (1000 – 1999 €)",
    "Premiova_trieda": "prémiová trieda (≥ 2000 €)",
    "Novinka": "novinka (rok vydania ≥ 2024)",
}

# Regulárne výrazy na rozpoznanie tried v otázke (text je bez diakritiky a malými písmenami).
# Slovenčina skloňuje, preto sa hľadajú kmene slov.
CLASS_PATTERNS = {
    "Typ_produktu": [r"\bprodukt", r"\btovar", r"\bponuk", r"\bkatalog", r"\be-?shop", r"\bnajdrahs", r"\bnajlacnejs"],
    "Pocitac": [r"\bpocitac", r"\bpc\b", r"\bzostav"],
    "Stolny_pocitac": [r"\bstoln\w* pocitac", r"\bdesktop", r"\bherne?\w* (pc|pocitac|zostav)"],
    "Notebook": [r"\bnotebook", r"\blaptop"],
    "Server": [r"\bserver"],
    "Komponent": [r"\bkomponent", r"\bsucast", r"\bsuciastk"],
    "Procesor": [r"\bprocesor", r"\bcpu\b"],
    "Graficka_karta": [r"\bgrafick\w* kart", r"\bgrafik", r"\bgpu\b"],
    "Operacna_pamat": [r"\boperacn\w* pama", r"\bram\b", r"\bpamat\w*\b", r"\bddr5\b"],
    "Ulozisko": [r"\bulozisk", r"\bdisk"],
    "SSD": [r"\bssd\b", r"\bnvme\b"],
    "HDD": [r"\bhdd\b", r"\bpevn\w* disk", r"\bnas\b"],
    "Periferia": [r"\bperifer"],
    "Monitor": [r"\bmonitor", r"\bdisplej"],
    "Klavesnica": [r"\bklavesnic"],
    "Mys": [r"\bmys(ka|ku|ky|ou|i|e)?\b", r"\bmysk"],
    "Vyrobca": [r"\bvyrobc", r"\bznack"],
    "Cenova_kategoria": [r"\bcenov\w* kategori"],
    "Dostupne_produkty": [r"\bdostupn\w* produkt", r"\blacn"],
    "Drahe_produkty": [r"\bdrah\w* produkt"],
    "Nizka_trieda": [r"\bnizk\w* (cenov\w* )?tried"],
    "Stredna_trieda": [r"\bstredn\w* (cenov\w* )?tried"],
    "Vyssia_trieda": [r"\bvyssi\w* (cenov\w* )?tried"],
    "Premiova_trieda": [r"\bpremiov"],
    "Novinka": [r"\bnovink", r"\bnajnovs"],
}

# Doplnkové aliasy jedincov (okrem názvu odvodeného z IRI)
INDIVIDUAL_ALIASES = {
    "AMD_Ryzen_7_7800X3D": ["Ryzen 7 7800X3D", "7800X3D", "Ryzen 7800X3D"],
    "Intel_Core_i5_14400F": ["Core i5-14400F", "i5-14400F", "i5 14400F", "14400F"],
    "Intel_Core_Ultra_7_155H": ["Core Ultra 7 155H", "Ultra 7 155H", "155H"],
    "Apple_M3_Max": ["M3 Max"],
    "NVIDIA_RTX_4090": ["GeForce RTX 4090", "RTX 4090", "RTX4090", "4090"],
    "AMD_Radeon_RX_7800_XT": ["Radeon RX 7800 XT", "RX 7800 XT", "7800 XT", "7800XT"],
    "Kingston_Fury_Beast_32GB": ["Kingston Fury Beast", "Fury Beast"],
    "Samsung_990_Pro_2TB": ["Samsung 990 Pro", "990 Pro", "990 PRO"],
    "WD_Red_Plus_4TB": ["WD Red Plus", "WD Red", "Western Digital Red"],
    "Dell_XPS_14": ["XPS 14", "XPS14", "XPS 14 9440"],
    "Apple_MacBook_Pro_16": ["MacBook Pro 16", "MacBook Pro", "MacBook"],
    "Alienware_Aurora_R16": ["Aurora R16", "Alienware"],
    "Dell_PowerEdge_T160": ["PowerEdge T160", "PowerEdge", "T160"],
    "LG_UltraGear_27GR95QE": ["UltraGear 27GR95QE", "27GR95QE", "LG UltraGear", "UltraGear"],
    "Logitech_MX_Master_3S": ["MX Master 3S", "MX Master"],
    "Logitech_MX_Keys_S": ["MX Keys S", "MX Keys"],
    "Western_Digital": ["WD"],
    "NVIDIA": ["GeForce"],
}


def normalize(text: str) -> str:
    """Malé písmená, bez diakritiky, pomlčky/podčiarkovníky -> medzera."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower().replace("_", " ").replace("-", " ")
    return re.sub(r"\s+", " ", text).strip()


def local(uri) -> str:
    return str(uri).split("#")[-1]


def pretty(name: str) -> str:
    """IRI lokálne meno -> čitateľný názov (Dell_XPS_14 -> Dell XPS 14)."""
    if name in CLASS_LABELS:
        return CLASS_LABELS[name]
    return name.replace("_", " ")


@dataclass
class Entity:
    name: str            # lokálne meno v IRI, napr. NVIDIA_RTX_4090
    kind: str            # "individual" | "class"
    matched_text: str    # čo sa našlo v otázke


@dataclass
class Condition:
    prop: URIRef
    facet: str           # minInclusive / maxExclusive / ...
    value: int


@dataclass
class DefinedClass:
    name: str
    base: str                                   # pomenovaná trieda v intersectionOf (Typ_produktu)
    conditions: list[Condition] = field(default_factory=list)


class Ontology:
    def __init__(self, path: Path = OWL_PATH):
        self.path = Path(path)
        self.g = Graph()
        self.g.parse(self.path, format="xml")
        self._load_schema()
        self._infer()
        self._build_lexicon()

    # ------------------------------------------------------------------ schéma
    def _load_schema(self):
        g = self.g
        self.classes = sorted(local(c) for c in g.subjects(RDF.type, OWL.Class) if isinstance(c, URIRef))
        self.individuals = sorted(local(i) for i in g.subjects(RDF.type, OWL.NamedIndividual))
        # priame nadtriedy (iba pomenované)
        self.parents: dict[str, set[str]] = {c: set() for c in self.classes}
        for c, p in g.subject_objects(RDFS.subClassOf):
            if isinstance(c, URIRef) and isinstance(p, URIRef):
                self.parents.setdefault(local(c), set()).add(local(p))
        self.children: dict[str, set[str]] = {c: set() for c in self.classes}
        for c, ps in self.parents.items():
            for p in ps:
                self.children.setdefault(p, set()).add(c)
        # definované triedy (equivalentClass = intersectionOf(Trieda, Restriction...))
        self.defined: list[DefinedClass] = []
        for c, eq in g.subject_objects(OWL.equivalentClass):
            inter = g.value(eq, OWL.intersectionOf)
            if inter is None:
                continue
            dc = DefinedClass(name=local(c), base="")
            for member in Collection(g, inter):
                if isinstance(member, URIRef):
                    dc.base = local(member)
                    continue
                prop = g.value(member, OWL.onProperty)
                dt = g.value(member, OWL.someValuesFrom)
                restr = g.value(dt, OWL.withRestrictions) if dt is not None else None
                if prop is None or restr is None:
                    continue
                for facet_node in Collection(g, restr):
                    for facet, val in g.predicate_objects(facet_node):
                        dc.conditions.append(Condition(prop, local(facet), int(val)))
            self.defined.append(dc)

    def ancestors(self, cls: str) -> set[str]:
        out, stack = set(), [cls]
        while stack:
            for p in self.parents.get(stack.pop(), ()):
                if p not in out:
                    out.add(p)
                    stack.append(p)
        return out

    def descendants(self, cls: str) -> set[str]:
        out, stack = set(), [cls]
        while stack:
            for ch in self.children.get(stack.pop(), ()):
                if ch not in out:
                    out.add(ch)
                    stack.append(ch)
        return out

    # ------------------------------------------------------------ odvodzovanie
    def _infer(self):
        g = self.g
        self.asserted_types: dict[str, set[str]] = {}
        self.types: dict[str, set[str]] = {}
        for i in self.individuals:
            asserted = {local(t) for t in g.objects(EX[i], RDF.type) if t != OWL.NamedIndividual}
            self.asserted_types[i] = asserted
            closure = set(asserted)
            for t in asserted:
                closure |= self.ancestors(t)
            self.types[i] = closure

        # dátové vlastnosti
        self.data: dict[str, dict[str, object]] = {i: {} for i in self.individuals}
        for i in self.individuals:
            for p, o in g.predicate_objects(EX[i]):
                if isinstance(o, Literal):
                    self.data[i][local(p)] = o.toPython()

        # definované triedy – opakuj do ustálenia (fixpoint)
        self.inferred_types: dict[str, set[str]] = {i: set() for i in self.individuals}
        changed = True
        while changed:
            changed = False
            for dc in self.defined:
                for i in self.individuals:
                    if dc.name in self.types[i] or dc.base not in self.types[i]:
                        continue
                    if all(self._check(i, c) for c in dc.conditions):
                        new = {dc.name} | self.ancestors(dc.name)
                        self.inferred_types[i] |= new - self.types[i]
                        self.types[i] |= new
                        changed = True

        # objektové vlastnosti + inverzie + symetria
        self.obj: dict[str, dict[str, set[str]]] = {i: {} for i in self.individuals}
        for s, p, o in g.triples((None, None, None)):
            if isinstance(o, URIRef) and local(s) in self.obj and local(o) in self.obj and p != RDF.type:
                self.obj[local(s)].setdefault(local(p), set()).add(local(o))
        for p, q in g.subject_objects(OWL.inverseOf):
            p, q = local(p), local(q)
            for s in self.individuals:
                for o in list(self.obj[s].get(p, ())):
                    self.obj[o].setdefault(q, set()).add(s)
                for o in list(self.obj[s].get(q, ())):
                    self.obj[o].setdefault(p, set()).add(s)
        for p in g.subjects(RDF.type, OWL.SymmetricProperty):
            p = local(p)
            for s in self.individuals:
                for o in list(self.obj[s].get(p, ())):
                    self.obj[o].setdefault(p, set()).add(s)
        # "JeSucastou" – inverzia ObsahujeKomponent (iba pre fakty, v ontológii nie je)
        self.part_of: dict[str, set[str]] = {i: set() for i in self.individuals}
        for s in self.individuals:
            for o in self.obj[s].get("ObsahujeKomponent", ()):
                self.part_of[o].add(s)

    def _check(self, ind: str, c: Condition) -> bool:
        val = self.data[ind].get(local(c.prop))
        if not isinstance(val, int):
            return False
        return {
            "minInclusive": val >= c.value,
            "maxInclusive": val <= c.value,
            "minExclusive": val > c.value,
            "maxExclusive": val < c.value,
        }.get(c.facet, False)

    # ------------------------------------------------------------- pomocníci
    def is_product(self, i: str) -> bool:
        return "Typ_produktu" in self.types.get(i, ())

    def is_manufacturer(self, i: str) -> bool:
        return "Vyrobca" in self.types.get(i, ())

    def most_specific_type(self, i: str) -> str:
        asserted = self.asserted_types[i]
        return sorted(asserted, key=lambda t: -len(self.ancestors(t)))[0]

    def price_class(self, i: str) -> str | None:
        for c in ("Nizka_trieda", "Stredna_trieda", "Vyssia_trieda", "Premiova_trieda"):
            if c in self.types[i]:
                return c
        return None

    def instances(self, cls: str) -> list[str]:
        return sorted(i for i in self.individuals if cls in self.types[i])

    def products(self) -> list[str]:
        return self.instances("Typ_produktu")

    # --------------------------------------------------- rozpoznanie entít
    def _build_lexicon(self):
        # (normalizovaný alias, entita) – zoradené od najdlhšieho
        lex: list[tuple[str, str]] = []
        for i in self.individuals:
            names = {pretty(i)} | set(INDIVIDUAL_ALIASES.get(i, []))
            for n in names:
                lex.append((normalize(n), i))
        self.lexicon = sorted(lex, key=lambda x: -len(x[0]))
        self.aliases: dict[str, list[str]] = {}
        for a, i in lex:
            self.aliases.setdefault(i, []).append(a)

    def find_entities(self, question: str) -> list[Entity]:
        """Nájde v otázke jedince (najdlhšia zhoda, bez prekryvov) a triedy."""
        text = normalize(question)
        taken = [False] * len(text)
        found: dict[str, Entity] = {}
        for alias, ind in self.lexicon:
            for m in re.finditer(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", text):
                if any(taken[m.start():m.end()]):
                    continue
                for k in range(m.start(), m.end()):
                    taken[k] = True
                found.setdefault(ind, Entity(ind, "individual", m.group()))
        for cls, patterns in CLASS_PATTERNS.items():
            for pat in patterns:
                m = re.search(pat, text)
                if m and not any(taken[m.start():m.end()]):
                    found.setdefault(cls, Entity(cls, "class", m.group()))
                    break
        # ak je nájdená špecifickejšia trieda, všeobecnú (napr. Ulozisko pri "SSD disk") vynecháme
        classes = {e.name for e in found.values() if e.kind == "class"}
        for c in list(classes):
            if self.descendants(c) & classes and c in ("Ulozisko", "Pocitac", "Komponent", "Periferia"):
                found.pop(c, None)
        # trieda, do ktorej už patrí nájdený jedinec, nič nové nepridá („server Dell PowerEdge T160“)
        inds = [e.name for e in found.values() if e.kind == "individual"]
        for c in list(classes):
            if any(c in self.types[i] for i in inds):
                found.pop(c, None)
        # "produkt" je príliš všeobecné – ak je v otázke čokoľvek konkrétnejšie, celý katalóg netreba
        if "Typ_produktu" in found and len(found) > 1 and not re.search(r"najdrahs|najlacnejs", text):
            found.pop("Typ_produktu")
        return list(found.values())

    # ---------------------------------------------------------- fakty
    def individual_facts(self, i: str) -> list[str]:
        d, o = self.data[i], self.obj[i]
        name = pretty(i)
        facts = []
        if self.is_product(i):
            t = self.most_specific_type(i)
            chain = " → ".join(pretty(x) for x in [t] + sorted(self.ancestors(t), key=lambda a: -len(self.ancestors(a))))
            facts.append(f"{name} je typu {pretty(t)} (hierarchia: {chain}).")
            for v in sorted(o.get("MaVyrobcu", ())):
                krajina = self.data[v].get("KrajinaVyrobcu")
                facts.append(f"{name} – výrobca: {pretty(v)}" + (f" (krajina: {krajina})." if krajina else "."))
            if "Cena" in d:
                facts.append(f"{name} – cena v e-shope: {d['Cena']} €.")
            else:
                facts.append(f"{name} – samostatne sa v e-shope nepredáva (nemá cenu).")
            if "RokVydania" in d:
                facts.append(f"{name} – rok vydania: {d['RokVydania']}.")
            pc = self.price_class(i)
            if pc:
                facts.append(f"{name} – odvodená cenová kategória: {pretty(pc)}.")
            if "Novinka" in self.types[i]:
                facts.append(f"{name} – je odvodená NOVINKA (rok vydania ≥ 2024).")
            if o.get("ObsahujeKomponent"):
                comps = ", ".join(f"{pretty(c)} ({pretty(self.most_specific_type(c))})" for c in sorted(o["ObsahujeKomponent"]))
                facts.append(f"{name} obsahuje komponenty: {comps}.")
            if self.part_of[i]:
                facts.append(f"{name} je súčasťou zostáv: {', '.join(pretty(x) for x in sorted(self.part_of[i]))}.")
            if o.get("JeKompatibilnySo"):
                facts.append(f"{name} je kompatibilný s: {', '.join(pretty(x) for x in sorted(o['JeKompatibilnySo']))}.")
        elif self.is_manufacturer(i):
            if "KrajinaVyrobcu" in d:
                facts.append(f"Výrobca {name} – krajina: {d['KrajinaVyrobcu']}.")
            prods = sorted(o.get("JeVyrobcomProduktu", ()))
            if prods:
                facts.append(f"Výrobca {name} vyrába produkty v e-shope: " +
                             ", ".join(self._short(p) for p in prods) + ".")
        return facts

    def _short(self, p: str) -> str:
        cena = self.data[p].get("Cena")
        return f"{pretty(p)} ({pretty(self.most_specific_type(p))}" + (f", {cena} €)" if cena else ", bez ceny)")

    def class_facts(self, cls: str) -> list[str]:
        facts = []
        subs = sorted(self.children.get(cls, ()))
        if subs:
            facts.append(f"Trieda {pretty(cls)} má podtriedy: {', '.join(pretty(s) for s in subs)}.")
        supers = sorted(self.ancestors(cls))
        if supers:
            facts.append(f"Trieda {pretty(cls)} je podtriedou: {', '.join(pretty(s) for s in supers)}.")
        dc = next((d for d in self.defined if d.name == cls), None)
        if dc:
            conds = " a ".join(f"{local(c.prop)} {c.facet} {c.value}" for c in dc.conditions)
            facts.append(f"Trieda {pretty(cls)} je definovaná pravidlom: {dc.base} a {conds} (členstvo odvodzuje reasoner).")
        inst = self.instances(cls)
        if inst:
            if cls == "Vyrobca":
                facts.append("Výrobcovia v ontológii: " + ", ".join(
                    f"{pretty(v)} ({self.data[v].get('KrajinaVyrobcu', '?')})" for v in inst) + ".")
            else:
                inst = sorted(inst, key=lambda p: self.data[p].get("Cena", 10 ** 9))
                facts.append(f"Produkty v triede {pretty(cls)} – spolu {len(inst)} (zoradené podľa ceny):\n" +
                             "\n".join(f"    • {self._short(p)}" for p in inst))
        return facts

    def facts_for(self, entities: list[Entity]) -> list[str]:
        facts: list[str] = []
        for e in entities:
            fs = self.individual_facts(e.name) if e.kind == "individual" else self.class_facts(e.name)
            for f in fs:
                if f not in facts:
                    facts.append(f)
        return facts

    # ------------------------------------------------------ query expansion
    def expand(self, entities: list[Entity]) -> tuple[list[str], list[str]]:
        """Vráti (relevantné jedince, výrazy na rozšírenie dotazu)."""
        related: list[str] = []
        terms: list[str] = []

        def add(i):
            if i not in related:
                related.append(i)
                terms.append(pretty(i))

        for e in entities:
            if e.kind == "individual":
                add(e.name)
                # komponenty zostavy pomáhajú nájsť pasáže v datasheetoch komponentov
                for c in sorted(self.obj[e.name].get("ObsahujeKomponent", ())):
                    add(c)
            else:
                if e.name not in ("Typ_produktu", "Vyrobca"):
                    terms.extend(pretty(s) for s in sorted(self.descendants(e.name)))
                    for i in self.instances(e.name):
                        add(i)
        return related, terms

    # ----------------------------------------------------- tagovanie chunkov
    def tag_text(self, text: str) -> list[str]:
        """Jedince (produkty aj výrobcovia), ktoré text spomína – pre metadáta chunkov."""
        return sorted({e.name for e in self.find_entities(text) if e.kind == "individual"})

    # ------------------------------------------------------- SPARQL ukážky
    def sparql(self, query: str):
        return list(self.g.query(query, initNs={"": EX, "rdfs": RDFS, "owl": OWL, "xsd": XSD}))

    def catalog_rows(self) -> list[dict]:
        rows = []
        for p in self.products():
            rows.append({
                "produkt": pretty(p),
                "typ": pretty(self.most_specific_type(p)),
                "výrobca": ", ".join(pretty(v) for v in sorted(self.obj[p].get("MaVyrobcu", ()))),
                "cena €": self.data[p].get("Cena"),
                "rok": self.data[p].get("RokVydania"),
                "cenová trieda (odvodená)": pretty(self.price_class(p)) if self.price_class(p) else "–",
                "novinka": "áno" if "Novinka" in self.types[p] else "",
            })
        return rows


@lru_cache(maxsize=1)
def get_ontology() -> Ontology:
    return Ontology()


if __name__ == "__main__":
    onto = get_ontology()
    print(f"Triedy: {len(onto.classes)}, jedince: {len(onto.individuals)}, definované triedy: {[d.name for d in onto.defined]}")
    print("\nOdvodené typy (nad rámec nadtried):")
    for i in onto.individuals:
        if onto.inferred_types[i]:
            print(f"  {i}: {sorted(onto.inferred_types[i])}")
    for q in ["Koľko stojí RTX 4090 a aký výkon má?", "Aké úložiská máte?", "Čo obsahuje Alienware Aurora R16?",
              "Ktoré produkty sú novinky?", "Aká je záruka na Samsung 990 Pro?"]:
        ents = onto.find_entities(q)
        print(f"\nQ: {q}\n  entity: {[(e.name, e.kind) for e in ents]}")
        for f in onto.facts_for(ents):
            print("   -", f)
        print("  expanzia:", onto.expand(ents)[1])
