"""
verify_ontology.py – overenie ontológie reasonerom HermiT (cez owlready2, potrebuje Javu)
a porovnanie s odvodzovaním v ontology.py.

Spustenie:  python src/verify_ontology.py
Výstup:     konzistencia, odvodené triedy jedincov, zhoda s Python odvodzovaním,
            uložená odvodená ontológia ontology/pocitacovy-eshop-v2-inferred.owl
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ontology import OWL_PATH, ROOT, get_ontology  # noqa: E402


def find_java() -> str | None:
    if os.getenv("JAVA_HOME") and (Path(os.environ["JAVA_HOME"]) / "bin" / "java.exe").exists():
        return str(Path(os.environ["JAVA_HOME"]) / "bin" / "java.exe")
    java = shutil.which("java")
    if java:
        return java
    for base in [r"C:\Program Files\Microsoft", r"C:\Program Files\Java", r"C:\Program Files\Eclipse Adoptium"]:
        for p in Path(base).glob("*/bin/java.exe") if Path(base).exists() else []:
            return str(p)
    return None


def main():
    import owlready2 as o2

    java = find_java()
    if not java:
        print("Java nenájdená – HermiT sa nedá spustiť. Nainštaluj JDK (winget install Microsoft.OpenJDK.21).")
        sys.exit(1)
    o2.JAVA_EXE = java
    print(f"Java: {java}")

    world = o2.World()
    with open(OWL_PATH, "rb") as f:  # file:// URI owlready2 na Windows nečíta, preto fileobj
        onto = world.get_ontology("http://www.semanticweb.org/lukas/ontologies/2026/9/pocitacovy-eshop").load(fileobj=f)

    before = {i.name: {c.name for c in i.is_a if isinstance(c, o2.ThingClass)} for i in onto.individuals()}
    try:
        with onto:
            o2.sync_reasoner_hermit(world, infer_property_values=True, debug=0)
    except o2.OwlReadyInconsistentOntologyError:
        print("❌ Ontológia je NEKONZISTENTNÁ!")
        print("Nesplniteľné triedy:", list(world.inconsistent_classes()))
        sys.exit(2)
    print("✅ HermiT: ontológia je konzistentná.")
    unsat = list(world.inconsistent_classes())
    print("Nesplniteľné triedy:", unsat or "žiadne")

    def all_types(ind):
        out = set()
        for c in ind.is_a:
            if isinstance(c, o2.ThingClass):
                out.add(c.name)
                out |= {a.name for a in c.ancestors() if a is not o2.Thing}
        return out

    py = get_ontology()
    mismatches = 0
    print("\nOdvodené zaradenia (HermiT):")
    for ind in sorted(onto.individuals(), key=lambda x: x.name):
        new = {c.name for c in ind.is_a if isinstance(c, o2.ThingClass)} - before[ind.name]
        h_types = all_types(ind)
        p_types = py.types[ind.name]
        same = h_types == p_types
        mismatches += not same
        flag = "" if same else f"   ⚠ rozdiel voči Pythonu: HermiT−Py={h_types - p_types}, Py−HermiT={p_types - h_types}"
        if new or not same:
            print(f"  {ind.name}: + {sorted(new)}{flag}")
    # symetria a inverzie
    print("\nKompatibilita (symetrická vlastnosť, po odvodení):")
    for ind in sorted(onto.individuals(), key=lambda x: x.name):
        comp = getattr(ind, "JeKompatibilnySo", [])
        if comp:
            print(f"  {ind.name} ↔ {[c.name for c in comp]}")
    print(f"\nZhoda Python odvodzovania s HermiT: {'ÁNO' if mismatches == 0 else f'NIE ({mismatches} rozdielov)'}")

    out = ROOT / "ontology" / "pocitacovy-eshop-v2-inferred.owl"
    onto.save(file=str(out), format="rdfxml")
    print(f"Odvodená ontológia uložená: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    main()
