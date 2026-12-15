# Technická správa: RAG nad ontológiou počítačového e-shopu

## 1. Cieľ a doména

Cieľom bolo vytvoriť lokálne bežiaci systém RAG (*Retrieval-Augmented Generation*), ktorý odpovedá na otázky zákazníkov počítačového e-shopu, a prepojiť ho s ontológiou vytvorenou v predchádzajúcej časti zadania (Protégé / WebProtégé).

Doména: počítačový e-shop. Ponúka počítače (stolné, notebooky, servery), komponenty (procesory, grafické karty, RAM, úložiská) a periférie (monitory, klávesnice, myši) od 10 výrobcov.

Systém kombinuje dva typy znalostí:

| Zdroj | Charakter | Príklad |
|---|---|---|
| PDF dokumenty výrobcov | neštruktúrovaný text, angličtina, veľa detailov | „sequential read up to 7,450 MB/s“ |
| OWL ontológia e-shopu | štruktúrované, presné, odvoditeľné fakty | `NVIDIA_RTX_4090 Cena 1899`, ⇒ `Vyssia_trieda` |

## 2. Ontológia

Súbor `ontology/pocitacovy-eshop-v2.owl` (RDF/XML). Podrobný popis je v [`ONTOLOGIA.md`](../ONTOLOGIA.md).

- **25 tried** v hierarchii `Typ_produktu → Pocitac / Komponent / Periferia → …`, `Vyrobca`, `Cenova_kategoria`, `Novinka`.
- **26 jedincov** (*NamedIndividual*): 16 produktov a 10 výrobcov. Oproti prvej verzii sú konkrétne modely jedincami, nie triedami.
- **Objektové vlastnosti:** `MaVyrobcu` (funkčná, inverzná k `JeVyrobcomProduktu`), `ObsahujeKomponent`, `JeKompatibilnySo` (symetrická).
- **Dátové vlastnosti:** `Cena`, `RokVydania`, `KrajinaVyrobcu`.
- **Definované triedy** (`owl:equivalentClass` s dátovými obmedzeniami), z ktorých reasoner odvodzuje:
  - `Nizka_trieda ≡ Typ_produktu ⊓ ∃Cena.int[≥0] ⊓ ∃Cena.int[<300]`, podobne `Stredna` (300–999), `Vyssia` (1000–1999), `Premiova` (≥ 2000),
  - `Novinka ≡ Typ_produktu ⊓ ∃RokVydania.int[≥2024]`.
- **Disjunkcie** medzi súrodeneckými triedami a `owl:AllDifferent` pre jedincov.

### Overenie reasonerom

`src/verify_ontology.py` spustí **HermiT** cez owlready2 (výstup: [`reasoner_vystup.txt`](reasoner_vystup.txt)):

- ontológia je **konzistentná** a nemá žiadne nesplniteľné triedy,
- odvodené zaradenia: 14 produktov do cenových tried a 3 novinky (Intel Core i5-14400F, Dell XPS 14, Dell PowerEdge T160). Apple M3 Max a Intel Core Ultra 7 155H nemajú cenu, preto do cenovej triedy nepatria,
- symetria: `Kingston_Fury_Beast_32GB JeKompatibilnySo {AMD_Ryzen_7_7800X3D, Intel_Core_i5_14400F}` je odvodené (v súbore je zadané iba opačným smerom),
- **odvodenie v Pythone (`ontology.py`) sa s HermiTom zhoduje na 100 %**. Aplikácia preto za behu nepotrebuje Javu.

### Odvodzovanie v aplikácii (`ontology.py`)

rdflib sám neodvodzuje. Modul preto implementuje podmnožinu OWL sémantiky, ktorú ontológia používa. **Pravidlá sa nepíšu ručne do kódu, parsujú sa z axiómov ontológie** (`owl:equivalentClass / owl:intersectionOf / owl:withRestrictions`):

1. tranzitívny uzáver `rdfs:subClassOf`,
2. definované triedy: kontrola fazet (`minInclusive`, `maxExclusive`, …) nad dátovými hodnotami, opakovaná až do ustálenia (*fixpoint*),
3. `owl:inverseOf` a `owl:SymmetricProperty`.

Ak sa v Protégé zmení napríklad hranica cenovej triedy, aplikácia zmenu automaticky prevezme.

## 3. Architektúra RAG

```mermaid
flowchart LR
  subgraph Indexovanie["Indexovanie (ingest.py)"]
    PDF[10 PDF] --> TXT[text po stranách<br/>PyMuPDF]
    TXT --> CH[chunky ~1800 znakov<br/>prekryv 300]
    CH --> TAG[tagovanie entít<br/>z ontológie]
    TAG --> EMB[embedding<br/>bge-m3]
    EMB --> DB[(ChromaDB<br/>+ metadáta)]
  end
  subgraph Dotaz["Otázka (rag.py)"]
    Q[otázka] --> NER[rozpoznanie entít]
    OWL[(OWL ontológia<br/>rdflib + odvodzovanie)] --> NER
    NER --> F[fakty z ontológie]
    NER --> X[rozšírenie dotazu]
    X --> R[vyhľadávanie<br/>+ filter/boost podľa entít]
    DB --> R
    F --> P[prompt]
    R --> P
    P --> LLM[qwen2.5:7b<br/>Ollama]
    LLM --> A[odpoveď s citáciami<br/>PDF + strana, ontológia]
  end
```

| Vrstva | Technológia | Prečo |
|---|---|---|
| LLM | `qwen2.5:7b` cez Ollama (lokálne, GPU RTX 4070 SUPER) | dobrá slovenčina pri veľkosti 7B, zmestí sa do 12 GB VRAM, odpoveď za ~1–3 s |
| Embeddingy | `bge-m3` (1024 dim.) | multijazyčný model: slovenská otázka nájde anglický text |
| Vektorová DB | ChromaDB (persistentná, kosínusová vzdialenosť) | lokálna, bez servera, podporuje filtre podľa metadát |
| PDF | PyMuPDF | rýchla a presná extrakcia textu po stranách (kvôli citáciám) |
| Ontológia | rdflib (SPARQL), owlready2 + HermiT (overenie) | štandardné nástroje pre OWL/RDF |
| UI | Streamlit | rýchle chat rozhranie s panelmi pre zdroje |

### Kde systém bežal

Celé zadanie bežalo **lokálne na vlastnom počítači**, bez cloudu a bez plateného API. Jazykový model aj embeddingy počítala vlastná grafická karta cez Ollamu.

| Komponent | Použité pri vývoji a testovaní |
|---|---|
| Grafická karta | **NVIDIA GeForce RTX 4070 SUPER, 12 GB VRAM** |
| Procesor | AMD Ryzen 5 7600X (6 jadier) |
| Operačná pamäť | 32 GB |
| Operačný systém | Windows 11 Pro |

Model `qwen2.5:7b` (4,7 GB) aj embeddingový model `bge-m3` (1,2 GB) sa zmestia do pamäte grafickej karty. Odpoveď trvá zvyčajne 1–3 sekundy, prvá po spustení dlhšie, kým sa model načíta.

Výpis z počítača počas behu aplikácie (oba modely bežia celé na grafickej karte):

```text
> ollama ps
NAME             SIZE      PROCESSOR    CONTEXT
qwen2.5:7b       5.1 GB    100% GPU     8192
bge-m3:latest    689 MB    100% GPU     4096

> nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv
NVIDIA GeForce RTX 4070 SUPER, 12282 MiB, 8146 MiB
```

### Delenie textu (chunking)

Text sa delí po stranách, aby citácia ukazovala presnú stranu. Okná majú ~1800 znakov (≈ 450–600 tokenov) s prekryvom 300 znakov a rez sa robí na hranici odseku alebo vety. Do embeddingu sa pridáva aj názov dokumentu, takže chunk „vie“, o akom produkte je.

## 4. Prepojenie RAG ↔ ontológia (jadro práce)

Prepojenie tvorí päť mechanizmov:

1. **Rozpoznanie entít v otázke.** Z ontológie sa vytvorí lexikón jedincov (názov z IRI + aliasy, napr. `NVIDIA_RTX_4090` ← „RTX 4090“, „4090“, „GeForce RTX 4090“) a vzory pre triedy (kmene slov kvôli skloňovaniu: „úložisk…“, „grafick… kart…“, „myš(ou|i|ka…)“). Porovnáva sa bez diakritiky, s najdlhšou zhodou a bez prekryvov („Dell XPS 14“ je jedinec, nie výrobca Dell + číslo). Redundantné triedy sa odstránia (v otázke „server Dell PowerEdge T160“ trieda Server nič nepridáva).
2. **Štruktúrované fakty z ontológie.** Pre jedinca: typ a hierarchia, výrobca a krajina, cena, rok, **odvodená** cenová trieda, novinka, komponenty, „je súčasťou zostáv“ (inverzia), kompatibilita (symetria). Pre triedu: podtriedy, nadtriedy, definičné pravidlo a zoznam jedincov aj odvodených. Fakty idú do promptu ako samostatná sekcia „FAKTY Z ONTOLÓGIE“, ktorá má prednosť pred dokumentmi.
3. **Rozšírenie dotazu (query expansion).** Otázka na triedu sa doplní o podtriedy a jedince („úložiská“ → SSD, HDD, Samsung 990 Pro 2TB, WD Red Plus 4TB). Otázka na zostavu sa doplní o jej komponenty. Embedding sa počíta z rozšíreného dotazu.
4. **Metadáta chunkov.** Pri indexovaní sa každý chunk označí jedincami, ktoré spomína, plus hlavným produktom dokumentu (z názvu súboru). V ChromaDB je to `entities: "A|B"` a booleovské kľúče `ent_<Jedinec>: true`. Pri vyhľadávaní sa robí:
   - filtrované vyhľadávanie pre každú entitu zvlášť (`where={"ent_X": true}`), aby jedna entita neprevalcovala ostatné,
   - **zvýhodnenie** (+0,12 ku kosínusovej podobnosti) chunkov s entitou z otázky,
   - pri viacerých entitách **diverzifikácia**: každá entita dostane aspoň jeden úryvok.
5. **Odpoveď s oddelenými zdrojmi.** LLM cituje `[n]` (PDF + strana) pre údaje z dokumentov a `[ontológia]` pre fakty z ontológie. UI pri každej odpovedi ukáže entity, fakty, rozšírený dotaz aj úryvky.

## 5. Dáta

10 PDF (263 strán, 375 chunkov), väčšinou z oficiálnych domén výrobcov. Zoznam je v [`zdroje_pdf.md`](zdroje_pdf.md). Pokrývajú 9 zo 16 produktov ontológie (MX Keys S cez manuál príbuzného modelu MX Keys). Pre ostatné (AMD, Alienware, Apple, procesory Intel) vlastný dokument nie je a údaje o nich pochádzajú z ontológie.

## 6. Ukážky a porovnanie

`src/evaluate.py` položí 10 otázok v oboch režimoch. Metrika **pokrytie faktov** je podiel očakávaných údajov (čísla, názvy), ktoré sa objavia v odpovedi. Úplný výstup je v [`porovnanie.md`](porovnanie.md).

| Typ otázky | Čistý RAG | RAG + ontológia |
|---|---|---|
| cena / zloženie / kompatibilita / kategória (Q1–Q5, Q8, Q10) | 0–50 % | 100 % |
| čisto technické z PDF (Q6, Q7, Q9) | 100 % | 100 % |
| **priemer (5 behov)** | **42–50 %** | **100 %** |

Otázky však slúžili aj pri ladení systému, takže 100 % platí pre túto sadu a na nových otázkach môže byť výsledok nižší.

Ukážky:

> **Q:** Koľko stojí grafická karta RTX 4090 a koľko má CUDA jadier?  
> **Čistý RAG:** Cena GeForce RTX 4090 nie je uvedená v poskytnutých úryvkoch. CUDA jadier má 16 384 [2].  
> **RAG + ontológia:** Grafická karta RTX 4090 stojí 1899 € [ontológia]. Má 16384 CUDA jadier [2].

> **Q:** S ktorým procesorom je kompatibilná pamäť Kingston Fury Beast?  
> **Čistý RAG:** … s Intel Core desktop procesormi 14. generácie, ktoré podporujú DDR5-6000 … *(nepresné, odvodené z nesúvisiaceho úryvku)*  
> **RAG + ontológia:** Kingston Fury Beast 32GB je kompatibilná s procesormi AMD Ryzen 7 7800X3D a Intel Core i5 14400F. [ontológia] *(fakt odvodený zo symetrickej vlastnosti)*

> **Q:** Aké komponenty obsahuje zostava Alienware Aurora R16?  
> **Čistý RAG:** V dostupných podkladoch to nie je uvedené.  
> **RAG + ontológia:** Intel Core i5 14400F, Kingston Fury Beast 32GB, NVIDIA RTX 4090, Samsung 990 Pro 2TB [ontológia]

Pri technických otázkach nemá ontológia čo pridať, oba režimy sú rovnako dobré. Ontológia teda RAG **dopĺňa**, nenahrádza. Pomáha tam, kde dokumenty mlčia (údaje e-shopu) alebo kde treba **štruktúru a odvodzovanie** (hierarchia, inverzie, symetria, cenové triedy).

## 7. Obmedzenia a možné zlepšenia

- **Malý 7B model** pri dlhších zoznamoch občas vynechá položku. Pomohlo formátovanie faktov ako odrážok (jedna položka na riadok) a pravidlo v prompte. Staršie verzie systému mali na tých istých otázkach 83–93 %, konečná verzia 100 % v 5 z 5 behov. Väčší model (napr. `qwen2.5:14b`) by bol spoľahlivejší.
- **Zacyklenie generovania:** 7B model sa pri nízkej teplote občas zasekne a opakuje jedno slovo („sériu sériu…“). Riešenie: `repeat_penalty` 1,05 (vyššia hodnota 1,15 už zhoršovala slovenčinu), limit 800 tokenov a detektor slučky, ktorý generovanie zastaví (`rag.is_looping`, testy v `tests/test_loop_guard.py`).
- **Metrika** je jednoduchá (podreťazce v odpovedi). Nehodnotí plynulosť ani to, či tvrdenie skutočne vychádza z citovaného zdroja. Lepšie by bolo ručné hodnotenie alebo LLM ako hodnotiteľ.
- **Rozpoznanie entít** je slovníkové (aliasy + regulárne výrazy). Nové produkty treba doplniť do ontológie, prípadne aliasy do `INDIVIDUAL_ALIASES`. Alternatívou je fuzzy matching alebo embeddingy názvov.
- **Odvodzovanie v Pythone** pokrýva iba konštrukcie, ktoré ontológia používa. Pri zložitejších axiómoch treba za behu použiť owlready2 + HermiT (overovací skript to už vie).
- Ceny v ontológii sú ilustračné. Niektoré PDF sú kópie originálnych dokumentov od distribútorov. Pre AMD, Alienware a Apple chýbajú PDF.
- Možné rozšírenia: **text-to-SPARQL** (LLM generuje SPARQL pre zložitejšie otázky typu „najlacnejší notebook od Dell“), hybridné vyhľadávanie (BM25 + vektory), reranker, Docker balík.

## 8. Návod na spustenie

Požiadavky: Windows, Python 3.11+, Ollama (`winget install Ollama.Ollama`), približne 8 GB miesta na disku a ideálne grafická karta s aspoň 8 GB VRAM.

1. Jednorazová príprava (knižnice, modely, indexovanie PDF):

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

2. Spustenie aplikácie na http://localhost:8501:

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

Aplikácia má štyri karty: **Chat** (režimy RAG + ontológia, čistý RAG a porovnanie vedľa seba), **Ontológia** (katalóg, hierarchia, pravidlá, SPARQL konzola), **Dokumenty** (indexované PDF) a **Ako to funguje**.

### Ukážka aplikácie

Snímky sú z aplikácie spustenej lokálne na vlastnom počítači.

Porovnanie oboch režimov na tej istej otázke. Čistý RAG cenu nepozná, s ontológiou ju systém doplní:

![Porovnanie čistého RAG a RAG + ontológia](img/porovnanie.png)

Odpoveď s rozbalenými faktami z ontológie. Trieda „novinka“ je odvodená z roku vydania:

![Chat s faktami z ontológie](img/chat.png)

Katalóg produktov z ontológie s odvodenými cenovými triedami:

![Karta Ontológia](img/ontologia.png)

## 9. Obsah repozitára

| Súbor alebo priečinok | Na čo slúži |
|---|---|
| `src/app.py` | webová aplikácia (Streamlit) |
| `src/rag.py` | vyhľadávanie, zostavenie promptu, volanie LLM, ochrana proti zacykleniu |
| `src/ontology.py` | načítanie OWL, odvodzovanie, rozpoznanie entít, fakty, rozšírenie dotazu |
| `src/ingest.py` | PDF → chunky → embeddingy → ChromaDB |
| `src/evaluate.py` | porovnanie čistého RAG a RAG + ontológia |
| `src/verify_ontology.py` | overenie ontológie reasonerom HermiT (potrebuje Javu) |
| `src/config.py` | nastavenia (modely, veľkosť chunkov, top-k) |
| `ontology/` | ontológia v2 a jej verzia po odvodení |
| `data/pdf/` | 10 PDF dokumentov výrobcov |
| `tests/` | 12 automatických testov (pytest) |
| `docs/` | dokumentácia, výsledky porovnania, výstup reasonera, zdroje PDF |
| `setup.ps1`, `run.ps1` | inštalačný a spúšťací skript |
| `requirements.txt` | zoznam Python knižníc s verziami |
