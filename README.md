# RAG nad ontológiou počítačového e-shopu

Lokálny chatbot (RAG – *Retrieval-Augmented Generation*). Odpovedá na otázky o produktoch e-shopu z dvoch zdrojov:

- **10 PDF dokumentov výrobcov** (datasheety, manuály): technické parametre,
- **OWL ontológie e-shopu** (`ontology/pocitacovy-eshop-v2.owl`): presné štruktúrované údaje (ceny, výrobcovia, zloženie zostáv, kompatibilita) a z nich **odvodené** cenové kategórie a novinky.

Všetko beží lokálne: LLM `qwen2.5:7b` a embeddingy `bge-m3` cez **Ollama**, vektorová DB **ChromaDB**, rozhranie **Streamlit**.

| Režim | Priemerné pokrytie faktov (10 testovacích otázok) |
|---|---|
| Čistý RAG | 42–50 % |
| **RAG + ontológia** | **100 %** |

Rozsah z 5 opakovaných behov. Otázky však slúžili aj pri ladení systému, takže 100 % platí pre túto sadu a na nových otázkach môže byť výsledok nižší. Odpovede z posledného behu: [docs/porovnanie.md](docs/porovnanie.md). 

**Dokumentácia: [docs/dokumentacia.pdf](docs/dokumentacia.pdf)** (rovnaký obsah ako [docs/technicka_sprava.md](docs/technicka_sprava.md)).

## Kde projekt bežal

Celé zadanie bežalo **lokálne na vlastnom počítači**, bez cloudu a bez plateného API. Jazykový model aj embeddingy počítala vlastná grafická karta cez Ollamu.

| Komponent | Použité pri vývoji a testovaní |
|---|---|
| Grafická karta | **NVIDIA GeForce RTX 4070 SUPER, 12 GB VRAM** |
| Procesor | AMD Ryzen 5 7600X (6 jadier) |
| Operačná pamäť | 32 GB |
| Operačný systém | Windows 11 Pro |

Odpoveď na otázku trvá na tejto zostave zvyčajne 1–3 sekundy, prvá po spustení dlhšie, kým sa model načíta do grafickej karty.

Výpis z počítača počas behu aplikácie (oba modely bežia celé na grafickej karte):

```text
> ollama ps
NAME             SIZE      PROCESSOR    CONTEXT
qwen2.5:7b       5.1 GB    100% GPU     8192
bge-m3:latest    689 MB    100% GPU     4096

> nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv
NVIDIA GeForce RTX 4070 SUPER, 12282 MiB, 8146 MiB
```

## Ukážka aplikácie

Snímky sú z aplikácie spustenej lokálne na tomto počítači.

Porovnanie oboch režimov na tej istej otázke. Čistý RAG cenu nepozná, s ontológiou ju systém doplní:

![Porovnanie čistého RAG a RAG + ontológia](docs/img/porovnanie.png)

Odpoveď s rozbalenými faktami z ontológie. Trieda „novinka“ je odvodená z roku vydania:

![Chat s faktami z ontológie](docs/img/chat.png)

Katalóg produktov z ontológie s odvodenými cenovými triedami:

![Karta Ontológia](docs/img/ontologia.png)

---

## Inštalácia (Windows)

Požiadavky: Python 3.11+, [Ollama](https://ollama.com) (`winget install Ollama.Ollama`), približne 8 GB miesta na disku a ideálne GPU s ≥ 8 GB VRAM (beží aj na CPU, len pomalšie).

```powershell
# venv + balíky, stiahnutie modelov qwen2.5:7b a bge-m3 (cca 6 GB), indexovanie PDF – iba raz
powershell -ExecutionPolicy Bypass -File .\setup.ps1
# spustí Ollamu (ak nebeží) a aplikáciu na http://localhost:8501
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

Ručne krok po kroku:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
ollama pull qwen2.5:7b
ollama pull bge-m3
.\.venv\Scripts\python src\ingest.py               # PDF -> ChromaDB (cca 20 s)
.\.venv\Scripts\python -m streamlit run src\app.py
```

Iný model nastavíte premennou prostredia, napríklad `$env:RAG_LLM_MODEL="llama3.1:8b"` (pozri `src/config.py`).

## Ďalšie príkazy

| Príkaz | Čo robí |
|---|---|
| `python src/ontology.py` | výpis odvodených tried a ukážka rozpoznania entít |
| `python src/verify_ontology.py` | overenie ontológie reasonerom **HermiT** (potrebuje Javu 11+) a porovnanie s Python odvodzovaním |
| `python src/rag.py "otázka"` | odpoveď v termináli v oboch režimoch |
| `python src/evaluate.py` | porovnanie čistý RAG vs. RAG + ontológia → `docs/porovnanie.md` |
| `python -m pytest tests -q` | testy ontológie a prepojenia (bez Ollamy) |

## Štruktúra

```
├── ontology/
│   ├── pocitacovy-eshop-v2.owl            # ontológia (zdroj pravdy)
│   └── pocitacovy-eshop-v2-inferred.owl   # po odvodení HermiTom
├── data/pdf/                # 10 PDF výrobcov (zoznam: docs/zdroje_pdf.md)
├── db/chroma/               # vektorová DB (vytvorí ingest.py)
├── src/
│   ├── config.py            # nastavenia (modely, chunking, top-k)
│   ├── ontology.py          # OWL -> rdflib, odvodzovanie, entity, fakty, query expansion
│   ├── verify_ontology.py   # HermiT cez owlready2
│   ├── ingest.py            # PDF -> chunky -> tagovanie entít -> embeddingy -> Chroma
│   ├── rag.py               # retrieval (+ ontológia) -> prompt -> LLM
│   ├── evaluate.py          # porovnávacie testy
│   └── app.py               # Streamlit UI
├── tests/                   # automatické testy (ontológia, ochrana proti zacykleniu)
├── docs/
│   ├── dokumentacia.pdf     # dokumentácia projektu v PDF
│   ├── technicka_sprava.md  # tá istá dokumentácia v Markdowne
│   ├── img/                 # snímky aplikácie
│   ├── porovnanie.md        # výsledky evaluate.py
│   ├── reasoner_vystup.txt  # výstup HermiT
│   └── zdroje_pdf.md
├── setup.ps1, run.ps1, requirements.txt, .streamlit/config.toml
└── ONTOLOGIA.md             # popis ontológie
```

## Aplikácia

- **Chat**: tri režimy (RAG + ontológia / čistý RAG / porovnanie vedľa seba). Pri každej odpovedi sa dajú rozbaliť rozpoznané entity, fakty z ontológie, rozšírený dotaz a použité úryvky (PDF + strana + podobnosť).
- **Ontológia**: katalóg produktov s odvodenými triedami, hierarchia tried, definície pravidiel a **SPARQL konzola**.
- **Dokumenty**: indexované PDF, počet chunkov a entity, ktorými sú označené.
