"""Testy KOSZYKA xPartner (zamawianie): XML zgodny z dokumentacją metody order, adresy, odpowiedź, uprawnienie – bez xPartner."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from oferty import koszyk as K, silnik as S, zamowienia as Z  # noqa: E402

# Przykład z dokumentacji xPartner (XML API → Zamówienia → order), z danymi zmyślonymi.
DOC = ('<?xml version="1.0" encoding="UTF-8"?><order><recipientId>8588</recipientId><deliveryPlaceId>9063</deliveryPlaceId>'
       '<document>Invoice</document><payment>Transfer</payment><comment></comment><extInvoiceDescription></extInvoiceDescription>'
       '<extOrderNumber>AY7091013</extOrderNumber><products><product><productId>93284</productId><quantity>2</quantity></product></products></order>')


def _zam(**kw):
    d = {"recipientId": 8588, "deliveryPlaceId": 9063, "numer": "AY7091013", "pozycje": [{"id": 93284, "ilosc": 2}]}
    d.update(kw)
    return d


def test_order_xml_identyczny_z_przykladem_dokumentacji():
    assert K.order_xml(_zam()) == DOC


def test_order_bez_ceny_faktura_przelew_zawsze():
    x = K.order_xml(_zam(document="Receipt", payment="Cash", pozycje=[{"id": 1, "ilosc": 4, "price": 1.0}]))
    r = ET.fromstring(x)
    assert r.findtext("document") == "Invoice" and r.findtext("payment") == "Transfer"
    assert "price" not in x and r.find("products/product/quantity").text == "4"


def test_order_nowy_adres_jednorazowy():
    x = K.order_xml(_zam(nowy_adres={"name": "Jan Nowak", "street": "ul. Pankiewicza 10/12A", "zipCode": "64-100", "city": "Leszno",
                                     "phone": "600100200", "vatin": "", "receivingPerson": "Jan"}))
    r = ET.fromstring(x)
    n = r.find("newDeliveryPlace")
    assert [c.tag for c in n] == ["recipientId", "name", "street", "zipCode", "city", "country", "vatin", "email", "phone", "receivingPerson"]
    assert n.findtext("recipientId") == "8588" and n.findtext("country") == "PL" and n.findtext("zipCode") == "64100"
    assert r.findtext("deliveryPlaceId") == "9063"   # wymagane także przy adresie jednorazowym
    assert [c.tag for c in r][-2:] == ["newDeliveryPlace", "products"]


def test_adres_limity_i_wymagane():
    for zly, txt in (({"name": "", "street": "a", "zipCode": "1", "city": "x"}, "Nazwa"),
                     ({"name": "a", "street": "x" * 36, "zipCode": "1", "city": "x"}, "Ulica")):
        try:
            K.order_xml(_zam(nowy_adres=zly))
            assert False
        except K.Blad as e:
            assert txt in str(e)


def test_pola_ascii_wzor_i_dlugosc():
    x = ET.fromstring(K.order_xml(_zam(numer="OF/2026/11/09-1141 Łódź_ż!" + "9" * 40, opis="DW 5444L – Kowalski, Żółć")))
    nr, op = x.findtext("extOrderNumber"), x.findtext("extInvoiceDescription")
    assert len(nr) <= 35 and nr.startswith("OF/2026/11/09-1141 Lodz z")
    assert op == "DW 5444L Kowalski Zolc"
    for v in (nr, op):
        assert K.WZOR_OPIS.match(v)


def test_uwagi_escape_i_limit():
    x = K.order_xml(_zam(uwagi="a<b & c"))
    assert ET.fromstring(x).findtext("comment") == "a<b & c"
    try:
        K.order_xml(_zam(uwagi="x" * 256))
        assert False
    except K.Blad:
        pass


def test_zle_ilosci_i_brak_adresu():
    for d in (_zam(pozycje=[]), _zam(pozycje=[{"id": 1, "ilosc": 0}]), _zam(pozycje=[{"id": 1, "ilosc": 500}]), _zam(deliveryPlaceId=0)):
        try:
            K.order_xml(d)
            assert False
        except K.Blad:
            pass


def test_wynik_kilka_zamowien_i_bledy():
    ok = (b"<response><success>true</success><orders><order><orderNo>1</orderNo><warehouseName>Ruda</warehouseName><orderXP>XP/1</orderXP>"
          b"<extOrderNumber>A</extOrderNumber></order><order><orderNo>2</orderNo><warehouseName>Opole</warehouseName><orderXP>XP/2</orderXP>"
          b"</order></orders><errors/></response>")
    z, uw = K.czytaj_wynik(ok)
    assert uw == []
    assert [x["nr"] for x in z] == ["XP/1", "XP/2"] and z[1]["magazyn"] == "Opole"
    zle = ("<response><success>false</success><errors><error>Wybrano nieodpowiednie miejsce dostawy.</error></errors></response>").encode()
    try:
        K.czytaj_wynik(zle)
        assert False
    except K.Blad as e:
        assert "miejsce dostawy" in str(e)


def test_adresy_z_getDeliveryData_tylko_wroclaw():
    xml = ("<response><success>true</success><recipients><recipient><recipientId>10</recipientId><name>LATEX</name><deliveryPlaces>"
           "<deliveryPlace><deliveryPlaceId>20</deliveryPlaceId><name>LATEX SERWIS WROCŁAW</name><street>Krakowska 1</street>"
           "<zipCode>50-001</zipCode><city>Wrocław</city></deliveryPlace><deliveryPlace><deliveryPlaceId>21</deliveryPlaceId>"
           "<name>LATEX SERWIS WROCLAW SERWIS_500</name><street>X 1</street><zipCode>45-001</zipCode><city>Opole</city></deliveryPlace>"
           "<deliveryPlace><deliveryPlaceId>22</deliveryPlaceId><name>LATEX OPOLE</name><street>KRAPKOWICKA 18A</street>"
           "<zipCode>45-001</zipCode><city>Opole</city></deliveryPlace></deliveryPlaces></recipient></recipients></response>")
    stary = Z.api_xml
    Z.api_xml = lambda cfg, m, **kw: Z.parsuj(xml.encode())
    try:
        a = K.adresy({}, ["Latex Wrocław"])
        assert K.adresy({}, ["Latex Opole"])[0]["deliveryPlaceId"] == 22
    finally:
        Z.api_xml = stary
    assert len(a) == 1 and a[0]["recipientId"] == 10 and a[0]["deliveryPlaceId"] == 20
    Z.api_xml = lambda cfg, m, **kw: Z.parsuj(xml.replace("Wrocław", "Opole").replace("WROCŁAW", "X").encode())
    try:
        K.adresy({}, ["Latex Wrocław"])
        assert False
    except K.Blad:
        pass
    finally:
        Z.api_xml = stary


def test_czesciowy_sukces_to_nie_blad():
    z, uw = K.czytaj_wynik(b"<response><success>false</success><orders><order><orderXP>XP/1</orderXP></order></orders>"
                           b"<errors><error>Brak w magazynie B</error></errors></response>")
    assert z[0]["nr"] == "XP/1" and "Brak w magazynie B" in uw


def test_odswiez_stan_za_maly():
    gp = lambda cfg, pid: {"nazwa": "X", "netto": 100.0, "brutto_zak": 123.0, "netto_kat": 150.0, "ilosc": 3, "magazyny": {"Opole": 3}}
    r = K.odswiez({}, [{"id": 1, "ilosc": 4}, {"id": 2, "ilosc": 2}], gp)
    assert not r[0]["ok"] and "3 szt" in r[0]["blad"] and r[1]["ok"]


def test_uprawnienie_zamawiania():
    stare = dict(S.KONTO)
    try:
        S.KONTO.update(admin=False, zamawianie=False)
        code, _ = S.handle("/api/koszyk/zamow", _zam())
        assert code == 403
        S.KONTO.update(zamawianie=True)
        code, r = S.handle("/api/koszyk/zamow", _zam(pozycje=[]))
        assert code == 400 and "pusty" in r["error"]
    finally:
        S.KONTO.clear(); S.KONTO.update(stare)


def test_zamow_wysyla_post_xml_po_sprawdzeniu_stanow():
    wyslane = {}
    stare = (K.wyslij, S.get_product, dict(S.KONTO), K.adresy)
    K.adresy = lambda cfg, odd: [{"recipientId": 8588, "deliveryPlaceId": 9063}]   # adres z listy oddziału
    def _wyslij(cfg, x, dziennik=None):
        wyslane["dziennik"] = dziennik
        return wyslane.setdefault("xml", x) and b"<response><success>true</success><orders><order><orderXP>XP/9</orderXP></order></orders></response>"
    K.wyslij = _wyslij
    S.get_product = lambda cfg, pid: {"netto": 10.0, "ilosc": 9, "nazwa": "X"}
    log = []
    S.KONTO.update(admin=True, dziennik=lambda *a: log.append(a))
    try:
        code, r = S.handle("/api/koszyk/zamow", _zam())
        assert code == 200 and r["zamowienia"][0]["nr"] == "XP/9" and wyslane["xml"] == DOC
        assert log == [] and "dostawa" in wyslane["dziennik"]   # wpis w dzienniku robi serwer, program podaje szczegóły
        S.get_product = lambda cfg, pid: {"netto": 10.0, "ilosc": 1, "nazwa": "X"}
        wyslane.clear()
        code, r = S.handle("/api/koszyk/zamow", _zam())
        assert code == 409 and not wyslane
    finally:
        K.wyslij, S.get_product, K.adresy = stare[0], stare[1], stare[3]
        S.KONTO.clear(); S.KONTO.update(stare[2])


def test_posrednik_xpartner_bez_hasla_w_programie():
    """Hasło B2B nie trafia do komputera: zapytania idą przez funkcję serwera „xpartner”, program nie zna hasła."""
    import io
    import json
    import urllib.error
    from oferty import koszyk, okno, silnik, xp, zamowienia
    wyslane = []

    def posr(m, params, body=None, timeout=30, dziennik=None, oddzial=""):
        wyslane.append((m, params, body))
        if m == "order":
            raise xp.BrakOdpowiedzi("Brak odpowiedzi xPartner (błąd serwera 502)")
        return b"<root><success>true</success><productsCount>0</productsCount></root>"
    stary = xp.POSREDNIK
    xp.POSREDNIK = posr
    try:
        cfg = {"login": "", "password": ""}           # bez hasła w programie
        assert silnik.api_call(cfg, productName="205/55 R16") == (0, [])
        zamowienia.api_xml(cfg, "getOpenOrders", orderXp="")
        assert [w[0] for w in wyslane] == ["productsList", "getOpenOrders"]
        assert "login" not in wyslane[0][1] and "pass" not in wyslane[0][1]
        assert wyslane[1][1] == {}                       # puste parametry nie idą do serwera
        try:
            koszyk.wyslij(cfg, "<order/>")
        except koszyk.Blad as e:
            assert "czy zamówienie powstało" in str(e)
        else:
            raise AssertionError("brak błędu")
    finally:
        xp.POSREDNIK = stary

    # odpowiedzi serwera → komunikaty dla pracownika
    stare = okno.urllib.request.urlopen, okno._token
    okno._token = lambda: "t"

    def odp(kod, tresc):
        def f(req, timeout=None):
            assert json.loads(req.data)["m"] == "order" and req.full_url.endswith("/functions/v1/xpartner")
            raise urllib.error.HTTPError(req.full_url, kod, "x", None, io.BytesIO(json.dumps(tresc).encode()))
        return f
    try:
        okno.urllib.request.urlopen = odp(403, {"error": "Brak uprawnienia do zamawiania w xPartner – poproś administratora."})
        try:
            okno.posrednik_xpartner("order", {}, "<order/>")
        except xp.BrakOdpowiedzi:
            raise AssertionError("odmowa to nie brak odpowiedzi")
        except xp.Blad as e:
            assert "zamawiania" in str(e)
        okno.urllib.request.urlopen = odp(502, {"error": "Brak połączenia z xPartner (TimeoutError)"})
        try:
            okno.posrednik_xpartner("order", {}, "<order/>")
        except xp.BrakOdpowiedzi as e:
            assert "TimeoutError" in str(e)
        okno.urllib.request.urlopen = odp(404, {})
        try:
            okno.posrednik_xpartner("order", {}, "<order/>")
        except xp.Blad as e:
            assert "nie jest jeszcze uruchomiony" in str(e)
    finally:
        okno.urllib.request.urlopen, okno._token = stare


def test_podzial_na_czesci_po_50_szt():
    """Decyzja właściciela 2026-11-17: 100 szt. jednej opony = 2 zamówienia po 50 (jak na stronie xPartner); inne opony w części 1."""
    assert K.CZESC_SZT == 50 and K.MAX_SZT == 200
    assert K.czesci([{"id": 1, "ilosc": 100}, {"id": 2, "ilosc": 4}]) == [[{"id": 1, "ilosc": 50}, {"id": 2, "ilosc": 4}], [{"id": 1, "ilosc": 50}]]
    assert K.czesci([{"id": 1, "ilosc": 120}]) == [[{"id": 1, "ilosc": 50}], [{"id": 1, "ilosc": 50}], [{"id": 1, "ilosc": 20}]]
    assert K.czesci([{"id": 1, "ilosc": 4}]) == [[{"id": 1, "ilosc": 4}]]


def test_zamow_100_szt_w_dwoch_czesciach_i_czesciowy_blad():
    xmle = []
    stare = (K.wyslij, S.get_product, dict(S.KONTO), K.adresy)
    K.adresy = lambda cfg, odd: [{"recipientId": 8588, "deliveryPlaceId": 9063}]   # adres z listy oddziału
    blad_w = {"n": 0}

    def _wyslij(cfg, x, dziennik=None):
        xmle.append((x, dziennik))
        if blad_w["n"] and len(xmle) == blad_w["n"]:
            raise K.Blad("Brak odpowiedzi xPartner (502) – sprawdź w xPartner („📦 Zamówienia”), czy zamówienie powstało")
        return b"<response><success>true</success><orders><order><orderXP>XP/%d</orderXP></order></orders></response>" % len(xmle)
    K.wyslij = _wyslij
    S.get_product = lambda cfg, pid: {"netto": 10.0, "ilosc": 500, "nazwa": "X"}
    S.KONTO.update(admin=True)
    zam = dict(_zam(), pozycje=[{"id": 270722, "ilosc": 100}, {"id": 5, "ilosc": 4}])
    try:
        code, r = S.handle("/api/koszyk/zamow", zam)
        assert code == 200 and r["czesci"] == 2 and [z["nr"] for z in r["zamowienia"]] == ["XP/1", "XP/2"], r
        assert "<productId>270722</productId><quantity>50</quantity>" in xmle[0][0] and "<productId>5</productId>" in xmle[0][0]
        assert "<quantity>50</quantity>" in xmle[1][0] and "<productId>5</productId>" not in xmle[1][0]
        assert xmle[0][1]["czesc"] == "1/2" and xmle[1][1]["czesc"] == "2/2"
        # druga część nie przeszła: numer pierwszej + to, czego nie wysłano
        xmle.clear(); blad_w["n"] = 2
        code, r = S.handle("/api/koszyk/zamow", zam)
        assert code == 200 and [z["nr"] for z in r["zamowienia"]] == ["XP/1"] and r["wyslane_czesci"] == 1
        assert r["niewyslane"] == [{"id": 270722, "ilosc": 50}] and "Część 2 z 2" in r["blad_czesci"]
        # pierwsza część nie przeszła: zwykły błąd (nic nie powstało po naszej stronie)
        xmle.clear(); blad_w["n"] = 1
        code, r = S.handle("/api/koszyk/zamow", zam)
        assert code == 400 and len(xmle) == 1
        # ponad 200 szt. jednej opony – blokada przed wysłaniem
        xmle.clear(); blad_w["n"] = 0
        code, r = S.handle("/api/koszyk/zamow", dict(_zam(), pozycje=[{"id": 1, "ilosc": 201}]))
        assert code == 400 and not xmle
    finally:
        K.wyslij, S.get_product, K.adresy = stare[0], stare[1], stare[3]
        S.KONTO.clear(); S.KONTO.update(stare[2])


def test_stan_suma_magazynow_przy_obcieciu_do_50():
    """2026-11-18: xPartner podaje maks. 50 (łącznie i w magazynie) – 50 + 50 w dwóch magazynach = 100, nie „tylko 50”."""
    p = {"id": 267527, "nazwa": "FIRESTONE", "ilosc": 50, "netto": 307.52, "brutto_zak": 378.25, "netto_kat": 587.0, "attrs": {},
         "magazyny": {"Bydgoszcz": 50, "Czechowice-Dziedzice": 50, "Opole": 0}}
    (x,) = K.odswiez({}, [{"id": 267527, "ilosc": 80}], lambda cfg, pid: dict(p))
    assert x["stan"] == 100 and x["ok"] is True and x["blad"] == ""
    from oferty import silnik as S
    xml = (b"<response><success>true</success><productsCount>1</productsCount><products><product><productId>1</productId>"
           b"<name>X</name><quantity>50</quantity><netDiscountPrice>10</netDiscountPrice><stock><item><warehouseName>A</warehouseName>"
           b"<quantity>50</quantity></item><item><warehouseName>B</warehouseName><quantity>50</quantity></item></stock></product></products></response>")
    assert S.parse_products(xml)[1][0]["ilosc"] == 100


def test_50_plus_nie_blokuje_wiekszej_ilosci():
    """2026-11-23: jeden magazyn „50” = „50+” – 70 szt. nie może być blokowane jako „tylko 50”; 49 to dokładna liczba."""
    p = {"id": 254805, "nazwa": "WINDFORCE", "ilosc": 50, "netto": 144.9, "attrs": {}, "magazyny": {"Czechowice-Dziedzice": 50}}
    (x,) = K.odswiez({}, [{"id": 254805, "ilosc": 70}], lambda cfg, pid: dict(p))
    assert x["ok"] is True and x["blad"] == "" and x["obciete"] is True
    p["magazyny"] = {"Czechowice-Dziedzice": 49}; p["ilosc"] = 49
    (x,) = K.odswiez({}, [{"id": 254805, "ilosc": 70}], lambda cfg, pid: dict(p))
    assert x["ok"] is False and "tylko 49" in x["blad"]


# --- konta xPartner oddziałów (2026-12-18) ---------------------------------------------------------------------
_XML_ODD = ("<response><success>true</success><recipients><recipient><recipientId>10</recipientId><name>X</name><deliveryPlaces>"
            "<deliveryPlace><deliveryPlaceId>30</deliveryPlaceId><name>STANGUM</name><street>ul. Wrocławska 139</street>"
            "<zipCode>45-837</zipCode><city>Opole</city></deliveryPlace>"
            "<deliveryPlace><deliveryPlaceId>22</deliveryPlaceId><name>LATEX OPOLE</name><street>KRAPKOWICKA 18A</street>"
            "<zipCode>45-001</zipCode><city>Opole</city></deliveryPlace></deliveryPlaces></recipient></recipients></response>")


def test_adresy_stangum_tylko_wroclawska_139():
    stary = Z.api_xml
    Z.api_xml = lambda cfg, m, **kw: Z.parsuj(_XML_ODD.encode())
    try:
        a = K.adresy({}, ["Stangum Opole"])
        assert [x["deliveryPlaceId"] for x in a] == [30]
        assert [x["deliveryPlaceId"] for x in K.adresy({}, ["Latex Opole"])] == [22]
        Z.api_xml = lambda cfg, m, **kw: Z.parsuj(_XML_ODD.replace("Wrocławska 139", "Inna 1").encode())
        try:
            K.adresy({}, ["Stangum Opole"]); assert False
        except K.Blad as e:
            assert "Stangum" in str(e)            # błąd mówi, którego oddziału brakuje
    finally:
        Z.api_xml = stary


def test_koszyk_kilka_oddzialow_wymaga_oddzialu():
    stare = dict(S.KONTO)
    try:
        S.KONTO.update(admin=False, zamawianie=True, oddzialy=["Latex Opole", "Stangum Opole"])
        for t in ("/api/koszyk/adresy", "/api/koszyk/zamow"):
            code, r = S.handle(t, _zam())
            assert code == 400 and "oddział" in r["error"].lower(), (t, r)
            code, r = S.handle(t, _zam(oddzial="Latex Wrocław"))   # nie jego oddział
            assert code == 403, (t, r)
    finally:
        S.KONTO.clear(); S.KONTO.update(stare)


def test_zamow_adres_spoza_oddzialu_409():
    stare = (K.wyslij, S.get_product, dict(S.KONTO), K.adresy)
    wyslane = []
    K.wyslij = lambda cfg, x, dziennik=None: wyslane.append(x) or b"<response><success>true</success></response>"
    S.get_product = lambda cfg, pid: {"netto": 10.0, "ilosc": 9, "nazwa": "X"}
    pytania = []
    K.adresy = lambda cfg, odd: pytania.append(list(odd)) or [{"recipientId": 10, "deliveryPlaceId": 30}]
    S.KONTO.update(admin=False, zamawianie=True, oddzialy=["Latex Opole", "Stangum Opole"])
    try:
        code, r = S.handle("/api/koszyk/zamow", _zam(oddzial="Stangum Opole"))   # 8588/9063 to nie adres Stangum
        assert code == 409 and not wyslane and pytania[-1] == ["Stangum Opole"], r
    finally:
        K.wyslij, S.get_product, K.adresy = stare[0], stare[1], stare[3]
        S.KONTO.clear(); S.KONTO.update(stare[2])


def test_zamow_jeden_oddzial_nigdy_cudzy():
    """Zgłoszenie 2026-12-28: konto z samym Wrocławiem i koszyk Opola po innej osobie – nic nie wychodzi, także u administratora."""
    stare = (K.wyslij, S.get_product, dict(S.KONTO), K.adresy)
    wyslane, pytania = [], []
    K.wyslij = lambda cfg, x, dziennik=None: wyslane.append(cfg.get("oddzial_xp")) or b"<response><success>true</success></response>"
    S.get_product = lambda cfg, pid: {"netto": 10.0, "ilosc": 9, "nazwa": "X"}
    K.adresy = lambda cfg, odd: pytania.append(list(odd)) or [{"recipientId": 10, "deliveryPlaceId": 30}]
    try:
        for admin in (True, False):
            S.KONTO.update(admin=admin, zamawianie=True, oddzialy=["Latex Wrocław"], oddzialy_konta=["Latex Wrocław"])
            for t in ("/api/koszyk/adresy", "/api/koszyk/odswiez", "/api/koszyk/zamow"):
                code, r = S.handle(t, _zam(oddzial="Latex Opole"))
                assert code == 403 and "Latex Opole" in r["error"], (t, code, r)
        assert not wyslane and not pytania
        assert S.handle("/api/koszyk/adresy", _zam())[0] == 200 and pytania[-1] == ["Latex Wrocław"]   # bez oddziału = jedyny oddział konta
    finally:
        K.wyslij, S.get_product, K.adresy = stare[0], stare[1], stare[3]
        S.KONTO.clear(); S.KONTO.update(stare[2])


def test_posrednik_dostaje_oddzial_oferty():
    from oferty import xp
    stary, got = xp.POSREDNIK, {}
    def posr(m, params, body=None, timeout=30, dziennik=None, oddzial=""):
        got["o"] = oddzial
        return b"<root><success>true</success><productsCount>0</productsCount></root>"
    xp.POSREDNIK = posr
    try:
        xp.zapytanie({"oddzial_xp": "Stangum Opole"}, "productsList", {})
        assert got["o"] == "Stangum Opole"
        xp.zapytanie({}, "productsList", {})
        assert got["o"] == ""
    finally:
        xp.POSREDNIK = stary
