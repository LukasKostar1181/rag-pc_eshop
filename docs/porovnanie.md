# Porovnanie: čistý RAG vs. RAG + ontológia

Model: `qwen2.5:7b`, embeddingy: `bge-m3`, top-k = 5. Vygenerované skriptom `src/evaluate.py` (2026-12-15 16:15).

Metrika **pokrytie faktov** = podiel očakávaných údajov (čísla, názvy), ktoré sa objavili v odpovedi. **Zdroj** = či sa medzi top-k úryvkami našiel očakávaný dokument.


## Súhrn

| # | Otázka | Testuje | Čistý RAG | RAG + ontológia |
|---|---|---|---|---|
| Q1 | Koľko stojí grafická karta RTX 4090 a koľko má CUDA jadier? | cena (ontológia) + parameter (PDF) | 50% | 100% |
| Q2 | Aké úložiská máte v ponuke a koľko stoja? | trieda → podtriedy a jedince (expanzia) | 25% | 100% |
| Q3 | Aké komponenty obsahuje zostava Alienware Aurora R16? | vzťah ObsahujeKomponent | 0% | 100% |
| Q4 | Ktoré produkty sú novinky? | odvodená trieda Novinka (reasoning) | 0% | 100% |
| Q5 | Do akej cenovej kategórie patrí monitor LG UltraGear 27GR95QE a akú má obnovovaciu frekvenciu? | odvodená cenová trieda + PDF | 50% | 100% |
| Q6 | Akú sekvenčnú rýchlosť čítania má Samsung 990 Pro? | čisto technická otázka z PDF | 100% | 100% |
| Q7 | Aká je záruka na disk WD Red Plus? | PDF (záruka) | 100% | 100% |
| Q8 | S ktorým procesorom je kompatibilná pamäť Kingston Fury Beast? | symetrická vlastnosť JeKompatibilnySo | 0% | 100% |
| Q9 | Aký typ pamäte a akú maximálnu kapacitu RAM podporuje server Dell PowerEdge T160? | PDF (server) | 100% | 100% |
| Q10 | Ktoré produkty od výrobcu Logitech predávate a koľko stoja? | inverzná vlastnosť JeVyrobcomProduktu | 50% | 100% |
| | **Priemer** | | **48%** | **100%** |

## Q1. Koľko stojí grafická karta RTX 4090 a koľko má CUDA jadier?
*Testuje: cena (ontológia) + parameter (PDF). Očakávané údaje: 1899, 16384*


### Čistý RAG — pokrytie 50%, zdroj ✅

- Zdroje: [1] nvidia_ada_gpu_architecture_rtx4090.pdf s.12; [2] nvidia_ada_gpu_architecture_rtx4090.pdf s.29; [3] nvidia_ada_gpu_architecture_rtx4090.pdf s.14; [4] nvidia_ada_gpu_architecture_rtx4090.pdf s.13; [5] nvidia_ada_gpu_architecture_rtx4090.pdf s.30

> Cena GeForce RTX 4090 nie je uvedená v poskytnutých úryvkoch [1] - [5]. V dostupných podkladoch to nie je uvedené. 
> 
> GeForce RTX 4090 má 16 384 CUDA jedra [2].


### RAG + ontológia — pokrytie 100%, zdroj ✅

- Entity: `NVIDIA_RTX_4090`
- Rozšírený dotaz: _Koľko stojí grafická karta RTX 4090 a koľko má CUDA jadier? | NVIDIA RTX 4090_
- Počet faktov z ontológie: 6
- Zdroje: [1] nvidia_ada_gpu_architecture_rtx4090.pdf s.12; [2] nvidia_ada_gpu_architecture_rtx4090.pdf s.29; [3] nvidia_ada_gpu_architecture_rtx4090.pdf s.14; [4] nvidia_ada_gpu_architecture_rtx4090.pdf s.13; [5] nvidia_ada_gpu_architecture_rtx4090.pdf s.3

> Grafická karta RTX 4090 stojí 1899 € [ontológia]. Má 16384 CUDA jadier [2].


## Q2. Aké úložiská máte v ponuke a koľko stoja?
*Testuje: trieda → podtriedy a jedince (expanzia). Očakávané údaje: 990, Red, 179, 109*


### Čistý RAG — pokrytie 25%

- Zdroje: [1] wd_red_plus_product_brief.pdf s.1; [2] wd_red_plus_product_brief.pdf s.2; [3] wd_red_plus_product_brief.pdf s.2; [4] samsung_990_pro_datasheet.pdf s.4; [5] dell_poweredge_t160_technical_guide.pdf s.18

> Naše úložiská v ponuke sú:
> 
> - WD Red® Plus s kapacitou 2TB, ktoré sa hodí pre malé a stredné podniky a domáce pracovné miesta. Tieto disky sú dostupné na základe ich technických parametrou výše uvedených v úryvku [1].
> 
> V dostupných podkladoch to nie je uvedené, aké konkrétne ceny majú tieto disky.


### RAG + ontológia — pokrytie 100%

- Entity: `Ulozisko`
- Rozšírený dotaz: _Aké úložiská máte v ponuke a koľko stoja? | HDD (pevný disk), SSD disk, Samsung 990 Pro 2TB, WD Red Plus 4TB_
- Počet faktov z ontológie: 3
- Zdroje: [1] wd_red_plus_product_brief.pdf s.1; [2] samsung_990_pro_datasheet.pdf s.4; [3] wd_red_plus_product_brief.pdf s.2; [4] samsung_990_pro_datasheet.pdf s.3; [5] wd_red_plus_product_brief.pdf s.2

> V ponuke máte dve úložiská:
> 
> 1. WD Red Plus 4TB (HDD, 109 €) [ontológia]
> 2. Samsung 990 Pro 2TB (SSD disk, 179 €) [ontológia]


## Q3. Aké komponenty obsahuje zostava Alienware Aurora R16?
*Testuje: vzťah ObsahujeKomponent. Očakávané údaje: 4090, 990, Kingston, 14400F*


### Čistý RAG — pokrytie 0%

- Zdroje: [1] dell_poweredge_t160_spec_sheet.pdf s.2; [2] dell_poweredge_t160_spec_sheet.pdf s.2; [3] dell_poweredge_t160_technical_guide.pdf s.14; [4] dell_poweredge_t160_technical_guide.pdf s.5; [5] nvidia_ada_gpu_architecture_rtx4090.pdf s.8

> V dostupných podkladoch to nie je uvedené.


### RAG + ontológia — pokrytie 100%

- Entity: `Alienware_Aurora_R16`, `Komponent`
- Rozšírený dotaz: _Aké komponenty obsahuje zostava Alienware Aurora R16? | Alienware Aurora R16, Intel Core i5 14400F, Kingston Fury Beast 32GB, NVIDIA RTX 4090, Samsung 990 Pro 2TB, grafická karta, HDD (pevný disk), operačná pamäť (RAM), procesor, SSD disk, úložisko, AMD Radeon RX 7800 XT, AMD Ryzen 7 7800X3D, Apple M3 Max, Intel Core Ultra 7 155H, WD Red Plus 4TB_
- Počet faktov z ontológie: 9
- Zdroje: [1] dell_xps_14_9440_owners_manual.pdf s.25; [2] nvidia_ada_gpu_architecture_rtx4090.pdf s.14; [3] samsung_990_pro_datasheet.pdf s.3; [4] kingston_fury_beast_ddr5_32gb_datasheet.pdf s.1; [5] nvidia_ada_gpu_architecture_rtx4090.pdf s.30

> Alienware Aurora R16 obsahuje následujúce komponenty:
> - Intel Core i5 14400F (procesor) [ontológia]
> - Kingston Fury Beast 32GB (operačná pamäť (RAM)) [ontológia]
> - NVIDIA RTX 4090 (grafická karta) [ontológia]
> - Samsung 990 Pro 2TB (SSD disk) [ontológia]


## Q4. Ktoré produkty sú novinky?
*Testuje: odvodená trieda Novinka (reasoning). Očakávané údaje: XPS, PowerEdge, 14400F*


### Čistý RAG — pokrytie 0%

- Zdroje: [1] intel_core_14th_gen_desktop_product_brief.pdf s.7; [2] intel_core_14th_gen_desktop_product_brief.pdf s.3; [3] intel_core_14th_gen_desktop_product_brief.pdf s.7; [4] intel_core_14th_gen_desktop_product_brief.pdf s.5; [5] intel_core_14th_gen_desktop_product_brief.pdf s.1

> Novinky sú Intel® Core™ i9 desktop procesory 14. generácie [1]. Tieto procesory využívajú Intel®ovo hybridné architektúrne riešenie [3] a poskytujú nové funkcie ako Intel® Dynamic Memory Boost [6], [11], podporu Intel® Wi-Fi 7 (5 Gig) [2] a Bluetooth LE Audio podporu [2].


### RAG + ontológia — pokrytie 100%

- Entity: `Novinka`
- Rozšírený dotaz: _Ktoré produkty sú novinky? | Dell PowerEdge T160, Dell XPS 14, Intel Core i5 14400F_
- Počet faktov z ontológie: 2
- Zdroje: [1] dell_poweredge_t160_technical_guide.pdf s.5; [2] dell_xps_14_9440_owners_manual.pdf s.14; [3] dell_poweredge_t160_spec_sheet.pdf s.1; [4] dell_poweredge_t160_spec_sheet.pdf s.2; [5] dell_poweredge_t160_technical_guide.pdf s.7

> Novinky sú Intel Core i5 14400F, Dell PowerEdge T160 a Dell XPS 14. [ontológia]


## Q5. Do akej cenovej kategórie patrí monitor LG UltraGear 27GR95QE a akú má obnovovaciu frekvenciu?
*Testuje: odvodená cenová trieda + PDF. Očakávané údaje: stredn, 240*


### Čistý RAG — pokrytie 50%, zdroj ✅

- Zdroje: [1] lg_ultragear_27gr95qe_owners_manual.pdf s.24; [2] lg_ultragear_27gr95qe_owners_manual.pdf s.25; [3] lg_ultragear_27gr95qe_owners_manual.pdf s.1; [4] lg_ultragear_27gr95qe_owners_manual.pdf s.4; [5] lg_ultragear_27gr95qe_owners_manual.pdf s.22

> Cena a obnovovacia frekvencia pre monitor LG UltraGear 27GR95QE nie sú uvedené v poskytnutých dokumentoch. Obnovovacia frekvencia je 240 Hz, čo je uvedené v [1].


### RAG + ontológia — pokrytie 100%, zdroj ✅

- Entity: `LG_UltraGear_27GR95QE`
- Rozšírený dotaz: _Do akej cenovej kategórie patrí monitor LG UltraGear 27GR95QE a akú má obnovovaciu frekvenciu? | LG UltraGear 27GR95QE_
- Počet faktov z ontológie: 5
- Zdroje: [1] lg_ultragear_27gr95qe_owners_manual.pdf s.24; [2] lg_ultragear_27gr95qe_owners_manual.pdf s.1; [3] lg_ultragear_27gr95qe_owners_manual.pdf s.4; [4] lg_ultragear_27gr95qe_owners_manual.pdf s.25; [5] lg_ultragear_27gr95qe_owners_manual.pdf s.3

> Monitor LG UltraGear 27GR95QE patrí do strednej cenové triedy [1], [ontológia]. Jeho obnovovacia frekvencia je 240 Hz [1].


## Q6. Akú sekvenčnú rýchlosť čítania má Samsung 990 Pro?
*Testuje: čisto technická otázka z PDF. Očakávané údaje: 7450*


### Čistý RAG — pokrytie 100%, zdroj ✅

- Zdroje: [1] samsung_990_pro_datasheet.pdf s.3; [2] samsung_990_pro_datasheet.pdf s.3; [3] samsung_990_pro_datasheet.pdf s.4; [4] samsung_990_pro_datasheet.pdf s.1; [5] samsung_990_pro_datasheet.pdf s.5

> Samsung 990 Pro má sekvenčnú rýchlosť čítania 7,450 MB/s. Toto je uvedené v [2].


### RAG + ontológia — pokrytie 100%, zdroj ✅

- Entity: `Samsung_990_Pro_2TB`
- Rozšírený dotaz: _Akú sekvenčnú rýchlosť čítania má Samsung 990 Pro? | Samsung 990 Pro 2TB_
- Počet faktov z ontológie: 6
- Zdroje: [1] samsung_990_pro_datasheet.pdf s.3; [2] samsung_990_pro_datasheet.pdf s.3; [3] samsung_990_pro_datasheet.pdf s.4; [4] samsung_990_pro_datasheet.pdf s.1; [5] samsung_990_pro_datasheet.pdf s.5

> Samsung 990 Pro má sekvenčnú rýchlosť čítania 7,450 MB/s. Toto sa vyskytuje v technických spektrikách [1].


## Q7. Aká je záruka na disk WD Red Plus?
*Testuje: PDF (záruka). Očakávané údaje: 3 rok|3-roč|3 roč|tri rok|troj*


### Čistý RAG — pokrytie 100%, zdroj ✅

- Zdroje: [1] wd_red_plus_product_brief.pdf s.1; [2] wd_red_plus_product_brief.pdf s.2; [3] wd_red_plus_product_brief.pdf s.1; [4] wd_red_plus_product_brief.pdf s.2; [5] wd_red_plus_product_brief.pdf s.2

> Záruka na disk WD Red Plus je 3-ročná omezená záruka [1].


### RAG + ontológia — pokrytie 100%, zdroj ✅

- Entity: `WD_Red_Plus_4TB`
- Rozšírený dotaz: _Aká je záruka na disk WD Red Plus? | WD Red Plus 4TB_
- Počet faktov z ontológie: 6
- Zdroje: [1] wd_red_plus_product_brief.pdf s.1; [2] wd_red_plus_product_brief.pdf s.2; [3] wd_red_plus_product_brief.pdf s.1; [4] wd_red_plus_product_brief.pdf s.2; [5] wd_red_plus_product_brief.pdf s.2

> Záruka na disk WD Red Plus je 3 roky. Toto je uvedené v [1], kde sa píše: "Backed by World-Class Support and Warranty / As an industry-leading hard drive manufacturer, Western Digital stands behind their NAS storage solutions with the assurance of a 3-year limited warranty5 and world-class support services for hassle free data storage."


## Q8. S ktorým procesorom je kompatibilná pamäť Kingston Fury Beast?
*Testuje: symetrická vlastnosť JeKompatibilnySo. Očakávané údaje: 7800X3D, 14400F*


### Čistý RAG — pokrytie 0%

- Zdroje: [1] kingston_fury_beast_ddr5_32gb_datasheet.pdf s.1; [2] kingston_fury_beast_ddr5_32gb_datasheet.pdf s.2; [3] intel_core_14th_gen_desktop_product_brief.pdf s.6; [4] intel_core_14th_gen_desktop_product_brief.pdf s.5; [5] dell_poweredge_t160_technical_guide.pdf s.7

> Kompatibilná pamäť Kingston Fury Beast je s Intel® Core™ desktop procesormi 14. generácie, ktoré podporujú DDR5-6000 rýchlosť [1].
> 
> [1] (zdroj: kingston_fury_beast_ddr5_32gb_datasheet.pdf, strana 1) FACTORIES TIMING PARAMETERS: XMP Profile #1: DDR5-6000 CL40-40-40 @1.35V


### RAG + ontológia — pokrytie 100%

- Entity: `Kingston_Fury_Beast_32GB`, `Procesor`
- Rozšírený dotaz: _S ktorým procesorom je kompatibilná pamäť Kingston Fury Beast? | Kingston Fury Beast 32GB, AMD Ryzen 7 7800X3D, Apple M3 Max, Intel Core Ultra 7 155H, Intel Core i5 14400F_
- Počet faktov z ontológie: 9
- Zdroje: [1] kingston_fury_beast_ddr5_32gb_datasheet.pdf s.2; [2] dell_xps_14_9440_owners_manual.pdf s.16; [3] kingston_fury_beast_ddr5_32gb_datasheet.pdf s.1; [4] dell_xps_14_9440_owners_manual.pdf s.25; [5] intel_core_14th_gen_desktop_product_brief.pdf s.6

> Kingston Fury Beast 32GB je kompatibilná s AMD Ryzen 7 7800X3D a Intel Core i5 14400F. [ontológia]


## Q9. Aký typ pamäte a akú maximálnu kapacitu RAM podporuje server Dell PowerEdge T160?
*Testuje: PDF (server). Očakávané údaje: DDR5*


### Čistý RAG — pokrytie 100%, zdroj ✅

- Zdroje: [1] dell_poweredge_t160_spec_sheet.pdf s.2; [2] dell_poweredge_t160_technical_guide.pdf s.5; [3] dell_poweredge_t160_technical_guide.pdf s.16; [4] dell_poweredge_t160_technical_guide.pdf s.5; [5] dell_poweredge_t160_spec_sheet.pdf s.1

> Server Dell PowerEdge T160 podporuje 4 DDR5 DIMM sloty, ktoré môžu nosiť neregistrované ECC DDR5 UDIMMY a maximálne 32 GB per DIMM [1].
> 
> [1] (zdroj: dell_poweredge_t160_spec_sheet.pdf, strana 2)


### RAG + ontológia — pokrytie 100%, zdroj ✅

- Entity: `Dell_PowerEdge_T160`, `Operacna_pamat`
- Rozšírený dotaz: _Aký typ pamäte a akú maximálnu kapacitu RAM podporuje server Dell PowerEdge T160? | Dell PowerEdge T160, Intel Core i5 14400F, WD Red Plus 4TB, Kingston Fury Beast 32GB_
- Počet faktov z ontológie: 9
- Zdroje: [1] dell_poweredge_t160_technical_guide.pdf s.16; [2] kingston_fury_beast_ddr5_32gb_datasheet.pdf s.1; [3] wd_red_plus_product_brief.pdf s.2; [4] dell_poweredge_t160_spec_sheet.pdf s.2; [5] dell_poweredge_t160_technical_guide.pdf s.5

> Server Dell PowerEdge T160 podporuje DDR5 UDIMM pamäť a maximálnu kapacitu je 32 GB per DIMM. Toto je zaznamenané v dokumente [4], kde sa uvedené sú technické specefikácie servera.


## Q10. Ktoré produkty od výrobcu Logitech predávate a koľko stoja?
*Testuje: inverzná vlastnosť JeVyrobcomProduktu. Očakávané údaje: Master, Keys, 109, 119*


### Čistý RAG — pokrytie 50%

- Zdroje: [1] logitech_mx_master_3s_mx_keys_manual.pdf s.1; [2] logitech_mx_master_3s_mx_keys_manual.pdf s.14; [3] logitech_mx_master_3s_mx_keys_manual.pdf s.15; [4] wd_red_plus_product_brief.pdf s.2; [5] dell_poweredge_t160_spec_sheet.pdf s.3

> Predávame dve produkty od výrobcu Logitech:
> 
> 1. Logitech MX Master 3S - Wireless Performance Mouse s ultra-rýchlostnou preklikávaním, ergonómickou konštrukciou, 8K DPI, sledovanie na skla, tiché klikanie, USB-C, Bluetooth, kompatibilné s Windows, Linux, Chrome, farba šedá [1].
> 2. Logitech YR0073 MX Keys Advanced Wireless Illuminated Keyboard pre Mac s osvetlením pod klávesami, Bluetooth, USB-C, kompatibilné s MacBook Pro, MacBook Air, iMac, iPad, metalová konštrukcia, farba silvrá [1].
> 
> Ceny nie sú uvedené v poskytnutých úryvkoch [1].


### RAG + ontológia — pokrytie 100%

- Entity: `Logitech`
- Rozšírený dotaz: _Ktoré produkty od výrobcu Logitech predávate a koľko stoja? | Logitech_
- Počet faktov z ontológie: 2
- Zdroje: [1] logitech_mx_master_3s_mx_keys_manual.pdf s.1; [2] logitech_mx_master_3s_mx_keys_manual.pdf s.14; [3] logitech_mx_master_3s_mx_keys_manual.pdf s.15; [4] logitech_mx_master_3s_mx_keys_manual.pdf s.8; [5] logitech_mx_master_3s_mx_keys_manual.pdf s.12

> Logitech predávate Logitech MX Keys S a Logitech MX Master 3S. Ceny sú nasledovné:
> - Logitech MX Keys S: 119 € [ontológia]
> - Logitech MX Master 3S: 109 € [ontológia]
