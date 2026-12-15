"""Test ochrany proti zacykleniu odpovede (nepotrebuje Ollamu)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rag import LOOP_NOTE, is_looping, strip_loop  # noqa: E402


def test_zachyti_opakovanie_slova():
    assert is_looping("má tento SSD " + "sériu " * 10)


def test_zachyti_opakovanie_frazy():
    assert is_looping("Úvod. " + "rýchlosť čítania 7450 MB/s a " * 6)


def test_normalny_text_nie_je_slucka():
    assert not is_looping("SSD disk Samsung 990 Pro má sekvenčné čítanie až 7450 MB/s [1], "
                          "kým HDD WD Red Plus dosahuje rádovo 200 MB/s [2]. SSD je teda rýchlejší.")
    assert not is_looping("Novinky: a, b, c, d.")


def test_strip_loop():
    assert strip_loop("má sériu sériu sériu" + LOOP_NOTE) == "má sériu" + LOOP_NOTE
    assert strip_loop("bez slučky") == "bez slučky"
