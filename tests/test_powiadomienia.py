"""POWIADOMIENIA przy ofercie (2026-12-19): tekst, filtr „do przyjęcia”, okno programu z listą i „Przyjąłem”."""
import os

from _wspolne import temp_data  # noqa: F401 – ustawia ścieżkę do app/

P1 = {"id": 7, "created_at": "2026-12-19T18:58:00Z", "oddzial": "Stangum Opole", "rodzaj": "zamowione",
      "nadawca": "michal@x.pl", "nadawca_nazwa": "Michał Rabiega", "klient": "Jan Kowalski", "telefon": "600100200",
      "rej": "OP 12345", "towar": "Optimo 205/55 R16 · 4 szt.", "zamowienie": "884512", "termin": "pon 22.12 10:00",
      "zlecenie": "Z/1234", "uwagi": "+ TPMS", "oid": "o1", "przyjal": None}
P2 = dict(P1, id=8, rodzaj="umowiony", rej="DW 1", klient="", towar="", zamowienie="", zlecenie="", uwagi="",
          nadawca="ja@x.pl", przyjal=None)
P3 = dict(P1, id=6, przyjal="a@x.pl", przyjal_nazwa="Anna", przyjete_at="2026-12-19T19:00:00Z")


def test_tekst_jak_wzor_instrukcji():
    import powiadomienia as P
    t = P.tekst(P1).split("\n")
    assert t[0] == "✅ ZAMÓWIONE + UMÓWIONY – Stangum Opole: OP 12345 · Jan Kowalski"
    assert "Towar: Optimo 205/55 R16 · 4 szt. – zam. xPartner 884512" in t
    assert "Wizyta: pon 22.12 10:00 – zlecenie Integra 7: Z/1234" in t and t[-1] == "Uwagi: + TPMS"
    assert P.tekst(P2) == "📅 UMÓWIONY – Stangum Opole: DW 1\nTel.: 600100200\nWizyta: pon 22.12 10:00"


def test_do_przyjecia_bez_wlasnych_i_przyjetych():
    import powiadomienia as P
    assert [p["id"] for p in P.nowe([P1, P2, P3], "JA@x.pl")] == [7]


def test_odmiana():
    import powiadomienia as P
    assert [P.ile(n) for n in (1, 2, 5, 12, 22)] == ["1 nieprzyjęte powiadomienie", "2 nieprzyjęte powiadomienia",
        "5 nieprzyjętych powiadomień", "12 nieprzyjętych powiadomień", "22 nieprzyjęte powiadomienia"]


def test_prosba_otworz_oferte():
    import powiadomienia as P
    P.prosba_zapisz(P1)
    assert P.prosba_odbierz() == {"oid": "o1", "szukaj": "OP 12345", "nowa": False, "historia": False}
    assert P.prosba_odbierz() is None   # jednorazowa


class _Sesja:
    email = "ja@x.pl"

    def __init__(self):
        self.wolania = []

    def branches(self):
        return ["Stangum Opole"]

    def can(self, m):
        return m == "oferty"

    def call(self, method, path, body=None, prefer=None):
        self.wolania.append((method, path, body))
        if "rpc/powiadomienie_przyjmij" in path:
            P1["przyjal"], P1["przyjal_nazwa"] = "ja@x.pl", "Ja"
            return P1
        return [P1, P2, P3]


def test_okno_programu_lista_i_przyjecie():
    if not os.environ.get("DISPLAY"):
        print("  (pominięty – brak ekranu)")
        return
    import tkinter as tk
    import powiadomienia as P
    from powiadomienia.zakladka import PowiadomieniaMixin
    from ui import Fonts

    class Okno(PowiadomieniaMixin, tk.Tk):
        pass
    w = Okno()
    try:
        w.withdraw()
        w.session, w.fonts, w.pages = _Sesja(), Fonts(w), {}
        dymki = []
        w._pow_dymek = lambda t1, t2: dymki.append((t1, t2))
        head = tk.Frame(w)
        w.powiadomienia_przycisk(head)
        w._pow_po(P.pobierz(w.session, w.session.branches()))
        assert w.pow_btn.cget("text").endswith("(1)") and len(dymki) == 1   # start: jedno zbiorcze
        w._pow_po([dict(P1, id=9), P1, P2, P3])                              # nowy wpis -> dymek
        assert len(dymki) == 2 and "Michał Rabiega" in dymki[-1][0]
        w.powiadomienia_okno()
        ok = w._pow_okno
        w.update()
        teksty = [x.cget("text") for x in _wszystkie(ok) if isinstance(x, tk.Label)]
        assert any("Przyjąłem" == t for t in teksty) and any("czeka na serwis" in t for t in teksty)
        ok.przyjmij(7)
        for _ in range(50):
            w.update()
            if any(c[1].endswith("powiadomienie_przyjmij") for c in w.session.wolania):
                break
        assert any(c[2] == {"p_id": 7} for c in w.session.wolania)
    finally:
        P1["przyjal"] = None
        w.destroy()


def _wszystkie(x):
    for c in x.winfo_children():
        yield c
        yield from _wszystkie(c)
