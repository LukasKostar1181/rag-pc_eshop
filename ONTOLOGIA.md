# Ontológia počítačového e-shopu – popis (v2)

Súbor: `pocitacovy-eshop-v2.owl` (formát RDF/XML, vytvorený v štýle OWL API / Protégé)
Base IRI: `http://www.semanticweb.org/lukas/ontologies/2026/9/pocitacovy-eshop#`
Názvy entít sú po slovensky bez diakritiky, slová sú oddelené `_`. Anotácie `rdfs:label` nie sú, názov je priamo v IRI.

## Triedy (hierarchia)

```
owl:Thing
├── Typ_produktu                       (SubClassOf: MaVyrobcu some Vyrobca)
│   ├── Pocitac                        (SubClassOf: ObsahujeKomponent some Procesor)
│   │   ├── Stolny_pocitac
│   │   ├── Notebook
│   │   └── Server
│   ├── Komponent
│   │   ├── Procesor
│   │   ├── Graficka_karta
│   │   ├── Operacna_pamat
│   │   └── Ulozisko
│   │       ├── SSD
│   │       └── HDD
│   └── Periferia
│       ├── Monitor
│       ├── Klavesnica
│       └── Mys
├── Vyrobca                            (SubClassOf: JeVyrobcomProduktu some Typ_produktu)
├── Cenova_kategoria
│   ├── Dostupne_produkty
│   │   ├── Nizka_trieda     ≡ Typ_produktu and Cena some int[>=0]    and Cena some int[<300]
│   │   └── Stredna_trieda   ≡ Typ_produktu and Cena some int[>=300]  and Cena some int[<1000]
│   └── Drahe_produkty
│       ├── Vyssia_trieda    ≡ Typ_produktu and Cena some int[>=1000] and Cena some int[<2000]
│       └── Premiova_trieda  ≡ Typ_produktu and Cena some int[>=2000]
└── Novinka                  ≡ Typ_produktu and RokVydania some int[>=2024]
```

Disjunkcie: {Typ_produktu, Vyrobca}, {Pocitac, Komponent, Periferia}, {Stolny_pocitac, Notebook, Server}, {Procesor, Graficka_karta, Operacna_pamat, Ulozisko}, {Monitor, Klavesnica, Mys}, {Nizka_trieda, Stredna_trieda}, {Vyssia_trieda, Premiova_trieda}, SSD ⟂ HDD, Drahe_produkty ⟂ Dostupne_produkty.
**Typ_produktu NIE JE disjunktná s Cenova_kategoria**, lebo produkty sa do cenových tried odvodzujú. Disjunkcia by spôsobila nekonzistenciu.

Všetci jedinci sú navzájom rôzni (`owl:AllDifferent`).

## Objektové vlastnosti

| Vlastnosť | Doména → Rozsah | Charakteristika |
|---|---|---|
| MaVyrobcu | Typ_produktu → Vyrobca | Functional, inverzná k JeVyrobcomProduktu |
| JeVyrobcomProduktu | Vyrobca → Typ_produktu | – |
| ObsahujeKomponent | Pocitac → Komponent | – |
| JeKompatibilnySo | Komponent → Komponent | Symmetric |

## Dátové vlastnosti (všetky Functional)

| Vlastnosť | Doména | Typ |
|---|---|---|
| Cena | Typ_produktu | xsd:integer (EUR, približná cena) |
| RokVydania | Typ_produktu | xsd:integer |
| KrajinaVyrobcu | Vyrobca | xsd:string |

## Jedince

### Výrobcovia (typ Vyrobca)
| Jedinec | KrajinaVyrobcu |
|---|---|
| AMD, Intel, NVIDIA, Kingston, Dell, Apple, Western_Digital | USA |
| Samsung, LG | Juzna Korea |
| Logitech | Svajciarsko |

### Produkty
| Jedinec | Typ | MaVyrobcu | Cena € | Rok | ObsahujeKomponent / JeKompatibilnySo | Odvodená cenová trieda |
|---|---|---|---|---|---|---|
| AMD_Ryzen_7_7800X3D | Procesor | AMD | 389 | 2023 | kompatibilný s Kingston_Fury_Beast_32GB | Stredna |
| Intel_Core_i5_14400F | Procesor | Intel | 199 | 2024 | kompatibilný s Kingston_Fury_Beast_32GB | Nizka (+ Novinka) |
| Intel_Core_Ultra_7_155H | Procesor | Intel | – | 2023 | (mobilný čip, nepredáva sa samostatne) | – |
| Apple_M3_Max | Procesor | Apple | – | 2023 | (čip v MacBooku, nepredáva sa samostatne) | – |
| NVIDIA_RTX_4090 | Graficka_karta | NVIDIA | 1899 | 2022 | | Vyssia |
| AMD_Radeon_RX_7800_XT | Graficka_karta | AMD | 499 | 2023 | | Stredna |
| Kingston_Fury_Beast_32GB | Operacna_pamat | Kingston | 119 | 2023 | (kompatibilita odvodená zo symetrie) | Nizka |
| Samsung_990_Pro_2TB | SSD | Samsung | 179 | 2022 | | Nizka |
| WD_Red_Plus_4TB | HDD | Western_Digital | 109 | 2020 | | Nizka |
| Dell_XPS_14 | Notebook | Dell | 1599 | 2024 | obsahuje Intel_Core_Ultra_7_155H | Vyssia (+ Novinka) |
| Apple_MacBook_Pro_16 | Notebook | Apple | 2899 | 2023 | obsahuje Apple_M3_Max | Premiova |
| Alienware_Aurora_R16 | Stolny_pocitac | Dell | 2499 | 2023 | obsahuje Intel_Core_i5_14400F, NVIDIA_RTX_4090, Kingston_Fury_Beast_32GB, Samsung_990_Pro_2TB | Premiova |
| Dell_PowerEdge_T160 | Server | Dell | 1290 | 2024 | obsahuje Intel_Core_i5_14400F, WD_Red_Plus_4TB | Vyssia (+ Novinka) |
| LG_UltraGear_27GR95QE | Monitor | LG | 799 | 2023 | | Stredna |
| Logitech_MX_Master_3S | Mys | Logitech | 109 | 2022 | | Nizka |
| Logitech_MX_Keys_S | Klavesnica | Logitech | 119 | 2023 | | Nizka |

Ceny sú približné, ilustračné hodnoty. Zostavy Alienware a PowerEdge sú zjednodušené, slúžia na ukážku vzťahu ObsahujeKomponent.

## Čo má odvodiť reasoner (HermiT)
- zaradenie produktov do Nizka/Stredna/Vyssia/Premiova_trieda podľa `Cena` (stĺpec vyššie; nie je zadané ručne)
- zaradenie do `Novinka` podľa `RokVydania >= 2024`
- inverzné `JeVyrobcomProduktu` (sú zadané aj explicitne) a symetrické `JeKompatibilnySo`
- nadtriedy (napr. Samsung_990_Pro_2TB je aj Ulozisko, Komponent, Typ_produktu)

**Overené (25. 11. 2026):** HermiT cez owlready2 (`src/verify_ontology.py`). Ontológia je konzistentná, nemá nesplniteľné triedy a všetky zaradenia v tabuľke vyššie sa potvrdili. Výstup: `docs/reasoner_vystup.txt`, odvodená ontológia: `ontology/pocitacovy-eshop-v2-inferred.owl`.

## Tipy na SPARQL (rdflib)
```sparql
PREFIX : <http://www.semanticweb.org/lukas/ontologies/2026/9/pocitacovy-eshop#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
# všetky produkty s typom, výrobcom a cenou
SELECT ?p ?typ ?v ?cena WHERE {
  ?p a ?typ ; :MaVyrobcu ?v .
  OPTIONAL { ?p :Cena ?cena }
  ?typ rdfs:subClassOf* :Typ_produktu .
}
```
rdflib sám neodvodzuje. Cenovú triedu treba buď vypočítať v Pythone alebo SPARQL podľa hraníc vyššie, alebo použiť owlready2 so `sync_reasoner()`.
