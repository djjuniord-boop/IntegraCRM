"""ZAMÓWIENIA xPartner – podgląd zamówień otwartych i faktur z konta xPartner pracownika (tylko odczyt).

Metody API (docs.xpartner.net.pl): getOpenOrders, getInvoices (od 2026-02-01), getInvoice (KSeF FA(3)).
Ten sam kod w aplikacji Android: mobile/www/zamowienia.js (test zgodności pilnuje, że liczą to samo).
Listy przewozowe (wysłane opony) wymagają tokenu głównego konta – na razie nie ma (zob. README).
"""
import datetime
import time
import re
import xml.etree.ElementTree as ET

API_URL = "https://xpartner.net.pl/index.php"
STATUSY = {1: "W kolejce", 2: "Przesłane", 3: "Oczekujące", 4: "Wczytane", 5: "Błąd", 6: "Zrealizowane"}
FAKTURA_NR = re.compile(r"^[A-Z]{2}\d{7}/\d{2}$")
FAKTURY_OD = "2026-02-01"          # xPartner: faktury najwcześniej od tej daty
FORMY_PLATNOSCI = {"1": "gotówka", "2": "karta", "3": "bon", "4": "czek", "5": "kredyt", "6": "przelew", "7": "mobilna"}


class Blad(Exception):
    pass


def _lok(tag):
    """Nazwa elementu bez przestrzeni nazw (KSeF ma xmlns)."""
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _dz(el, nazwa):
    for c in list(el) if el is not None else []:
        if _lok(c.tag) == nazwa:
            return c
    return None


def _t(el, nazwa, dom=""):
    c = _dz(el, nazwa)
    return (c.text or "").strip() if c is not None and c.text else dom


def _gr(x):
    """Zaokrąglenie do groszy „połówka w górę” – tak samo jak Math w zamowienia.js."""
    return int(x * 100 + (0.5 if x >= 0 else -0.5)) / 100


def _f(v):
    try:
        return _gr(float(str(v).replace(",", ".")))
    except (TypeError, ValueError):
        return 0.0


def _i(v):
    try:
        return int(float(str(v).replace(",", ".")))
    except (TypeError, ValueError):
        return 0


def _wszystkie(el, nazwa):
    return [c for c in el.iter() if _lok(c.tag) == nazwa] if el is not None else []


def api_xml(cfg, metoda, **params):
    from oferty import xp
    try:
        dane = xp.zapytanie(cfg, metoda, params, timeout=40)   # przez pośrednika na serwerze (hasło tam)
    except xp.Blad as e:
        raise Blad(str(e))
    return parsuj(dane)


def parsuj(dane):
    try:
        root = ET.fromstring(dane)
    except ET.ParseError:
        raise Blad("Nieprawidłowa odpowiedź xPartner (nie XML) – sprawdź login/hasło.")
    ok = (_t(root, "success") or _t(root, "productResult")).lower()
    bledy = [(e.text or "").strip() for e in _wszystkie(_dz(root, "errors"), "error") if (e.text or "").strip()]
    if ok == "false" or (bledy and ok != "true"):
        raise Blad("xPartner: " + ("; ".join(bledy) or "operacja nieudana"))
    return root


def _adres(el):
    if el is None:
        return {}
    return {k: _t(el, k) for k in ("name", "street", "zipCode", "city", "receivingPerson") if _t(el, k)}


def czytaj_zamowienia(root):
    out = [_zamowienie(o) for o in _wszystkie(_dz(root, "orders"), "order")]
    out.sort(key=lambda z: z["data"], reverse=True)
    return out


def _zamowienie(o):
    st = _i(_t(o, "status"))
    poz = []
    for p in _wszystkie(_dz(o, "products"), "product"):
        poz.append({"lp": _i(_t(p, "lineNumber")), "id": _i(_t(p, "productId")), "nazwa": _t(p, "productName"),
            "jedn": _t(p, "unit") or "szt", "ilosc": _i(_t(p, "quantity")), "zostalo": _i(_t(p, "quantityRemaining")),
            "dostepne": _i(_t(p, "quantityAvailable")), "cena": _f(_t(p, "unitNetPrice"))})
    return {"nr": _t(o, "orderXp"), "nr_erp": _t(o, "orderErp"), "nr_zew": _t(o, "extOrderNumber"),
                "waluta": (_t(o, "currency") or "pln").upper(), "netto": _f(_t(o, "totalNetPrice")),
                "data": _t(o, "createdAt"), "kto": _t(o, "createdBy"), "wazne_do": _t(o, "expirationDate"),
                "status": st, "status_txt": STATUSY.get(st, str(st or "?")), "magazyn": _t(o, "warehouseName"),
                "komentarz": _t(o, "comment"), "odbiorca": _adres(_dz(o, "recipient")), "dostawa": _adres(_dz(o, "deliveryPlace")),
                "pozycje": poz, "szt": sum(x["ilosc"] for x in poz), "do_wydania": sum(x["zostalo"] for x in poz)}


def czytaj_faktury(root):
    out = [{"nr": _t(f, "documentNumber"), "data": _t(f, "documentDate"), "platnosc": _t(f, "paymentMethod"),
            "magazyn": _t(f, "warehouse")} for f in _wszystkie(_dz(root, "invoices"), "invoice")]
    out.sort(key=lambda f: (f["data"], f["nr"]), reverse=True)
    return out


def czytaj_fakture(root):
    """Faktura KSeF FA(3) -> numer, daty, kwoty, pozycje (tylko to, co potrzebne do podglądu)."""
    fak = next((c for c in root.iter() if _lok(c.tag) == "Faktura"), None)
    if fak is None:
        raise Blad("Brak faktury w odpowiedzi xPartner.")
    fa = _dz(fak, "Fa")
    if fa is None:
        raise Blad("Faktura bez danych (brak sekcji Fa).")
    netto = _gr(sum(_f(c.text) for c in list(fa) if re.match(r"P_13_\d+$", _lok(c.tag))))
    vat = _gr(sum(_f(c.text) for c in list(fa) if re.match(r"P_14_\d+$", _lok(c.tag))))
    plat = _dz(fa, "Platnosc")
    zam = next((c for c in fa.iter() if _lok(c.tag) == "NrZamowienia"), None)
    poz = []
    for w in [c for c in list(fa) if _lok(c.tag) == "FaWiersz"]:
        ilosc, cena, wart = _f(_t(w, "P_8B")), _f(_t(w, "P_9A")), _f(_t(w, "P_11"))
        poz.append({"lp": _i(_t(w, "NrWierszaFa")), "nazwa": _t(w, "P_7"), "indeks": _t(w, "Indeks"), "jedn": _t(w, "P_8A"),
                    "ilosc": ilosc, "cena": cena, "wartosc": wart, "vat": _t(w, "P_12")})
    return {"nr": _t(fa, "P_2"), "data": _t(fa, "P_1"), "wz": _t(fa, "WZ"), "ksef": _t(_dz(root, "invoice"), "KsefNumber"),
            "netto": netto, "vat": vat, "brutto": _f(_t(fa, "P_15")), "waluta": _t(fa, "KodWaluty") or "PLN",
            "termin": _t(_dz(plat, "TerminPlatnosci"), "Termin") if plat is not None else "",
            "forma": FORMY_PLATNOSCI.get(_t(plat, "FormaPlatnosci"), _t(plat, "FormaPlatnosci")) if plat is not None else "",
            "zamowienie": (zam.text or "").strip() if zam is not None and zam.text else "", "pozycje": poz}


ZAM_XP = re.compile(r"^\d{11}$")
ZAM_ERP = re.compile(r"^\d{9}/\d{2}$")
_PAMIEC = {}   # (login, faktura) -> numery zamówień; (login, zamówienie) -> zamówienie zrealizowane (już się nie zmienia)
# Pamięć na dysku (2026-11-18): faktury i zamówienia zrealizowane się nie zmieniają – po ponownym uruchomieniu programu
# pobieramy z xPartner tylko nowe. Ścieżkę ustawia okno (data/zamowienia_pamiec.json); None = tylko w pamięci.
PLIK_PAMIECI = None
_PAMIEC_MAX = 6000
_wczytana = [False]


def _pamiec_wczytaj():
    if _wczytana[0] or not PLIK_PAMIECI:
        return
    _wczytana[0] = True
    try:
        import json
        with open(PLIK_PAMIECI, encoding="utf-8") as f:
            for k, v in (json.load(f) or {}).items():
                t = tuple(k.split("|", 2))
                if len(t) == 3 and t not in _PAMIEC:
                    _PAMIEC[t] = tuple(v) if t[1] == "F" else v
    except Exception:
        pass   # brak pliku / uszkodzony – pobierzemy od nowa


def _pamiec_zapisz():
    if not PLIK_PAMIECI:
        return
    try:
        import json
        import os
        wpisy = list(_PAMIEC.items())[-_PAMIEC_MAX:]
        tmp = str(PLIK_PAMIECI) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"|".join(k): (list(v) if k[1] == "F" else v) for k, v in wpisy}, f, ensure_ascii=False)
        os.replace(tmp, PLIK_PAMIECI)   # zapis atomowy
    except Exception:
        pass


def numery_zamowien(root):
    """Numery zamówień z faktury KSeF (bywa kilka; tylko poprawne numery xPartner/ERP)."""
    out = []
    for c in root.iter():
        if _lok(c.tag) == "NrZamowienia" and c.text:
            n = c.text.strip()
            if (ZAM_XP.match(n) or ZAM_ERP.match(n)) and n not in out:
                out.append(n)
    return out


def czytaj_zamowienie(root):
    o = _dz(root, "order")
    if o is None:
        raise Blad("Brak zamówienia w odpowiedzi xPartner.")
    return _zamowienie(o)


def _pozycje_faktury(root):
    """Pozycje faktury w kształcie pozycji zamówienia (do zamówień zamkniętych, które przychodzą bez pozycji)."""
    try:
        f = czytaj_fakture(root)
    except Exception:   # nietypowa faktura – bez pozycji, ale reszta historii działa
        return []
    return [{"lp": p["lp"], "id": _i(p["indeks"]), "nazwa": p["nazwa"], "jedn": p["jedn"] or "szt", "ilosc": _i(p["ilosc"]),
             "zostalo": 0, "dostepne": 0, "cena": p["cena"]} for p in f["pozycje"]]


OKNO_FAKTUR = 40   # xPartner getInvoices: maks. 40 dni na jedno zapytanie (dłuższy zakres jest po cichu ucinany)


def okna_dat(od, do, dni=OKNO_FAKTUR):
    """Zakres [od, do] pocięty na kawałki po maks. `dni` dni (włącznie), od najnowszego."""
    d1, d2 = datetime.date.fromisoformat(od), datetime.date.fromisoformat(do)
    out = []
    while d2 >= d1:
        p = max(d1, d2 - datetime.timedelta(days=dni - 1))
        out.append((p.isoformat(), d2.isoformat()))
        d2 = p - datetime.timedelta(days=1)
    return out


def faktury_okresu(cfg, od, do):
    """Faktury z całego zakresu – przy zakresie dłuższym niż 40 dni kilka zapytań (bez dubli)."""
    out, byly = [], set()
    for a, b in okna_dat(od, do):
        for f in czytaj_faktury(api_xml(cfg, "getInvoices", documentDateFrom=a, documentDateTo=b)):
            if f["nr"] not in byly:
                byly.add(f["nr"])
                out.append(f)
    out.sort(key=lambda f: (f["data"], f["nr"]), reverse=True)
    return out


def zamkniete(cfg, od, do, rownolegle=5):
    """Zamówienia z faktur z okresu (xPartner nie ma listy zamówień zamkniętych): faktura -> numer -> getOrder.
    Gdy xPartner nie odda zamówienia z faktury, pokazujemy je z danych faktury (nic nie znika z listy)."""
    import concurrent.futures as cf
    login = cfg.get("login", "") + ("|" + cfg["oddzial_xp"] if cfg.get("oddzial_xp") else "")   # konto oddziału (2026-12-18)
    _pamiec_wczytaj()
    fak = faktury_okresu(cfg, od, do)

    def z_ponowieniem(metoda, **p):   # xPartner bywa przeciążony – jedna ponowna próba po chwili
        try:
            return api_xml(cfg, metoda, **p)
        except Blad:
            time.sleep(1.5)
            return api_xml(cfg, metoda, **p)

    def nr_z_faktury(f):
        k = (login, "F", f["nr"])
        if k not in _PAMIEC:
            if FAKTURA_NR.match(f["nr"]):
                r = z_ponowieniem("getInvoice", invoiceNumber=f["nr"])
                _PAMIEC[k] = (numery_zamowien(r), _pozycje_faktury(r))
            else:
                _PAMIEC[k] = ([], [])
        return f, _PAMIEC[k]

    def zam(n):
        k = (login, "Z", n)
        if k in _PAMIEC:
            return _PAMIEC[k]
        z = czytaj_zamowienie(z_ponowieniem("getOrder", **({"orderXp": n} if ZAM_XP.match(n) else {"orderErp": n})))
        if z["status"] == 6:
            _PAMIEC[k] = z
        return z

    faktury_zam, poz_faktur, ile_zam, bledy, opis = {}, {}, {}, 0, []
    data_faktury = {f["nr"]: f["data"] for f in fak}
    bez_szczegolow = {}   # numer zamówienia -> powód (xPartner nie oddał zamówienia z faktury)
    with cf.ThreadPoolExecutor(rownolegle) as ex:
        for fu in [ex.submit(nr_z_faktury, f) for f in fak]:
            try:
                f, (nry, poz) = fu.result()
            except Exception as e:   # jedna nietypowa faktura nie może wyłączyć całej listy
                bledy += 1
                opis.append("faktura: " + (str(e) if isinstance(e, Blad) else e.__class__.__name__))
                continue
            poz_faktur[f["nr"]], ile_zam[f["nr"]] = poz, len(nry)
            for n in nry:
                faktury_zam.setdefault(n, []).append(f["nr"])
        wyn = {}
        for n, fu in [(n, ex.submit(zam, n)) for n in faktury_zam]:
            try:
                wyn[n] = fu.result()
            except Exception as e:
                bez_szczegolow[n] = str(e) if isinstance(e, Blad) else e.__class__.__name__
    # faktura bez numeru zamówienia (zakup telefoniczny / w hurtowni / korekta) – też na liście, żeby lista
    # zgadzała się z fakturami z e-maili (decyzja właściciela 2026-11-18)
    mag_faktury = {f["nr"]: f.get("magazyn") or "" for f in fak}
    bez_zam = [nr for nr, ile in ile_zam.items() if not ile]
    for nr in bez_zam:
        poz = poz_faktur.get(nr, [])
        wyn["F:" + nr] = {"nr": "", "nr_erp": "", "nr_zew": "", "status": 0, "status_txt": "faktura bez zamówienia",
                          "data": data_faktury.get(nr, ""), "kto": "", "wazne_do": "", "magazyn": mag_faktury.get(nr, ""),
                          "odbiorca": "", "dostawa": {}, "komentarz": "", "pozycje": poz, "faktury": [nr],
                          "netto": round(sum(p["ilosc"] * p["cena"] for p in poz), 2), "szt": sum(p["ilosc"] for p in poz),
                          "do_wydania": 0, "z_faktury": True, "bez_zamowienia": True,
                          "powod": "na fakturze nie ma numeru zamówienia z xPartner (np. zakup telefoniczny, w hurtowni albo korekta)"}
    for n, powod in bez_szczegolow.items():   # zamówienie znane tylko z faktury – pokazujemy je i tak
        fk = sorted(set(faktury_zam.get(n, [])))
        poz = [p for x in fk for p in poz_faktur.get(x, [])]
        wyn[n] = {"nr": n if ZAM_XP.match(n) else "", "nr_erp": n if ZAM_ERP.match(n) else "", "nr_zew": "", "status": 0,
                  "status_txt": "tylko z faktury", "data": min((data_faktury.get(x, "") for x in fk), default=""), "kto": "",
                  "wazne_do": "", "magazyn": "", "odbiorca": "", "dostawa": {}, "komentarz": "", "pozycje": poz,
                  "netto": round(sum(p["ilosc"] * p["cena"] for p in poz), 2), "szt": sum(p["ilosc"] for p in poz),
                  "do_wydania": 0, "z_faktury": True, "powod": "xPartner: " + powod,
                  "poz_z_faktury": "wspolna" if any(ile_zam.get(x, 0) > 1 for x in fk) else "tak"}
    out, byly = [], set()
    for n, z in wyn.items():
        klucz = z["nr"] or z.get("nr_erp") or n
        if klucz in byly:
            continue
        byly.add(klucz)
        fk = z.get("faktury") if z.get("bez_zamowienia") else sorted({x for m in (z["nr"], z["nr_erp"], n) for x in faktury_zam.get(m, [])})
        z = dict(z, faktury=fk)
        if not z["pozycje"] and not z.get("z_faktury"):   # xPartner nie podaje pozycji zamówień zamkniętych – bierzemy je z faktury
            z["pozycje"] = [p for x in fk for p in poz_faktur.get(x, [])]
            z["szt"] = sum(p["ilosc"] for p in z["pozycje"])
            z["poz_z_faktury"] = "wspolna" if any(ile_zam.get(x, 0) > 1 for x in fk) else "tak"
        out.append(z)
    out.sort(key=lambda z: z["data"], reverse=True)
    _pamiec_zapisz()
    return {"zamowienia": out, "faktur": len(fak), "bledy": bledy, "blad_opis": opis[0][:200] if opis else "",
            "bez_szczegolow": len(bez_szczegolow), "bez_zamowienia": len(bez_zam)}


def okres(od, do, dzis=None):
    """Zakres dat faktur: domyślnie ostatnie 30 dni, nie wcześniej niż FAKTURY_OD, maks. 1 rok."""
    dzis = dzis or datetime.date.today()
    try:
        d2 = datetime.date.fromisoformat(do) if do else dzis
    except ValueError:
        raise Blad("Zła data „do” (RRRR-MM-DD).")
    try:
        d1 = datetime.date.fromisoformat(od) if od else d2 - datetime.timedelta(days=30)
    except ValueError:
        raise Blad("Zła data „od” (RRRR-MM-DD).")
    d1 = max(d1, datetime.date.fromisoformat(FAKTURY_OD), d2 - datetime.timedelta(days=366))
    if d1 > d2:
        raise Blad("Data „od” jest późniejsza niż „do”.")
    return d1.isoformat(), d2.isoformat()


def _norm(s):
    s = (s or "").lower()
    for a, b in zip("ąćęłńóśźż", "acelnoszz"):
        s = s.replace(a, b)
    return " ".join(s.split())


def tylko_oddzialy(lista, oddzialy):
    """Pracownik widzi tylko zamówienia swoich oddziałów: „Detal Wrocław” (xPartner) = oddział „Wrocław”."""
    nazwy = set()
    for o in oddzialy or []:
        n = _norm(o)
        if n.startswith("latex "):      # oddział „Latex Wrocław” = „Detal Wrocław” w xPartner
            nazwy.add("detal " + n[6:])
        elif n:
            nazwy.add(n)
    # zamówienie znane tylko z faktury nie ma subkonta – to faktura z konta xPartner tego pracownika, więc jest widoczne
    return [z for z in lista if _norm(z.get("kto")) in nazwy or z.get("z_faktury")]


# Kto zamówił (2026-11-17): numer zamówienia -> osoba z Panelu, z Dziennika zmian (funkcja w bazie zamowienia_kto,
# tylko osoby z oddziału pytającego). Ustawia okno: KTO(nry) -> [{nr, email, kto}], JA() -> e-mail zalogowanego.
KTO = None
JA = None


def dopisz_kto(zam):
    """Każdemu zamówieniu: zamowil (imię i nazwisko) i zamowil_email – puste = złożone poza Panelem (strona xPartner)."""
    for z in zam:
        z.setdefault("zamowil", ""), z.setdefault("zamowil_email", "")
    nry = sorted({n for z in zam for n in (z.get("nr"), z.get("nr_zew")) if n})
    if not KTO:
        return False
    if not nry:
        return True
    try:
        mapa = {r["nr"]: r for r in (KTO(nry[:2000]) or []) if r.get("nr")}
    except Exception:
        return False   # bez informacji „kto” (np. funkcji jeszcze nie ma w bazie) lista działa jak dotąd
    for z in zam:
        r = mapa.get(z.get("nr")) or mapa.get(z.get("nr_zew"))
        if r:
            z["zamowil"], z["zamowil_email"] = r.get("kto") or r.get("email") or "", (r.get("email") or "").lower()
    return True


def handle(route, q, cfg, admin=False, oddzialy=None):
    """Administrator widzi wszystko; pracownik – zamówienia swoich oddziałów (oddzialy z konta)."""
    k, w = _handle(route, q, cfg, admin)
    if k == 200 and not admin and isinstance(w, dict) and "zamowienia" in w:
        widoczne = tylko_oddzialy(w["zamowienia"], oddzialy)
        w = dict(w, zamowienia=widoczne, ukryte=len(w["zamowienia"]) - len(widoczne), oddzialy=list(oddzialy or []))
    if k == 200 and isinstance(w, dict) and "zamowienia" in w:
        w["kto_ok"] = dopisz_kto(w["zamowienia"])
        try:
            w["ja"] = (JA() if JA else "") or ""
        except Exception:
            w["ja"] = ""
    return k, w


def _handle(route, q, cfg, admin=False):
    """/api/zamowienia, /api/faktury?od=&do=, /api/faktura?nr= -> (kod, odpowiedź)."""
    try:
        if route == "/api/zamowienia":
            z = czytaj_zamowienia(api_xml(cfg, "getOpenOrders"))
            return 200, {"zamowienia": z, "czas": datetime.datetime.now().strftime("%H:%M")}
        if route in ("/api/faktury", "/api/faktura") and not admin:
            return 403, {"error": "Faktury widzi administrator."}
        if route == "/api/faktury":
            od, do = okres(q.get("od", ""), q.get("do", ""))
            return 200, {"faktury": faktury_okresu(cfg, od, do), "od": od, "do": do}
        if route == "/api/zamkniete":
            od, do = okres(q.get("od", ""), q.get("do", ""))
            w = zamkniete(cfg, od, do)
            w.update(od=od, do=do, czas=datetime.datetime.now().strftime("%H:%M"))
            return 200, w
        if route == "/api/faktura":
            nr = (q.get("nr") or "").strip().upper()
            if not FAKTURA_NR.match(nr):
                return 400, {"error": "Zły numer faktury."}
            return 200, czytaj_fakture(api_xml(cfg, "getInvoice", invoiceNumber=nr))
    except Blad as e:
        return 502, {"error": str(e)}
    return 404, {"error": "Nie znaleziono"}
