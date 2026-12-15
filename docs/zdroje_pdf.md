# Zdroje PDF (data/pdf/)

Stiahnuté 25. 11. 2026. Preferované boli oficiálne domény výrobcov. Kde oficiálny PDF nebol dostupný, použila sa kópia originálneho dokumentu výrobcu od distribútora (označené *).

| Súbor | Produkt v ontológii | Strany | Chunky | Zdroj |
|---|---|---|---|---|
| `samsung_990_pro_datasheet.pdf` | Samsung_990_Pro_2TB | 5 | 7 | [Samsung 990 PRO Data Sheet Rev. 1.0](https://download.semiconductor.samsung.com/resources/data-sheet/Samsung_NVMe_SSD_990_PRO_Datasheet_Rev.1.0_10129514072296.pdf) |
| `wd_red_plus_product_brief.pdf` | WD_Red_Plus_4TB | 2 | 6 | [WD Red Plus product brief](https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/product/internal-drives/wd-red-plus-hdd/product-brief-western-digital-wd-red-plus-hdd.pdf) |
| `kingston_fury_beast_ddr5_32gb_datasheet.pdf` | Kingston_Fury_Beast_32GB | 2 | 2 | [Kingston KF560C40BB-32](https://www.kingston.com/datasheets/KF560C40BB-32.pdf) |
| `nvidia_ada_gpu_architecture_rtx4090.pdf` | NVIDIA_RTX_4090 | 41 | 67 | [NVIDIA Ada GPU Architecture v2.02](https://images.nvidia.com/aem-dam/Solutions/geforce/ada/nvidia-ada-gpu-architecture.pdf) |
| `dell_poweredge_t160_spec_sheet.pdf` | Dell_PowerEdge_T160 | 3 | 5 | [PowerEdge T160 spec sheet](https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-t160-spec-sheet.pdf) |
| `dell_poweredge_t160_technical_guide.pdf` | Dell_PowerEdge_T160 | 49 | 75 | [PowerEdge T160 Technical Guide](https://www.delltechnologies.com/asset/en-nz/products/servers/technical-support/poweredge-t160-technical-guide.pdf) |
| `dell_xps_14_9440_owners_manual.pdf` | Dell_XPS_14 | 110 | 155 | * [XPS 14 9440 Owner's Manual Rev. A03](https://cdn.iceshop.nl/objects/mmo_124820107_1733936281_7272_2552611.pdf) |
| `intel_core_14th_gen_desktop_product_brief.pdf` | (Intel – rad procesorov, i5-14400F nie je menovite) | 7 | 10 | * [Intel Core 14th Gen Desktop Product Brief](https://www.rutronik.com/fileadmin/Rutronik/News/Knowledge/Product_News/2023/KW43/Intel-Core-14th-Gen-Desktop-Product-Brief.pdf) |
| `lg_ultragear_27gr95qe_owners_manual.pdf` | LG_UltraGear_27GR95QE | 26 | 31 | * [LG 27GR95QE Owner's Manual](https://inquirecontent2.ingrammicro.com/User-Manual/1081923110.pdf) |
| `logitech_mx_master_3s_mx_keys_manual.pdf` | Logitech_MX_Master_3S, Logitech_MX_Keys_S | 18 | 17 | * [návody Logitech MX Master 3S + MX Keys](https://m.media-amazon.com/images/I/91lMwKAi1CL.pdf) (MX Keys je príbuzný starší model, nie presne MX Keys S) |

**Spolu: 10 PDF, 263 strán, 375 chunkov.**

Produkty v ontológii **bez PDF**: AMD Ryzen 7 7800X3D a AMD Radeon RX 7800 XT (nájdené odkazy na PDF na amd.com pri sťahovaní vracali chybu 404), Alienware Aurora R16 (voľne dostupné oficiálne PDF sa nepodarilo nájsť), Apple MacBook Pro 16 / M3 Max, Intel Core Ultra 7 155H a Intel Core i5-14400F (Intel brief opisuje celý rad, tento model menovite nie). Ceny, zloženie a vzťahy týchto produktov systém berie **z ontológie**. PDF sa dajú doplniť kedykoľvek: vložiť do `data/pdf/` a spustiť `python src/ingest.py`. Názov súboru by mal obsahovať názov produktu, napríklad `amd_ryzen_7_7800x3d_….pdf`, aby sa dokument automaticky označil entitou.
