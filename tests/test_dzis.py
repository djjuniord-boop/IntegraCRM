"""Zakładka DZIŚ: kafle wg uprawnień i teksty z danych (bez okna)."""
import datetime

from _wspolne import temp_data  # noqa: F401 – ustawia ścieżkę do app/

PL = datetime.timezone(datetime.timedelta(hours=1))
TERAZ = datetime.datetime(2026, 11, 10, 9, 0, tzinfo=PL)


def test_kafle_wg_uprawnien():
    from dzis.zakladka import kafle_konta, pokaz_dzis
    assert kafle_konta(lambda m: m in ("crm", "historia")) == []                    # Kontrola CRM wygaszona (2026-12-22)
    assert kafle_konta(lambda m: m == "wyniki") == ["wyniki"]
    assert kafle_konta(lambda m: m in ("marza", "serwis")) == ["marza", "wyniki"]   # SERWIS QR wygaszony
    assert kafle_konta(lambda m: True) == ["marza", "wyniki", "oferty"]
    assert pokaz_dzis(["oferty"]) and pokaz_dzis(["marza", "wyniki"]) and not pokaz_dzis(["wyniki"]) and not pokaz_dzis([])


def test_oferty_na_ekranie_dzis():
    from dzis.zakladka import nazwa_oferty, podziel_oferty, skroc
    def r(st, dni, **k):
        t = (TERAZ - datetime.timedelta(days=dni)).isoformat()
        return dict({"oid": f"{st}{dni}", "status": st, "status_at": t, "created_at": t}, **k)
    o = podziel_oferty([r("wyslana", 1), r("wyslana", 2), r("wyslana", 5), r("nowa", 1), r("nowa", 8), r("przyjeta", 3),
                        r("odrzucona", 1), r("zamowiona", 1)], TERAZ)
    assert [x["oid"] for x in o["oddzwon"]] == ["wyslana5", "wyslana2"]   # najdłużej czekający pierwszy
    assert [x["oid"] for x in o["niewyslane"]] == ["nowa1"] and [x["oid"] for x in o["przyjete"]] == ["przyjeta3"]
    assert nazwa_oferty({"klient": "Firma X", "pojazdy": [{"rej": "DW 1", "pojazd": "Audi"}]}) == "Firma X · DW 1 Audi"
    assert nazwa_oferty({"klient": "", "pojazdy": [{"rozmiar": "205/55 R16"}]}) == "205/55 R16"
    assert nazwa_oferty({"typ": "felgi"}) == "Oferta felg" and skroc("abcdef", 4) == "abc…"


def test_teksty_kontroli_i_marzy():
    from dzis.zakladka import kiedy, tekst_kontroli, tekst_marzy
    assert kiedy(TERAZ.replace(hour=6, minute=40), TERAZ) == "dziś 06:40"
    assert kiedy(TERAZ - datetime.timedelta(days=1), TERAZ) == "wczoraj 09:00"
    assert tekst_kontroli(None) == ("Nie ma jeszcze sprawdzeń.", "brak")
    t, st = tekst_kontroli({"created_at": "2026-11-10T07:12:00+00:00", "missing": ["DW1", "DW2"], "mail_to": ""}, TERAZ)
    assert "brakowało 2 numerów" in t and "NIE wysłany" in t and st == "uwaga"
    t, st = tekst_kontroli({"created_at": "2026-11-10T07:12:00+00:00", "missing": [], "mail_to": ""}, TERAZ)
    assert "wszystko było w CRM" in t and st == "ok"
    t, st = tekst_marzy([{"branch": "wroclaw", "updated_at": "2026-11-10T05:40:00+00:00"},
                         {"branch": "opole", "updated_at": "2026-11-06T05:40:00+00:00"}], TERAZ)
    assert "Wrocław: dziś" in t and "od 4 dni bez aktualizacji" in t and st == "uwaga"
    assert tekst_marzy([], TERAZ)[1] == "uwaga"
