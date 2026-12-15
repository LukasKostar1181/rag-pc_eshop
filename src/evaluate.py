"""
evaluate.py – porovnanie „čistý RAG“ vs. „RAG + ontológia“ na sade testovacích otázok.

Pre každú otázku sa sleduje:
  * či odpoveď obsahuje očakávané kľúčové údaje (napr. cenu 1899) – jednoduchá automatická metrika,
  * či retrieval našiel očakávaný dokument (recall zdroja v top-k),
  * odpoveď a zdroje – do docs/porovnanie.md (podklad na obhajobu).

Spustenie:  python src/evaluate.py
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
from ontology import pretty  # noqa: E402
from rag import RAG  # noqa: E402

# (otázka, očakávané reťazce v odpovedi – všetky musia byť, "a|b" = stačí jeden z variantov, očakávaný zdroj alebo None, čo testuje)
QUESTIONS = [
    ("Koľko stojí grafická karta RTX 4090 a koľko má CUDA jadier?", ["1899", "16384"], "nvidia", "cena (ontológia) + parameter (PDF)"),
    ("Aké úložiská máte v ponuke a koľko stoja?", ["990", "Red", "179", "109"], None, "trieda → podtriedy a jedince (expanzia)"),
    ("Aké komponenty obsahuje zostava Alienware Aurora R16?", ["4090", "990", "Kingston", "14400F"], None, "vzťah ObsahujeKomponent"),
    ("Ktoré produkty sú novinky?", ["XPS", "PowerEdge", "14400F"], None, "odvodená trieda Novinka (reasoning)"),
    ("Do akej cenovej kategórie patrí monitor LG UltraGear 27GR95QE a akú má obnovovaciu frekvenciu?", ["stredn", "240"], "lg_", "odvodená cenová trieda + PDF"),
    ("Akú sekvenčnú rýchlosť čítania má Samsung 990 Pro?", ["7450"], "samsung", "čisto technická otázka z PDF"),
    ("Aká je záruka na disk WD Red Plus?", ["3 rok|3-roč|3 roč|tri rok|troj"], "wd_red", "PDF (záruka)"),
    ("S ktorým procesorom je kompatibilná pamäť Kingston Fury Beast?", ["7800X3D", "14400F"], None, "symetrická vlastnosť JeKompatibilnySo"),
    ("Aký typ pamäte a akú maximálnu kapacitu RAM podporuje server Dell PowerEdge T160?", ["DDR5"], "poweredge", "PDF (server)"),
    ("Ktoré produkty od výrobcu Logitech predávate a koľko stoja?", ["Master", "Keys", "109", "119"], None, "inverzná vlastnosť JeVyrobcomProduktu"),
]


def norm(s: str) -> str:
    return re.sub(r"[\s .,]", "", s.lower())


def hit(answer: str, expected: list[str]) -> float:
    a = norm(answer)
    return sum(any(norm(v) in a for v in e.split("|")) for e in expected) / len(expected)


def main():
    rag = RAG()
    rows, md = [], []
    md.append("# Porovnanie: čistý RAG vs. RAG + ontológia\n")
    md.append(f"Model: `{config.LLM_MODEL}`, embeddingy: `{config.EMBED_MODEL}`, top-k = {config.TOP_K}. "
              f"Vygenerované skriptom `src/evaluate.py` ({time.strftime('%Y-%m-%d %H:%M')}).\n")
    md.append("Metrika **pokrytie faktov** = podiel očakávaných údajov (čísla, názvy), ktoré sa objavili v odpovedi. "
              "**Zdroj** = či sa medzi top-k úryvkami našiel očakávaný dokument.\n")
    for qi, (q, exp, src, what) in enumerate(QUESTIONS, 1):
        res = {}
        for mode in (False, True):
            t = time.time()
            ans, r = rag.ask(q, use_ontology=mode)
            res[mode] = dict(answer=ans, r=r, cov=hit(ans, exp), t=time.time() - t,
                             src=(any(src in c.source for c in r.chunks) if src else None))
            print(f"Q{qi} {'onto ' if mode else 'plain'} pokrytie={res[mode]['cov']:.2f} zdroj={res[mode]['src']} ({res[mode]['t']:.1f}s)")
        rows.append(dict(q=q, what=what, plain=res[False]["cov"], onto=res[True]["cov"],
                         src_plain=res[False]["src"], src_onto=res[True]["src"]))
        md.append(f"\n## Q{qi}. {q}\n*Testuje: {what}. Očakávané údaje: {', '.join(exp)}*\n")
        for mode, title in ((False, "Čistý RAG"), (True, "RAG + ontológia")):
            x = res[mode]
            md.append(f"\n### {title} — pokrytie {x['cov']:.0%}" + (f", zdroj {'✅' if x['src'] else '❌'}" if src else "") + "\n")
            if mode:
                r = x["r"]
                md.append(f"- Entity: {', '.join(f'`{e.name}`' for e in r.entities) or '–'}")
                md.append(f"- Rozšírený dotaz: _{r.expanded_query}_")
                md.append(f"- Počet faktov z ontológie: {len(r.facts)}")
            md.append("- Zdroje: " + "; ".join(f"[{i}] {c.source} s.{c.page}" for i, c in enumerate(x["r"].chunks, 1)))
            md.append("\n> " + x["answer"].strip().replace("\n", "\n> ") + "\n")

    avg_p = sum(r["plain"] for r in rows) / len(rows)
    avg_o = sum(r["onto"] for r in rows) / len(rows)
    table = ["\n## Súhrn\n", "| # | Otázka | Testuje | Čistý RAG | RAG + ontológia |", "|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        table.append(f"| Q{i} | {r['q']} | {r['what']} | {r['plain']:.0%} | {r['onto']:.0%} |")
    table.append(f"| | **Priemer** | | **{avg_p:.0%}** | **{avg_o:.0%}** |")
    md[3:3] = table
    out = config.ROOT / "docs" / "porovnanie.md"
    out.write_text("\n".join(md), encoding="utf-8")
    (config.ROOT / "docs" / "porovnanie.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nPriemerné pokrytie faktov: čistý RAG {avg_p:.0%}, RAG + ontológia {avg_o:.0%}\nUložené: {out}")


if __name__ == "__main__":
    main()
