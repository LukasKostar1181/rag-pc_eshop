"""Testy ontológie a prepojenia (nepotrebujú Ollamu).  Spustenie:  python -m pytest tests -q"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from ontology import get_ontology  # noqa: E402

onto = get_ontology()


def test_pocty():
    assert len(onto.products()) == 16
    assert len(onto.instances("Vyrobca")) == 10
    assert {d.name for d in onto.defined} == {"Nizka_trieda", "Stredna_trieda", "Vyssia_trieda", "Premiova_trieda", "Novinka"}


def test_cenove_triedy_podla_ONTOLOGIA_md():
    expected = {
        "AMD_Ryzen_7_7800X3D": "Stredna_trieda", "Intel_Core_i5_14400F": "Nizka_trieda",
        "NVIDIA_RTX_4090": "Vyssia_trieda", "AMD_Radeon_RX_7800_XT": "Stredna_trieda",
        "Kingston_Fury_Beast_32GB": "Nizka_trieda", "Samsung_990_Pro_2TB": "Nizka_trieda",
        "WD_Red_Plus_4TB": "Nizka_trieda", "Dell_XPS_14": "Vyssia_trieda",
        "Apple_MacBook_Pro_16": "Premiova_trieda", "Alienware_Aurora_R16": "Premiova_trieda",
        "Dell_PowerEdge_T160": "Vyssia_trieda", "LG_UltraGear_27GR95QE": "Stredna_trieda",
        "Logitech_MX_Master_3S": "Nizka_trieda", "Logitech_MX_Keys_S": "Nizka_trieda",
        "Intel_Core_Ultra_7_155H": None, "Apple_M3_Max": None,
    }
    for p, c in expected.items():
        assert onto.price_class(p) == c, p


def test_novinky():
    assert onto.instances("Novinka") == ["Dell_PowerEdge_T160", "Dell_XPS_14", "Intel_Core_i5_14400F"]


def test_nadtriedy_a_disjunkcie():
    assert {"SSD", "Ulozisko", "Komponent", "Typ_produktu"} <= onto.types["Samsung_990_Pro_2TB"]
    assert "Drahe_produkty" in onto.types["NVIDIA_RTX_4090"]
    # nikto nesmie byť naraz v disjunktných triedach
    for i in onto.individuals:
        t = onto.types[i]
        assert not ({"Drahe_produkty", "Dostupne_produkty"} <= t)
        assert not ({"Typ_produktu", "Vyrobca"} <= t)


def test_symetria_a_inverzia():
    assert onto.obj["Kingston_Fury_Beast_32GB"]["JeKompatibilnySo"] == {"AMD_Ryzen_7_7800X3D", "Intel_Core_i5_14400F"}
    assert onto.obj["NVIDIA_RTX_4090"]["MaVyrobcu"] == {"NVIDIA"}
    assert "Alienware_Aurora_R16" in onto.part_of["NVIDIA_RTX_4090"]


def test_rozpoznanie_entit():
    names = lambda q: {e.name for e in onto.find_entities(q)}  # noqa: E731
    assert names("Koľko stojí RTX 4090?") == {"NVIDIA_RTX_4090"}
    assert names("Aké úložiská máte?") == {"Ulozisko"}
    assert names("Chcem grafickú kartu") == {"Graficka_karta"}
    assert names("dell xps 14 vs macbook pro") == {"Dell_XPS_14", "Apple_MacBook_Pro_16"}
    assert "Mys" in names("Aká myš je najlepšia?")
    assert "Mys" not in names("Myslím, že potrebujem monitor")


def test_expanzia():
    related, terms = onto.expand(onto.find_entities("Aké úložiská máte?"))
    assert set(related) == {"Samsung_990_Pro_2TB", "WD_Red_Plus_4TB"}
    assert any("SSD" in t for t in terms)


def test_sparql():
    rows = onto.sparql("SELECT ?p WHERE { ?p :MaVyrobcu :Dell }")
    assert len(rows) == 3
