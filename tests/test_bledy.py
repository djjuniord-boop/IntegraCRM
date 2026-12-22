"""Rejestr błędów: maskowanie danych, brak powtórek, kolejka bez internetu, błąd wysyłki nie robi pętli."""
import json

from _wspolne import temp_data  # noqa: F401 – ustawia ścieżkę do app/


def _czysto(tmp):
    import bledy
    import paths
    bledy.KOLEJKA = tmp / "bledy_kolejka.jsonl"
    paths.LOG_PATH, paths.DATA_DIR = tmp / "error.log", tmp
    bledy._ostatnie.clear()
    bledy.WYSLIJ = None
    return bledy


def test_bledy_kolejka_i_maski():
    import tempfile
    from pathlib import Path
    import paths
    stare = (paths.LOG_PATH, paths.DATA_DIR)
    tmp = Path(tempfile.mkdtemp())
    b = _czysto(tmp)
    stara_kolejka = b.KOLEJKA
    try:
        t = b.bez_danych("jan@firma.pl tel 600 100 200, auto DW 12345 i 205/55 R16")
        assert "jan@" not in t and "600 100" not in t and "12345" not in t and "205/55 R16" in t, t
        for x in ("dw 12345", "DW-12345", "71 123 45 67", "WVWZZZ1KZAW123456"):
            assert "[" in b.bez_danych(x) and x not in b.bez_danych("auto " + x), b.bez_danych(x)
        h = b.bez_hasel("Dane nie są zgodne z wymaganymi (login, hasło)=(jan, tajne1)")
        assert "tajne1" not in h and "jan" not in h, h
        try:
            raise ValueError("coś nie działa dla OP 12345")
        except ValueError as e:
            assert b.zglos(e, "test", polecenie="/api/x") is True
            assert b.zglos(e, "test") is False                       # powtórka w ciągu minuty
        assert "ValueError" in (tmp / "error.log").read_text(encoding="utf-8")
        w = json.loads(b.KOLEJKA.read_text(encoding="utf-8").splitlines()[0])
        assert w[0] == "test" and w[1] == "ValueError" and "[nr rej.]" in w[2]["opis"] and "test_bledy.py" in w[2]["miejsce"], w

        def zle(*a):   # serwer niedostępny: wpis zostaje w kolejce, a sam błąd wysyłki nie tworzy nowego
            b.zglos("błąd wysyłki", "x")
            raise OSError("brak sieci")
        b.WYSLIJ = zle
        assert b.wyslij_kolejke() == 0 and len(b.KOLEJKA.read_text(encoding="utf-8").splitlines()) == 1
        wyslane = []
        b.WYSLIJ = lambda *a: wyslane.append(a)
        assert b.wyslij_kolejke() == 1 and wyslane[0][0] == "test" and not b.KOLEJKA.exists()
    finally:
        b.WYSLIJ = None
        b.KOLEJKA = stara_kolejka
        paths.LOG_PATH, paths.DATA_DIR = stare
