"""OFERTY OPON – silnik: wyszukiwanie opon w xPartner (XML API, productsList), oferta (PDF + historia w bazie).

Bez okna i bez bazy: dane konta (login API, ustawienia) i historię dostarcza okno.py przez KONTO i HIST.
Tylko biblioteka standardowa + openpyxl (dołączone do IntegraCRM.exe).
"""
import datetime
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

from oferty import xp

VERSION = "panel"
OUT_DIR = os.path.join(os.path.expanduser("~"), "Documents", "Oferty opon")
API_URL = "https://xpartner.net.pl/index.php"

# uzupełnia okno.py po zalogowaniu: {"login": ..., "password": ..., "ustawienia": {...}, "zapisz": funkcja(dict)}
KONTO = {"login": "", "password": "", "ustawienia": {}, "zapisz": None, "oddzialy": [], "oddzialy_dane": {}, "kto": ""}
# historia ofert (baza): obiekt z metodami get(oid) -> dict|None, save(oid, klient, dane, szukaj), list(q) -> [dict]
HIST = None

DEFAULT_CFG = {
    "marza_proc": 5.0, "vat_proc": 23.0,
    # sposób liczenia ceny: "procent" (marża % od zakupu netto) albo "kwota" (dopłata zł brutto wg progów ceny zakupu brutto)
    "narzut_tryb": "procent",
    "progi": [{"do": 400, "kwota": 50}, {"do": 899, "kwota": 70}, {"do": None, "kwota": 90}],
    "min_stan": 50, "propozycji_na_sezon": 1,
    "tylko_standard": True,
    # cena wymiany brutto za 1 koło wg średnicy
    "wymiana_kolo": {"13": 40, "14": 40, "15": 42, "16": 44, "17": 50, "18": 55, "19": 60, "20": 65, "21": 70, "22": 75},
    "wymiana_suv": {"15": 55, "16": 55, "17": 60, "18": 65, "19": 70, "20": 80, "21": 90, "22": 100},
    "wymiana_dost": {"14": 55, "15": 60, "16": 65, "17": 70},
    "tpms_cena": 150,
    "marza_felgi": 13,   # felgi i czujniki do kompletu: zakup netto + marża + VAT (decyzja właściciela 2026-11-26)
    "bydgoszcz_dostawa": "ok. 48 h",   # czas dostawy z dalekiego magazynu (koszyk, zamówienia)
    "przech_opony_do19": 120, "przech_opony_pow19": 160,
    "przech_kola_do19": 150, "przech_kola_pow19": 200,
    "kola_na_auto": 4,
    "klasy_ver": 2,
    "premium": ["BRIDGESTONE", "CONTINENTAL", "DUNLOP", "GOODYEAR", "METZELER", "MICHELIN", "NOKIAN", "PIRELLI", "PROMETEON", "TRELLEBORG", "VREDESTEIN", "YOKOHAMA"],
    "srednie": ["BFGOODRICH", "TOYO", "ALLIANCE", "SOLIDEAL", "NEXEN", "MITAS", "MAXAM", "KUMHO", "HANKOOK", "GENERAL", "FULDA", "FIRESTONE", "FALKEN", "COOPER", "CAMSO", "UNIROYAL", "KLEBER"],
    "budzet": ["SAILUN", "ROADX", "OPTIMO", "TRACMAX", "TRIANGLE", "FORTUNE", "WINDFORCE", "POWERTRAC", "DĘBICA", "BARUM", "GLOBGUM2", "KABAT", "KENDA", "LANVIGATOR", "MAXXIS", "PETLAS", "ROADHIKER", "STARMAXX", "TBBTIRES", "TRAXMAX", "TRAYAL", "TRAZANO", "VK TYRE", "APLUS"],
    "podpis": "Latex Serwis",
    "waznosc_dni": 7,
    # --- ustawienia w zakładkach (decyzje właściciela 2026-11-26): dawne stałe z kodu, zmieniane w programie
    "zaokr_opony": 1,            # cena opony w górę do pełnych 1 / 5 / 10 zł
    "rabat_max_opony": 90, "rabat_max_wym": 100,
    "wynikow_na_strone": 20,
    "ponizej_zakupu": True,      # ostrzeżenie „poniżej ceny zakupu” przy cenie wpisanej ręcznie
    "koszyk_max_szt": 200,       # bezpiecznik: najwięcej sztuk jednej pozycji w koszyku
    "felgi_tryb": "procent", "felgi_progi": [{"do": 500, "kwota": 60}, {"do": 1000, "kwota": 90}, {"do": None, "kwota": 120}],
    "marza_czujniki": 13,        # czujniki TPMS (część) do kompletu z felgami – osobno od felg
    "rabat_max_felgi": 90, "zaokr_felgi": 1,
    "felgi_max": 3, "felgi_srednica": "blokuj",   # opony o innej średnicy niż felga: „blokuj” PDF albo „ostrzez”
    "felgi_montaz_dom": False, "felgi_typ_dom": "osobowy",
    "felgi_demo": "pokaz", "felgi_na_stronie": 20, "felgi_min_stan": 0,
    "auto_et_ok": 5, "auto_et_ostrz": 15,   # dobór po aucie: ET ± mm od fabrycznego = pasuje / ostrzeżenie (2026-11-27)
}

# zakresy ustawień – pilnowane przy wczytaniu (zły zapis w bazie nie może zepsuć cen)
def _normuj_cfg(c):
    def lic(k, lo, hi, dom):
        try:
            v = float(c.get(k))
        except (TypeError, ValueError):
            v = dom
        c[k] = int(v) if float(v).is_integer() and isinstance(dom, int) else v
        c[k] = max(lo, min(hi, c[k]))
    for k in ("zaokr_opony", "zaokr_felgi"):
        c[k] = c.get(k) if c.get(k) in (1, 5, 10) else 1
    lic("rabat_max_opony", 0, 100, 90); lic("rabat_max_wym", 0, 100, 100); lic("rabat_max_felgi", 0, 100, 90)
    lic("wynikow_na_strone", 5, 200, 20); lic("felgi_na_stronie", 4, 200, 20); lic("felgi_min_stan", 0, 1000, 0)
    lic("koszyk_max_szt", 1, 1000, 200); lic("felgi_max", 1, 3, 3)
    lic("auto_et_ok", 0, 50, 5); lic("auto_et_ostrz", 0, 80, 15)
    c["auto_et_ostrz"] = max(c["auto_et_ostrz"], c["auto_et_ok"])
    lic("marza_felgi", 0, 500, 13); lic("marza_czujniki", 0, 500, 13)
    c["felgi_tryb"] = c.get("felgi_tryb") if c.get("felgi_tryb") in ("procent", "kwota") else "procent"
    c["felgi_srednica"] = c.get("felgi_srednica") if c.get("felgi_srednica") in ("blokuj", "ostrzez") else "blokuj"
    c["felgi_typ_dom"] = c.get("felgi_typ_dom") if c.get("felgi_typ_dom") in ("osobowy", "suv", "dostawczy") else "osobowy"
    c["felgi_demo"] = c.get("felgi_demo") if c.get("felgi_demo") in ("pokaz", "ukryj") else "pokaz"
    c["felgi_montaz_dom"] = bool(c.get("felgi_montaz_dom"))
    c["ponizej_zakupu"] = c.get("ponizej_zakupu") is not False
    pr = []
    for x in c.get("felgi_progi") if isinstance(c.get("felgi_progi"), list) else []:
        try:
            pr.append({"do": None if x.get("do") in (None, "") else float(x["do"]), "kwota": float(x.get("kwota") or 0)})
        except (TypeError, ValueError, AttributeError):
            pass
    c["felgi_progi"] = pr or json.loads(json.dumps(DEFAULT_CFG["felgi_progi"]))
    return c


def zaokr(c, krok=1):
    """W górę do pełnych zł (krok 1) albo do 5 / 10 zł."""
    import math
    krok = krok if krok in (1, 5, 10) else 1
    return float(math.ceil(round(round(c, 2) / krok, 6) - 1e-9) * krok)

def load_cfg():
    cfg = json.loads(json.dumps(DEFAULT_CFG))
    user = dict(KONTO.get("ustawienia") or {})
    if user.get("klasy_ver") != DEFAULT_CFG["klasy_ver"]:
        for k in ("premium", "srednie", "budzet", "klasy_ver"):
            user.pop(k, None)
    o = oddzial_cen()
    cfg.update({k: v for k, v in user.items() if k in DEFAULT_CFG and not (o and k in CENY_WSPOLNE)})   # wspólne – tylko z oddziału
    if o:   # marża wspólna oddziału – nadpisuje ustawienia osobiste
        cfg.update({k: v for k, v in ((KONTO.get("ceny_oddz") or {}).get(o) or {}).items() if k in CENY_WSPOLNE})
    _normuj_cfg(cfg)
    r_os = KONTO.get("rabat_osoby")   # najwyższy rabat tej osoby (UŻYTKOWNICY) – niższy z dwóch wygrywa; administrator bez limitu
    if r_os not in (None, "") and not KONTO.get("admin"):
        try:
            for k in ("rabat_max_opony", "rabat_max_felgi", "rabat_max_wym"):
                cfg[k] = min(cfg[k], max(0.0, float(r_os)))
        except (TypeError, ValueError):
            pass
    cfg["login"], cfg["password"] = KONTO.get("login") or "", KONTO.get("password") or ""
    return cfg


CENY_USLUG = ("wymiana_kolo", "wymiana_suv", "wymiana_dost", "tpms_cena",
              "przech_opony_do19", "przech_opony_pow19", "przech_kola_do19", "przech_kola_pow19")
# marża i ceny usług wspólne dla oddziału – zmienia tylko administrator (usługi: decyzja właściciela 2026-11-24)
CENY_WSPOLNE = ("narzut_tryb", "marza_proc", "progi", "marza_felgi") + CENY_USLUG + (
    "zaokr_opony", "rabat_max_opony", "rabat_max_wym", "koszyk_max_szt", "felgi_tryb", "felgi_progi", "marza_czujniki",
    "rabat_max_felgi", "zaokr_felgi", "felgi_max", "felgi_srednica", "auto_et_ok", "auto_et_ostrz")   # ustawienia w zakładkach – też wspólne (2026-11-26)
ODDZ_CEN = ("Latex Wrocław", "Stangum Opole")   # oddziały ze wspólną marżą i cenami usług ustalaną przez administratora (decyzje właściciela 2026-11-12, Stangum 2026-12-18)
# wygląd PDF oddziału (2026-12-18): logo i kolory; brak wpisu = Latex (czerwony). --k tło/linie, --kt tekst akcentu, --kn tekst na tle akcentu
MOTYWY = {"Stangum Opole": {"logo": "logo_stangum.png", "k": "#F6A810", "kt": "#B87A00", "kn": "#111"}}


ODD_WYM = ("/api/quick", "/api/search", "/api/offer", "/api/pdf", "/api/felgi", "/api/felgi_oferta", "/api/felgi_pdf", "/api/tpms")


def motyw_pdf(html, oddzial):
    """Kolory oddziału we wzorze PDF (wzory używają zmiennych CSS --k/--kt/--kn z domyślnymi kolorami Latex)."""
    m = MOTYWY.get(oddzial)
    if not m or not isinstance(html, str):
        return html
    return html.replace("</style>", ":root{--k:%s;--kt:%s;--kn:%s}</style>" % (m["k"], m["kt"], m["kn"]))   # po domyślnych – wygrywa


_AKT = threading.local()   # oddział tego zapytania – dwa zapytania naraz nie pomylą cen oddziałów (2026-12-22)


def oddzial_cen():
    """Oddział, dla którego obowiązuje wspólna marża: wybrany w ofercie (KONTO['oddzial_akt'], gdy konto go ma),
    inaczej pierwszy pasujący z oddziałów konta; albo None."""
    akt, konta = getattr(_AKT, "oddzial", None) or KONTO.get("oddzial_akt"), KONTO.get("oddzialy_konta") or []
    if akt in ODDZ_CEN and (akt in konta or KONTO.get("admin")):   # administrator ustawia ceny każdego oddziału
        return akt
    if akt and akt in konta:   # oddział konta bez cen wspólnych (np. Latex Opole) – ceny własne, nie innego oddziału
        return None
    for o in KONTO.get("oddzialy_konta") or []:
        if o in ODDZ_CEN:
            return o
    return None

def bkey(x):
    return re.sub(r"[^A-ZĄĆĘŁŃÓŚŹŻ0-9]", "", (x or "").upper())

def save_cfg(cfg):
    dane = {k: cfg[k] for k in DEFAULT_CFG if k in cfg}
    if oddzial_cen():   # marża wspólna oddziału nie trafia do ustawień osobistych
        stare = KONTO.get("ustawienia") or {}
        for k in CENY_WSPOLNE:
            dane.pop(k, None)
            if k in stare:
                dane[k] = stare[k]
    if KONTO.get("zapisz"):
        KONTO["zapisz"](dane)
    KONTO["ustawienia"] = dane

# ---------------------------------------------------------------- API
class ApiError(Exception):
    pass

def _txt(el, tag):
    x = el.find(tag)
    return (x.text or "").strip() if x is not None and x.text else ""

FOTO_TAG = re.compile(r"image|photo|picture|img|zdj|foto", re.I)
FOTO_URL = re.compile(r"^https://[^\s\"'<>]+$", re.I)

def _foto(p, attrs):
    """Adres zdjęcia opony, jeśli xPartner go podaje (pole o nazwie typu image/photo albo cecha z adresem obrazka).
    Tylko https – PDF nie pobiera niczego z adresów http ani lokalnych."""
    for c in p.iter():
        if c is not p and FOTO_TAG.search(c.tag or ""):
            for v in [c.text or ""] + list(c.attrib.values()):
                v = v.strip()
                if FOTO_URL.match(v):
                    return v
    for k, v in attrs.items():
        v = (v or "").strip()
        if FOTO_URL.match(v) and (FOTO_TAG.search(k) or re.search(r"\.(jpe?g|png|webp)(\?|$)", v, re.I)):
            return v
    return ""

def parse_products(xml_bytes):
    root = ET.fromstring(xml_bytes)
    ok = _txt(root, "success") or _txt(root, "productsResult")
    errs = [e.text for e in root.iter("error") if e.text]
    if ok.lower() != "true":
        raise ApiError("; ".join(errs) or "API zwróciło success=false (sprawdź login/hasło i uprawnienia subkonta)")
    count = int(_txt(root, "productsCount") or 0)
    out = []
    for p in root.iter("product"):
        attrs = {}
        for a in p.iter("attribute"):
            attrs[_txt(a, "name")] = _txt(a, "value")
        stock = {_txt(i, "warehouseName"): int(_txt(i, "quantity") or 0) for i in p.iter("item")}
        def num(t):
            try: return float(_txt(p, t).replace(",", "."))
            except ValueError: return 0.0
        out.append({
            "id": int(_txt(p, "productId") or 0),
            "kod": _txt(p, "manufacturerCode"), "ean": _txt(p, "ean"), "foto": _foto(p, attrs),
            "pola": sorted({c.tag for c in p}),
            "nazwa": _txt(p, "name"),
            # xPartner obcina stany do 50 (łącznie i w każdym magazynie) – 50 + 50 w dwóch magazynach to co najmniej 100
            "ilosc": max(int(_txt(p, "quantity") or 0), sum(stock.values())),
            "netto": num("netDiscountPrice"), "brutto_zak": num("grossDiscountPrice"),
            "netto_kat": num("netListPrice"),
            "attrs": attrs, "magazyny": stock,
        })
    return count, out

def api_call(cfg, **params):
    q = {k: ("true" if v is True else "false" if v is False else v) for k, v in params.items()}
    try:
        data = xp.zapytanie(cfg, "productsList", q, timeout=30)   # przez pośrednika na serwerze (hasło tam)
    except xp.Blad as e:
        raise ApiError(str(e))
    try:
        return parse_products(data)
    except ET.ParseError:
        raise ApiError("Nieprawidłowa odpowiedź API (nie XML) – sprawdź login/hasło.")

CECHY = {}   # indeks -> cechy tylko z pliku ofertowego (EPREL, śnieg, lód) – API ich nie podaje, a oferta odświeża produkt z API
CECHY_PLIKU = ("Kod EPREL", "Przyczepność na śniegu", "Przyczepność na lodzie", "Hałas")

def zapamietaj_cechy(it):
    a = it.get("attrs") or {}
    c = {k: a[k] for k in CECHY_PLIKU if a.get(k)}
    if c:
        CECHY[it["id"]] = c

def search_size(cfg, size_txt):
    """Wszystkie produkty o danym rozmiarze: z kopii pliku ofertowego xPartner (zalecane przez xPartner),
    a gdy kopii brak / jest nieaktualna – z API (wszystkie strony)."""
    kat = KONTO.get("katalog")
    if kat:
        try:
            items = kat(size_txt)
            if items is not None:
                for it in items:
                    zapamietaj_cechy(it)
                return items
        except Exception:
            pass
    allp, page = [], 0
    while page < 30:
        count, items = api_call(cfg, productName=size_txt, resultsPerPage=100, page=page)
        allp += items
        page += 1
        if not items or len(allp) >= count:
            break
    return allp

def get_product(cfg, pid):
    _, items = api_call(cfg, productId=pid, showNotAvailable=True)
    return items[0] if items else None

# ---------------------------------------------------------------- logika
# Średnica z połówką (17.5, 19.5, 22.5 – ciężarowe) i „C” (opony dostawcze, inna nośność) są częścią rozmiaru:
# „265/70 R17.5” ≠ „265/70 R17”, „205/65 R16C” ≠ „205/65 R16”.
SIZE_RE = re.compile(r"(\d{3})\s*/\s*(\d{2})\s*Z?R\s*(\d{2})([.,]5(?![0-9A-Za-z]))?(C(?![A-Za-z]))?", re.I)

SIZE_LOOSE = re.compile(r"(?<!\d)(\d{3})\s*[/\\\-.x×, ]?\s*(\d{2})\s*(?:[/\\\-., ]|\s*Z?R\s*F?)?\s*(\d{2})([.,]5(?![0-9A-Za-z]))?(C(?![A-Za-z]))?(?!\d)", re.I)

def _rozmiar(w, p, r, pol, c):
    return "%s/%s R%s%s%s" % (w, p, r, ".5" if pol else "", "C" if c else "")

def find_sizes(txt):
    """Rozpoznaje rozmiar w dowolnym zapisie: 205/55 R16, 205/55 16, 205 55 16, 2055516, 205-55-16, 205/55/16, 205/55ZR16,
    także 265/70 R17.5 i 205/65 R16C (połówka i „C” zostają w rozmiarze)."""
    out = []
    for m in SIZE_LOOSE.finditer(txt or ""):
        w, p, r = (int(x) for x in m.groups()[:3])
        if 125 <= w <= 355 and w % 5 == 0 and 25 <= p <= 85 and p % 5 == 0 and 12 <= r <= 24:
            sz = _rozmiar(w, p, r, m.group(4), m.group(5))
            if sz not in out: out.append(sz)
    return out

def norm_size(s):
    m = SIZE_RE.search(s or "")
    if m: return _rozmiar(*m.groups())
    f = find_sizes(s)
    return f[0] if f else None

# ---- niepełny rozmiar (decyzja właściciela 2026-11-17): „20555”, „205/55”, „R20”, „205 R16”, sama marka / sezon
# Klucz wzorca: „205/55 R*”, „*/* R20”, „205/* R16”, „*/* R17C”, „*/* R*” (* = dowolne). Szukany tylko w kopii pliku ofertowego.
WZOR_RE = re.compile(r"^(\d{3}|\*)/(\d{2}|\*) R(\d{2}(?:\.5)?|\*)(C?)$")
WZOR_LIMIT = 1000      # tyle opon pokazujemy (więcej spowalnia okno)
WZOR_POBIERZ = 5000    # tyle najwyżej pobieramy z kopii (od największego stanu)
_R_RE = re.compile(r"(?<![\d/])z?r\s?(\d{2})([.,]5)?(c)?(?![0-9a-ząćęłńóśźż])|(?<![\d/.,])(\d{2})\s?(?:cal[ie]?|\")", re.I)
_WP_RE = re.compile(r"(?<![\d/.,])(\d{3})\s?[/\\\- ]?\s?(\d{2})(?![\d.,a-z])", re.I)
_W_RE = re.compile(r"(?<![\d/.,])(\d{3})(?![\d/.,a-z])", re.I)


def czy_wzorzec(s):
    return bool(WZOR_RE.match(s or "")) and "*" in (s or "")


def wzorzec_z_tekstu(txt):
    """Niepełny rozmiar z tekstu (gdy pełnego brak) – klucz wzorca albo None."""
    t = txt or ""
    w = p = r = None
    c = ""
    m = _R_RE.search(t)
    if m:
        rr = int(m.group(1) or m.group(4))
        if 12 <= rr <= 24:
            r = "%d%s" % (rr, ".5" if m.group(2) else "")
            c = "C" if m.group(3) else ""
            t = t[:m.start()] + " " + t[m.end():]
    m = _WP_RE.search(t)
    if m and 125 <= int(m.group(1)) <= 355 and int(m.group(1)) % 10 == 5 and 25 <= int(m.group(2)) <= 85 and int(m.group(2)) % 5 == 0:
        w, p = m.group(1), m.group(2)
    else:
        m = _W_RE.search(t)
        if m and 125 <= int(m.group(1)) <= 355 and int(m.group(1)) % 10 == 5:   # szerokości osobowych kończą się na 5 („BMW 320” to nie rozmiar)
            w = m.group(1)
    if not (w or r):
        return None
    return "%s/%s R%s%s" % (w or "*", p or "*", r or "*", c)


def pasuje_wzorzec(wz, size):
    """Czy pełny rozmiar (np. „205/55 R16”) pasuje do wzorca. Dostawcze (C) i połówki (17.5) tylko, gdy wpisane."""
    m, n = WZOR_RE.match(wz or ""), re.match(r"^(\d{3})/(\d{2}) R(\d{2}(?:\.5)?)(C?)$", size or "")
    if not m or not n:
        return False
    for a, b in zip(m.groups()[:3], n.groups()[:3]):
        if a != "*" and a != b:
            return False
    if m.group(4) != n.group(4):
        return False
    return not (m.group(3) == "*" and ".5" in n.group(3))


def opis_wzorca(wz):
    """„*/* R20” -> „R20 – wszystkie rozmiary”, „205/55 R*” -> „205/55 – każda średnica”."""
    m = WZOR_RE.match(wz or "")
    if not m:
        return wz
    w, p, r, c = m.groups()
    if w == "*" and r == "*":
        return "wszystkie rozmiary"
    a = (w if w != "*" else "") + ("/" + p if p != "*" else "")
    b = ("R" + r + c) if r != "*" else ""
    if a and b:
        return "%s %s – wszystkie profile" % (a, b)
    if a:
        return "%s – każda średnica" % a
    return "%s – wszystkie rozmiary" % b


def klucz_rozmiaru(s):
    return norm_size(s) or (s.strip() if czy_wzorzec((s or "").strip()) else None)

def season_of(p):
    s = (p["attrs"].get("Sezon", "") or "").upper()
    if "ZIM" in s: return "Zimowa"
    if "CAŁ" in s or "CAL" in s or "WIELO" in s or "ALL" in s: return "Całoroczna"
    if "LET" in s: return "Letnia"
    n = p["nazwa"]
    m = re.match(r"^\S+\s+([ZWL])\d{3}/", n)
    return {"Z": "Zimowa", "W": "Całoroczna", "L": "Letnia"}.get(m.group(1) if m else "", "?")

def producer_of(p):
    return (p["attrs"].get("Producent") or p["nazwa"].split(" ")[0]).upper()

KLASY = {"PREMIUM": "premium", "MIDDLE": "średnia", "BUDGET": "budżetowa"}

def klasa_of(p, cfg):
    k = (p["attrs"].get("Klasa") or "").upper()
    if k.startswith("PREM"): return "PREMIUM"
    if k in ("MIDDLE", "MEDIUM", "ŚREDNIA", "SREDNIA", "STANDARD", "QUALITY"): return "MIDDLE"
    if k in ("BUDGET", "ECONOMY", "EKONOMICZNA", "BUDŻETOWA", "BUDZETOWA", "ECO"): return "BUDGET"
    prod = bkey(producer_of(p))
    if prod in [bkey(x) for x in cfg["premium"]]: return "PREMIUM"
    if prod in [bkey(x) for x in cfg.get("srednie", [])]: return "MIDDLE"
    return "BUDGET"

def model_of(p):
    m = p["attrs"].get("Nazwa bieżnika")
    if m: return m.title()
    n = re.sub(r"\s+(DEMO|DOT\s?\d{4})\b", "", re.sub(r"^\S+\s+[ZWL]?\d{3}/\d{2}\s*Z?R\d{2}\s*", "", p["nazwa"]))
    return re.sub(r"\s+\d{2,3}[A-Z].*$", "", n).title()

def index_of(p):
    li = p["attrs"].get("Indeks nośności", ""); si = (p["attrs"].get("Indeks prędkości", "") or "").split("-")[0]
    xl = " XL" if re.search(r"\bXL\b", p["nazwa"]) else ""
    if li and si: return li + si + xl
    m = re.search(r"\b(\d{2,3}[A-Z])\b(\s+XL)?", p["nazwa"])
    return (m.group(1) + (" XL" if m.group(2) else "")) if m else ""

def dot_of(p):
    d = p["attrs"].get("Rok produkcji") or ""
    m = re.search(r"DOT\s?(\d{4})", d or p["nazwa"])
    return m.group(1) if m else ""

def is_standard(p):
    s = (p["attrs"].get("Struktura") or "STANDARD").upper()
    n = p["nazwa"].upper()
    return s == "STANDARD" and not re.search(r"\b(RFT|SSR|R/F|ROF|ZP|RUN ?FLAT|DSST|EMT)\b", n)

SEZ_ORDER = {"Zimowa": 0, "Całoroczna": 1, "Letnia": 2}
KL_ORDER = {"premium": 0, "średnia": 1, "budżetowa": 2}
def vkey(k):
    parts = k[0].split(" · ")
    return (SEZ_ORDER.get(parts[0], 9), KL_ORDER.get(parts[1] if len(parts) > 1 else "", 9), k[1])

def vlabel(variants, key):
    if key[0] == "wszystkie": return "Propozycja %d" % (key[1] + 1)
    multi = sum(1 for k in variants if k[0] == key[0]) > 1
    return key[0] + (" – propozycja %d" % (key[1] + 1) if multi else "")

def rabat_wymiany(req, mx=100.0):
    """Rabat % na wymianę (0–100) i ręczne ceny wymiany za 1 koło {"R16|osobowy": 40}."""
    try: rw = max(0.0, min(float(mx), float(str(req.get("rabat_wym") or 0).replace(",", "."))))
    except ValueError: rw = 0.0
    over = {}
    for k, v in (req.get("ceny_wym") or {}).items():
        try:
            if str(v).strip() not in ("",):
                over[str(k)] = max(0.0, float(str(v).replace(",", ".")))
        except ValueError:
            pass
    return rw, over


def cena_po_rabacie(c, rab):
    """Jak dla opon: po rabacie w górę do pełnych zł."""
    import math
    return float(math.ceil(round(c * (1 - rab / 100), 2) - 1e-9)) if rab else c


def doplata_progowa(cfg, zakup_brutto):
    """Kwota doliczana do ceny zakupu brutto wg progów (pierwszy próg, którego „do” obejmuje cenę; puste „do” = powyżej)."""
    progi = sorted((p for p in cfg.get("progi") or [] if p.get("do") not in (None, "")), key=lambda p: float(p["do"]))
    reszta = [p for p in cfg.get("progi") or [] if p.get("do") in (None, "")]
    for p in progi:
        if zakup_brutto <= float(p["do"]) + 0.004:
            return float(p.get("kwota") or 0)
    return float(reszta[0].get("kwota") or 0) if reszta else (float(progi[-1].get("kwota") or 0) if progi else 0.0)


def sell_price(cfg, netto):
    import math
    vat = 1 + cfg["vat_proc"] / 100
    if cfg.get("narzut_tryb") == "kwota":
        brutto = round(netto * vat, 2)
        cena = brutto + doplata_progowa(cfg, brutto)
    else:
        cena = netto * (1 + cfg["marza_proc"] / 100) * vat
    if cfg.get("zaokr_opony", 1) in (5, 10):
        return zaokr(cena, cfg["zaokr_opony"])
    return float(math.ceil(round(cena, 2) - 1e-9))  # w górę do pełnych zł

def enrich(cfg, p):
    p = dict(p)
    p.update(sezon=season_of(p), producent=producer_of(p), klasa=klasa_of(p, cfg), model=model_of(p),
             indeks=index_of(p), dot=dot_of(p), standard=is_standard(p),
             cena_brutto=sell_price(cfg, p["netto"]),
             etykieta={k: p["attrs"].get(k, "") for k in ("Opory toczenia", "Przyczepność na mokrej nawierzchni", "Hałas", "Poziom hałasu")})
    nz = re.search(r"(\d{2})", p["attrs"].get("Poziom hałasu", "") or "")
    p.update(mokra=(p["attrs"].get("Przyczepność na mokrej nawierzchni") or "").strip()[:1].upper(),
             opory=(p["attrs"].get("Opory toczenia") or "").strip()[:1].upper(),
             halas=int(nz.group(1)) if nz else 0, homol=homol_of(p), homol_kod=homol_cecha(p)[0], demo=is_demo(p))
    mi = re.match(r"(\d{2,3})(?:/\d{2,3})?([A-Z]{1,2}\d?)", p["indeks"] or "")
    p.update(nosnosc=int(mi.group(1)) if mi else 0, predkosc=mi.group(2) if mi else "",
             rant=bool((p["attrs"].get("Rant ochronny") or "").strip()) or bool(re.search(r"\b(FR|MFS|FSL|RPB|MFS)\b", p["nazwa"].upper())))
    p["model_oferta"] = p["model"] + (" – DEMO (opona z demontażu)" if p["demo"] else "")
    return p

HOMOL = [("MO", r"\bMOE?\b|\bMO1\b|\bMO-S\b", "Mercedes (MO)"), ("AO", r"\bAOE?\b|\bRO[12]\b|\bA8A\b", "Audi (AO/RO)"), ("*", r"(?<![A-Z])\*|\*(?![A-Z])|\bBMW\b", "BMW (*)"),
         ("N", r"\bN[A-G]?[0-9]\b", "Porsche (N0–N9)"), ("VOL", r"\bVOL\b", "Volvo (VOL)"), ("T0", r"\bT[0O][0-9]?\b", "Tesla (T0)"),
         ("J", r"\bJLR\b|\bJ\b", "Jaguar (J)"), ("LR", r"\bLR\b", "Land Rover (LR)"), ("VW", r"\bVW\b", "VW"), ("FR", r"\b(FR|MFS|FP|RG)\b", "rant ochronny felgi")]

def is_demo(p):
    """Opona „DEMO” (z demontażu z nowego auta) – w xPartner oznaczona w nazwie albo w cechach."""
    if re.search(r"\bDEMO\b", p["nazwa"].upper()):
        return True
    return any("demont" in (k + " " + str(v)).lower() and str(v).strip().upper() not in ("", "NIE", "0", "FALSE")
               for k, v in p["attrs"].items())

# cecha „Homologacja” z pliku xPartner: „KOD_MARKA[/MARKA…]”, np. „NC0_PORSCHE”, „MOBMW_MERCEDES/BMW/MINI”
HOMOL_MARKA = {"MERCEDES": "MO", "AUDI": "AO", "BMW": "*", "MINI": "*", "PORSCHE": "N", "VOLVO": "VOL", "TESLA": "T0",
               "JAGUAR": "J", "LAND ROVER": "LR", "VOLKSWAGEN": "VW", "SKODA": "VW", "CUPRA": "VW"}


def homol_cecha(p):
    """(kod, [klucze filtra]) z cechy „Homologacja” – pewniejsza niż nazwa (np. „NC0” Porsche nie ma wzorca N0–N9)."""
    h = (p["attrs"].get("Homologacja") or "").strip().upper()
    if "_" not in h:
        return "", []
    kod, marki = h.split("_", 1)
    klucze = []
    for m in (x.strip() for x in marki.split("/")):
        k = HOMOL_MARKA.get(m) or (m.title() if m else "")
        if k and k not in klucze:
            klucze.append(k)
    return kod.strip(), klucze


# Gwiazdka w nazwie to BMW tylko jako osobny znak („XL *”, „*MO”, „I*”) – nie w nazwie bieżnika („WINTER I*CEPT”, „EURO*FROST”),
# i nie w oponach motocyklowych, przemysłowych, ciężarowych i rolniczych („TL*”, „3*”, „L-3 *” = nośność) – 2026-11-28.
BEZ_GWIAZDKI_BMW = re.compile(r"MOTO|PRZEMYS|CIĘŻAR|CIEZAR|ROLNIC|OTR", re.I)


def homol_of(p):
    src = SIZE_RE.sub(" ", p["nazwa"].upper())
    wynik = [k for k, rx, _ in HOMOL if re.search(rx, src)]
    if "*" in wynik and BEZ_GWIAZDKI_BMW.search(str(p["attrs"].get("Typ") or "")):
        wynik.remove("*")
    for k in homol_cecha(p)[1]:
        if k not in wynik:
            wynik.append(k)
    return wynik

PLATE_RE = re.compile(r"(?<![A-Z0-9])([A-Z]{1,3})[ -]?([0-9][0-9A-Z]{2,5}|[A-Z]{0,2}[0-9][0-9A-Z]{1,4})(?![A-Z0-9])")
STOP = {"marka", "model", "rejestracja", "rozmiar", "wymaga", "nowych", "opon", "opony", "szt", "sztuk", "tak", "nie", "tylko",
        "wymiana", "wymianę", "wymiane", "auto", "samochód", "samochod", "pojazd", "i", "oraz", "x", "r", "zr", "nr", "rej"}

CRIT_RE = re.compile(r"^(demo|bez|suv|4x4|terenow\w*|dostawcz\w*|bus|van|czujnik\w*|tpms|przechow\w*|k[oó]ł|kola|koła|felg\w*|z|ze|wymian\w*|monta[żz]\w*|przek[łl]ad\w*|premium|prem|[śs]redni\w*|middle|medium|bud[żz]et\w*|budget|ekonom\w*|tani\w*|zim\w*|letn\w*|lato|lecie|summer\w*|winter\w*|ca[łl]orok|pory|roku|ca[łl]oroczn\w*|wielosezon\w*|runflat|run-?flat|rft|ssr|klas[aey]?|półk[aią]|polk[aią]|sezon\w*|opony|michelin|continental|goodyear|good-year|bridgestone|pirelli|nokian|dunlop|hankook|vredestein|yokohama|barum|dębica|debica|kleber|fulda|firestone|bfgoodrich|uniroyal|semperit|kumho|falken|toyo|nexen|sava|kormoran|matador)$", re.I)

def extras(t):
    """Typ auta, wymiana, TPMS, przechowalnia z dowolnego tekstu."""
    t = t.lower()
    typ = "suv" if re.search(r"\bsuv\b|4x4|4 ?x ?4|terenow", t) else "dostawczy" if re.search(r"dostawcz|\bbus\b|\bvan\b", t) else "osobowy"
    wym = bool(re.search(r"wymian|monta[żz]|przek[łl]ad", t)) and not re.search(r"bez (wymiany|monta[żz]u)", t)
    m = re.search(r"(\d)\s*(?:szt\.?\s*)?(?:czujnik\w*|tpms)|(?:czujnik\w*|tpms)\s*(?:x\s*)?(\d)\b", t)
    tp = int(m.group(1) or m.group(2)) if m else (4 if re.search(r"czujnik|tpms", t) else 0)
    pr = ""
    if re.search(r"przechow", t):
        pr = "kola" if re.search(r"k[oó][łl]|felg", t) else "opony"
    return {"typ": typ, "wymiana": wym, "tpms": min(tp, 8), "przech": pr}

def _cap(w):
    return w.upper() if (len(w) <= 3 and w.isalpha()) or any(c.isdigit() for c in w) else w.capitalize()

def parse_free_line(line):
    """'skoda octavia 2055516 dw5444lw 4 szt' -> pojazd. Rozmiar wymagany."""
    sizes = find_sizes(line)
    if not sizes: return None
    up = line.upper()
    rest = SIZE_LOOSE.sub(" ", up)
    q = re.search(r"(?<!\d)(\d{1,2})\s*(SZT|OPON|SZTUK)", rest)
    il = int(q.group(1)) if q else 4
    rest = re.sub(r"(?<!\d)\d{1,2}\s*(SZT|OPON|SZTUK)\.?", " ", rest)
    only_swap = bool(re.search(r"TYLKO\s+WYMIAN|\bNIE\b|BEZ OPON", up))
    if only_swap: il = 0
    reg = ""
    for m in PLATE_RE.finditer(rest):
        cand = m.group(1) + m.group(2)
        if any(c.isdigit() for c in cand) and 4 <= len(cand) <= 8 and not re.fullmatch(r"\d+", m.group(2)) or (len(m.group(1)) >= 2 and len(cand) >= 5):
            reg = cand; rest = rest[:m.start()] + " " + rest[m.end():]; break
    words = [w for w in re.split(r"[\s,;/|\t]+", rest) if w and w.lower() not in STOP and not re.fullmatch(r"[\d.,]+", w) and not CRIT_RE.match(w) and not brand_of_word(w)]
    ex = extras(line)
    return {"rej": reg, "pojazd": " ".join(_cap(w.lower()) for w in words), "rozmiar": sizes[0], "nowe": il > 0, "ilosc": il,
            "wymiana": ex["wymiana"] or only_swap, "typ": ex["typ"], "tpms": ex["tpms"], "przech": ex["przech"]}

def parse_request_text(txt):
    if not re.search(r"(^|\s)(TAK|NIE)(\s|$)", txt, re.M) or len([l for l in txt.splitlines() if l.strip()]) <= 1 or any(len(find_sizes(l)) and len(l.split()) >= 3 for l in txt.splitlines()):
        recs = [r for r in (parse_free_line(l) for l in re.split(r"[\n;]+", txt)) if r]
        if recs: return recs
    return parse_request_table(txt)

def parse_request_table(txt):
    """Wyciąga pojazdy z wklejonego zapytania (tabela z maila: Marka Model Rejestracja Rozmiar TAK/NIE)."""
    tokens = re.split(r"[\t\r\n|;]+|\s{2,}", txt)
    tokens = [t.strip() for t in tokens if t.strip()]
    recs, cur = [], []
    reg_re = re.compile(r"^[A-Z]{1,3}[0-9][0-9A-Z]{2,6}$")
    for t in tokens:
        cur.append(t)
        if t.upper() in ("TAK", "NIE"):
            joined = " ".join(cur)
            size = norm_size(joined)
            reg = next((x.replace(" ", "") for x in cur if reg_re.match(x.replace(" ", "").upper()) and not SIZE_RE.search(x)), "")
            if size:
                words = []
                for x in cur:
                    if x.replace(" ", "") == reg or SIZE_RE.search(x) or x.upper() in ("TAK", "NIE"): continue
                    if x.lower() in ("marka", "model", "rejestracja", "rozmiar", "wymaga nowych opon"): continue
                    words.append(x.title())
                recs.append({"rej": reg.upper(), "pojazd": " ".join(words[-2:]), "rozmiar": size, "nowe": t.upper() == "TAK", "ilosc": 4 if t.upper() == "TAK" else 0, "wymiana": True})
            cur = []
    if not recs:  # fallback: wiersz = pojazd
        for line in txt.splitlines():
            size = norm_size(line)
            if size:
                reg = next((x for x in line.split() if reg_re.match(x.upper()) and not SIZE_RE.search(x)), "")
                recs.append({"rej": reg.upper(), "pojazd": "", "rozmiar": size, "nowe": "NIE" not in line.upper(), "ilosc": 0 if "NIE" in line.upper() else 4, "wymiana": True})
    return recs

# marki opon: listy z ustawień (premium / średnie / budżet) + popularne + producenci widziani w wynikach
# marki opon z wyszukiwarki xPartner (listopad 2026) + producenci widziani w wynikach i z list w Ustawieniach
MARKI_STALE = [
    "BRIDGESTONE", "CONTINENTAL", "DUNLOP", "GOODYEAR", "METZELER", "MICHELIN", "NOKIAN", "PIRELLI", "PROMETEON",
    "TRELLEBORG", "VREDESTEIN", "YOKOHAMA", "BFGOODRICH", "TOYO", "ALLIANCE", "SOLIDEAL", "NEXEN", "MITAS", "MAXAM",
    "KUMHO", "HANKOOK", "GENERAL", "FULDA", "FIRESTONE", "FALKEN", "COOPER", "CAMSO", "UNIROYAL", "KLEBER", "SAILUN",
    "ROADX", "OPTIMO", "TRACMAX", "TRIANGLE", "FORTUNE", "WINDFORCE", "POWERTRAC", "DĘBICA", "BARUM", "GLOBGUM2",
    "KABAT", "KENDA", "LANVIGATOR", "MAXXIS", "PETLAS", "ROADHIKER", "STARMAXX", "TBBTIRES", "TRAXMAX", "TRAYAL",
    "TRAZANO", "VK TYRE", "APLUS", "ANTEO", "ATF", "CHIŃSKIE", "COMPASAL", "CST", "CULTOR", "DEESTONE", "DELI",
    "DYNAMAXX", "GISLAVED", "GITI", "GT RADIAL", "KORMORAN", "LEAO", "LING LONG", "MARCHER", "MATADOR", "MONTANA",
    "NANKANG", "NEUMASTER", "PMT", "RIKEN", "ROSAVA", "SAVA", "STARCO", "TAURUS", "TECHSHIELD", "TIGAR", "VEE RUBBER",
    "VIKING", "SEMPERIT", "LASSA", "LAUFENN", "HIFLY", "GRIPMAX", "ZEETEX", "ROTALLA", "IMPERIAL", "MARSHAL",
    "GOODRIDE", "WESTLAKE", "MINERVA", "DAVANTI", "ARIVO", "LINGLONG", "STRIAL", "ORIUM", "NORDEXX"]
MARKI = set()
_ALIAS = {"GOODYEAR": "GOODYEAR", "GOODYER": "GOODYEAR", "GY": "GOODYEAR", "DEBICA": "DĘBICA", "BFG": "BFGOODRICH",
          "CONTI": "CONTINENTAL", "BRIDGE": "BRIDGESTONE", "BS": "BRIDGESTONE", "MICH": "MICHELIN", "PIRA": "PIRELLI",
          "LINGLONG": "LINGLONG", "GTRADIAL": "GTRADIAL", "VK": "VKTYRE", "CHINSKIE": "CHIŃSKIE", "CHINSKA": "CHIŃSKIE"}


def ucz_marki(cfg=None, nazwy=()):
    for m in list(MARKI_STALE) + list((cfg or {}).get("premium", [])) + list((cfg or {}).get("srednie", [])) \
            + list((cfg or {}).get("budzet", [])) + list(nazwy):
        if m and len(bkey(m)) >= 2:
            MARKI.add(bkey(m))


def _odl(a, b, limit=2):
    """Odległość edycyjna (z zamianą sąsiednich liter), przerywana po przekroczeniu limitu."""
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            c = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + c)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[-1][-1]


_NIE_MARKI = {"ZIMA", "ZIMOWE", "LATO", "LETNIE", "OPONY", "OPONA", "PREMIUM", "SREDNIA", "ŚREDNIA", "BUDZET", "BUDŻET",
              "WYMIANA", "DEMO", "RUNFLAT", "TYLKO", "PRZECHOWALNIA", "CZUJNIKI", "SZTUK", "OFERTA", "OFERTY", "TOYOTA",
              "OSOBOWY", "DOSTAWCZY", "KOMPLET", "FELGI", "FELGAMI",
              # marki i modele aut – nie mogą „podobieństwem” wpaść w marki opon
              "SKODA", "OCTAVIA", "SUPERB", "FABIA", "KAMIQ", "KAROQ", "KODIAQ", "SCALA", "RAPID", "ENYAQ", "VOLKSWAGEN",
              "PASSAT", "TIGUAN", "TOURAN", "GOLF", "POLO", "ARTEON", "TRANSPORTER", "CRAFTER", "CADDY", "AMAROK", "TAIGO",
              "TROC", "AUDI", "BMW", "MERCEDES", "SPRINTER", "VITO", "VIANO", "TOYOTA", "YARIS", "COROLLA", "AURIS", "AVENSIS",
              "RAV4", "CHR", "HILUX", "PROACE", "OPEL", "ASTRA", "CORSA", "INSIGNIA", "MOKKA", "VIVARO", "MOVANO", "ZAFIRA",
              "FORD", "FOCUS", "FIESTA", "MONDEO", "KUGA", "TRANSIT", "CUSTOM", "PUMA", "RANGER", "RENAULT", "CLIO", "MEGANE",
              "CAPTUR", "KADJAR", "TRAFIC", "MASTER", "KANGOO", "DACIA", "DUSTER", "SANDERO", "LOGAN", "JOGGER", "PEUGEOT",
              "PARTNER", "EXPERT", "BOXER", "CITROEN", "BERLINGO", "JUMPER", "JUMPY", "FIAT", "DUCATO", "DOBLO", "TIPO",
              "PANDA", "HYUNDAI", "TUCSON", "KONA", "I30", "SANTA", "KIA", "CEED", "SPORTAGE", "NIRO", "SORENTO", "PICANTO",
              "MAZDA", "HONDA", "CIVIC", "NISSAN", "QASHQAI", "JUKE", "XTRAIL", "NAVARA", "VOLVO", "SEAT", "LEON", "IBIZA",
              "ATECA", "ARONA", "CUPRA", "FORMENTOR", "SUZUKI", "VITARA", "SWIFT", "MITSUBISHI", "OUTLANDER", "TESLA",
              "LEXUS", "JEEP", "SUBARU", "PORSCHE", "LAND", "ROVER", "MINI", "IVECO", "DAILY", "MAN", "SCANIA"}


def brand_of_word(w):
    """Marka z wpisanego słowa: dokładnie, skrót (np. „conti”), początek nazwy (≥4 litery) albo literówka
    (1 błąd przy krótkich nazwach, 2 przy dłuższych – np. „silun” → SAILUN, „rodx” → ROADX)."""
    if not MARKI:
        ucz_marki()
    k = bkey(_ALIAS.get(bkey(w), w))
    if len(k) < 3 or k in _NIE_MARKI:
        return ""
    if k in MARKI:
        return k
    if len(k) >= 4:
        hits = sorted(m for m in MARKI if m.startswith(k))
        if len(hits) == 1:
            return hits[0]
        lim = 1 if len(k) <= 5 else 2
        best = sorted((_odl(k, m, lim), m) for m in MARKI if len(m) >= 4)
        best = [b for b in best if b[0] <= lim]
        if best and (len(best) == 1 or best[0][0] < best[1][0]):
            return best[0][1]
    return ""


KOD_RE = re.compile(r"^[0-9A-Za-z][0-9A-Za-z\-./]{2,29}$")


def szukaj_kodu(cfg, txt):
    """Szybkie polecenie z samym indeksem xPartner / kodem producenta / EAN (np. „258797”, „3940900”):
    rozmiar, marka i sezon tej opony – wyszukiwanie pokaże ją wśród ofert, podświetloną."""
    t = (txt or "").strip()
    kat = KONTO.get("katalog")
    if not KOD_RE.match(t) or not re.search(r"\d", t) or not kat or not hasattr(kat, "produkt"):
        return {}
    try:
        lista = kat.produkt(t)
    except Exception:
        return {}
    for d in lista:
        p = enrich(cfg, d)
        roz = norm_size(p["nazwa"])
        if not roz:
            continue
        return {"pojazdy": [{"rej": "", "pojazd": "", "rozmiar": roz, "ilosc": 4, "nowe": True, "wymiana": False,
                             "typ": "osobowy", "tpms": 0, "przech": ""}],
                "sezony": [p["sezon"]] if p["sezon"] else [], "producenci": p["producent"], "klasy": [],
                "szukany": {"id": p["id"], "nazwa": p["nazwa"]}}
    return {}


def parse_quick(txt):
    """Szybkie polecenie, np. '205/55 r16 3 oferty premium średnia budżet zimowe 4 szt'."""
    t = txt.lower()
    sizes = find_sizes(txt)
    q = re.search(r"(?:^|\s)(\d{1,2})\s*(szt|opon|sztuk|x\b)", t) or re.search(r"\bx\s*(\d{1,2})\b", t)
    ilosc = int(q.group(1)) if q else 4
    sezony = []
    if re.search(r"(?<![a-ząćęłńóśźż])(zim|winter)", t): sezony.append("Zimowa")
    if re.search(r"(?<![a-ząćęłńóśźż])(ca[łl]oroczn|ca[łl]orok|wielosezon|all ?-?season|4 ?season|4 ?pory)", t): sezony.append("Całoroczna")
    if re.search(r"(?<![a-ząćęłńóśźż])(letn|lato|lecie|summer)", t): sezony.append("Letnia")
    klasy = []
    if re.search(r"premium|prem\b", t): klasy.append("PREMIUM")
    if re.search(r"[śs]redni|middle|medium", t): klasy.append("MIDDLE")
    if re.search(r"bud[żz]et|budget|ekonom|tani", t): klasy.append("BUDGET")
    marki = []
    slowa = [w for w in re.findall(r"[a-ząćęłńóśźż][a-ząćęłńóśźż0-9\-.]*", t) if not SIZE_LOOSE.search(w) and not re.match(r"^z?r\d{2}", w)]
    i = 0
    while i < len(slowa):   # najpierw dwa słowa razem („ling long”, „gt radial”, „vk tyre”)
        b2 = brand_of_word(slowa[i] + slowa[i + 1]) if i + 1 < len(slowa) else ""
        if b2 and bkey(slowa[i] + slowa[i + 1]) in MARKI:
            b, i = b2, i + 2
        else:
            b, i = brand_of_word(slowa[i]), i + 1
        if b and b not in marki:
            marki.append(b)
    ex = extras(t)
    wymiana = ex["wymiana"]
    runflat = bool(re.search(r"run ?-?flat|\brft\b|\bssr\b|\bzp\b|\brof\b", t))
    if not sizes:   # niepełny rozmiar albo sama marka / sezon / klasa – szukanie w kopii pliku ofertowego
        wz = wzorzec_z_tekstu(t) or ("*/* R*" if (marki or sezony or klasy) else None)
        if wz:
            sizes = [wz]
    pojazdy = [{"rej": "", "pojazd": "", "rozmiar": s, "ilosc": ilosc, "nowe": True, "wymiana": wymiana, "typ": ex["typ"], "tpms": ex["tpms"], "przech": ex["przech"]} for s in sizes]
    if len(pojazdy) == 1 and not czy_wzorzec(pojazdy[0]["rozmiar"]):   # jedno auto: rejestracja i model jak w polu „Zapytanie klienta”
        try:
            fl = parse_free_line(txt) or {}
        except Exception:
            fl = {}
        if fl.get("rej"):
            pojazdy[0]["rej"] = fl["rej"]
        auto = [w for w in (fl.get("pojazd") or "").split()   # bez indeksów (91V), XL i „run flat”
                if not re.match(r"^(\d{2,3}[a-z]|xl|run|flat|runflat|rft)$", w, re.I)]
        if auto and any(re.match(r"^[a-ząćęłńóśźż-]{3,}$", w, re.I) for w in auto) and (fl.get("rej") or len(auto) >= 2):
            pojazdy[0]["pojazd"] = " ".join(auto)
    demo = "bez" if re.search(r"bez\s+demo", t) else "tylko" if re.search(r"\bdemo\b", t) else ""
    nosnosc, predkosc = indeks_z_tekstu(t)
    return {"demo": demo, "pojazdy": pojazdy, "sezony": sezony, "klasy": klasy, "runflat": runflat, "producenci": ", ".join(dict.fromkeys(marki)),
            "nosnosc": nosnosc, "predkosc": predkosc,
            "ten_sam": bool(re.search(r"\bt(en|e)\s+sam[ea]?\s+model", t))}   # „ten sam model” – ten sam model na wszystkich rozmiarach


INDEKS_Q = re.compile(r"(?<![\d/.,])(\d{2,3})(?:/\d{2,3})?\s?([lmnpqrstuhvwyz])(?![a-ząćęłńóśźż0-9])")


def indeks_z_tekstu(t):
    """'91w' / '94 v' -> (91, 'W') – nośność i prędkość z szybkiego polecenia (rozmiar wcześniej wycięty)."""
    m = INDEKS_Q.search(SIZE_LOOSE.sub(" ", t.lower()))
    if not m or not 50 <= int(m.group(1)) <= 130:
        return 0, ""
    return int(m.group(1)), m.group(2).upper()

def do_search(cfg, req):
    sizes = sorted({klucz_rozmiaru(v["rozmiar"]) for v in req["pojazdy"] if v.get("nowe") and klucz_rozmiaru(v["rozmiar"])})
    sezony = req.get("sezony") or [""]
    prod_f = [bkey(x) for x in (req.get("producenci") or "").split(",") if x.strip()]
    klasy = req.get("klasy") or [req.get("klasa", "")]
    min_stan = int(req.get("min_stan", cfg["min_stan"]))
    need = {}
    for v in req["pojazdy"]:
        if v.get("nowe"):
            s = klucz_rozmiaru(v["rozmiar"])
            if s: need[s] = need.get(s, 0) + int(v.get("ilosc") or 4)
    sezony_f = [x for x in sezony if x]

    def szukaj(s):
        if not czy_wzorzec(s):
            return search_size(cfg, s)
        kat = KONTO.get("katalog")
        items = kat.wzorzec(s, prod_f, sezony_f) if kat and hasattr(kat, "wzorzec") else None
        if items is None:
            raise ApiError("Niepełny rozmiar (%s) szukam tylko w kopii oferty xPartner, a ta jest teraz niedostępna – wpisz pełny rozmiar, np. 205/55 R16." % opis_wzorca(s))
        for it in items:
            zapamietaj_cechy(it)
        return items
    with ThreadPoolExecutor(4) as ex:
        found = dict(zip(sizes, ex.map(szukaj, sizes)))
    res, czesc = {}, {}
    for s in sizes:
        if czy_wzorzec(s):
            items = [enrich(cfg, p) for p in found[s] if pasuje_wzorzec(s, norm_size(p["nazwa"])) and p["netto"] > 0]
            if prod_f: items = [p for p in items if any(bkey(p["producent"]).startswith(x) for x in prod_f)]
            if sezony_f: items = [p for p in items if p["sezon"] in sezony_f]
            items.sort(key=lambda p: -p["ilosc"])
            czesc[s] = {"opis": opis_wzorca(s), "wszystkie": len(items), "pokazano": min(len(items), WZOR_LIMIT),
                        "wiecej": len(found[s]) >= WZOR_POBIERZ}
            items = items[:WZOR_LIMIT]
        else:
            # rozmiar bez „C” pokazuje też wersję dostawczą (205/75 R16 + R16C) – decyzja właściciela 2026-11-26;
            # opony C oznaczone znaczkiem (inna nośność). Wpisane „C” = tylko dostawcze.
            ok = {s} if s.endswith("C") else {s, s + "C"}
            items = [enrich(cfg, p) for p in found[s] if norm_size(p["nazwa"]) in ok and p["netto"] > 0]
        for p in items:
            p["rozmiar"] = norm_size(p["nazwa"]) or s
        ucz_marki(nazwy=[p["producent"] for p in items])  # cena 0 = niedostępne do zamówienia
        res[s] = {}
        for sez in sezony:
          for klasa in klasy:
            lst = [p for p in items if not sez or p["sezon"] == sez]
            if req.get("tylko_runflat"): lst = [p for p in lst if not p["standard"]]
            if prod_f: lst = [p for p in lst if any(bkey(p["producent"]).startswith(x) for x in prod_f)]
            if klasa:
                lst = [p for p in lst if p["klasa"] == klasa]
            for p in lst:   # wszystkie stany widoczne; za mało na potrzebę = ostrzeżenie „tylko N szt.” (decyzja właściciela 2026-11-12)
                p["ok_stan"] = p["ilosc"] >= max(min_stan, need[s])
                p["za_malo"] = p["ilosc"] < need[s]
            lst.sort(key=lambda p: (p["za_malo"], not p["ok_stan"], p["netto"]))
            grp = " · ".join(x for x in (sez, KLASY.get(klasa, klasa)) if x) or "wszystkie"
            res[s][grp] = lst
    info = KONTO.get("katalog_info")
    return {"wyniki": res, "potrzeba": need, "czesc": czesc, "zrodlo": (info() if info else "") or "xPartner na żywo (API)"}

# ---------------------------------------------------------------- oferta
TYPY = {"osobowy": "osobowy", "suv": "SUV/4x4", "dostawczy": "dostawczy"}

def total(v):
    return v["opony"] + v["wymiana"] + v.get("uslugi", 0)


def marza_wariantu(cfg, rows, key, v):
    """Marża netto wariantu dla handlowca (tylko w programie, nie w PDF – decyzja właściciela 2026-12-02): cała sprzedaż netto
    (opony + wymiana + TPMS + przechowalnia) minus zakup opon netto w xPartner; usługi nie mają ceny zakupu."""
    zakup = sum(float(r["p"]["netto"]) * int(r.get("ilosc") or 0) for r in rows if r["p"] and r["wariant"] == key)
    return round(total(v) / (1 + float(cfg["vat_proc"]) / 100) - zakup, 2)


def marza_pozycji(poz, zakup, vat):
    """Marża netto kompletu felg: sprzedaż netto wszystkich pozycji minus zakup netto (felga / opona / czujnik z xPartner)."""
    return round(sum(float(x["w"]) for x in poz) / (1 + float(vat) / 100) - sum(int(x["q"]) * float(zakup.get(x["k"]) or 0) for x in poz), 2)

def build_offer(cfg, req):
    """req: pojazdy, wybor: {rozmiar: {sezon: [productId,...]}} – odświeża ceny/stany przez API."""
    ids = sorted({pid for s in req["wybor"].values() for l in s.values() for pid in l})
    with ThreadPoolExecutor(4) as ex:
        fresh = {pid: (enrich(cfg, p) if p else None) for pid, p in zip(ids, ex.map(lambda i: get_product(cfg, i), ids))}
    try: m_off = float(req.get("marza")) if req.get("marza") not in (None, "") else None
    except ValueError: m_off = None
    try: rab = max(0.0, min(float(cfg.get("rabat_max_opony", 90)), float(req.get("rabat") or 0)))
    except ValueError: rab = 0.0
    over = {int(k): float(v) for k, v in (req.get("ceny") or {}).items() if str(v).strip() not in ("", "0")}
    c2 = dict(cfg, marza_proc=cfg["marza_proc"] if m_off is None else m_off)
    for pid, p in fresh.items():
        if not p: continue
        import math
        auto = sell_price(c2, p["netto"])
        if rab:
            auto = float(math.ceil(round(auto * (1 - rab / 100), 2) - 1e-9))
        p["cena_auto"] = auto
        p["cena_brutto"] = over.get(pid, auto)
        p["recznie"] = pid in over
    warnings = []
    rw, over_w = rabat_wymiany(req, cfg.get("rabat_max_wym", 100))
    kola = int(cfg["kola_na_auto"])
    rows, variants = [], {}
    sep = bool(req.get("osobno"))
    for vi, v in enumerate(req["pojazdy"]):
        v = {"rej": "", "pojazd": "", **v}
        s = norm_size(v["rozmiar"]) or v["rozmiar"]
        dia = (re.search(r"R(\d{2})", s) or [None, "16"])[1]
        typ = v.get("typ") or "osobowy"
        cen = cfg["wymiana_suv"] if typ == "suv" else cfg["wymiana_dost"] if typ == "dostawczy" else cfg["wymiana_kolo"]
        n_kol = int(v.get("ilosc") or 0) or kola   # wymiana tylu kół, ile opon; przy samej wymianie – komplet
        c0 = float(cen.get(dia, 0))
        kw = "R%s|%s" % (dia, typ)
        auto_w = cena_po_rabacie(c0, rw)
        c_w = over_w.get(kw, auto_w)
        v = dict(v, wym_tak=bool(v.get("wymiana")), wym_klucz=kw, wym_cennik=c0, wym_auto=auto_w, wym_szt=c_w, wym_recznie=kw in over_w)
        wym = c_w * n_kol if v.get("wymiana") else 0.0
        if v.get("wymiana") and not cen.get(dia):
            warnings.append("Brak ceny wymiany dla %s R%s (%s) – uzupełnij Ustawienia" % (v.get("rej") or s, dia, TYPY[typ]))
        n_tp = int(v.get("tpms") or 0)
        tp_kw = round(n_tp * float(cfg["tpms_cena"]), 2)
        tp_op = ("Obsługa TPMS przy wymianie: %d kół × %s" % (n_tp, pl(float(cfg["tpms_cena"])))) if n_tp else ""
        pr = v.get("przech") or ""
        pr_kw, pr_op = 0.0, ""
        if pr in ("opony", "kola"):
            big = int(dia) > 19
            pr_kw = float(cfg["przech_%s_%s" % (pr, "pow19" if big else "do19")])
            pr_op = "Przechowalnia %s (%s R19)" % ("opon" if pr == "opony" else "kół z felgami", "powyżej" if big else "do")
        v = dict(v, tpms_kw=tp_kw, tpms_op=tp_op, przech_kw=pr_kw, przech_op=pr_op, uslugi=tp_kw + pr_kw)
        if not v.get("nowe"):
            rows.append(dict(v, rozmiar=s, rodzaj="usługi" if not v.get("wymiana") else "tylko wymiana", wymiana=wym, opony=0, p=None, wariant=None))
            for key in variants: variants[key]["wymiana"] += wym
            continue
        for sez, lst in req["wybor"].get(s, {}).items():
            for k, pid in enumerate(lst):
                p = fresh.get(pid)
                if p and p["netto"] <= 0:
                    warnings.append("%s – brak ceny w xPartner (niedostępna do zamówienia), pominięto" % p["nazwa"]); continue
                if not p:
                    warnings.append("Produkt %s niedostępny w API" % pid); continue
                q = int(v.get("ilosc") or 4)
                if sep:
                    vl = " ".join(x for x in (v.get("rej"), v.get("pojazd")) if x) or s
                    if sum(1 for w in req["pojazdy"] if (" ".join(x for x in (w.get("rej"), w.get("pojazd")) if x) or norm_size(w["rozmiar"])) == vl) > 1:
                        vl += " (%d)" % (vi + 1)
                    key = (vl + ("" if sez == "wszystkie" else " · " + sez), k)
                else:
                    key = (sez, k)
                variants.setdefault(key, {"opony": 0.0, "wymiana": 0.0, "modele": set()})
                rows.append(dict(v, rozmiar=s, rodzaj=p["sezon"], p=p, ilosc=q, opony=round(p["cena_brutto"] * q, 2), wymiana=wym, wariant=key))
    # wymiana: każde auto liczone raz na wariant
    for key, var in variants.items():
        var["opony"] = sum(r["opony"] for r in rows if r["wariant"] == key)
        var["wymiana"] = sum(r["wymiana"] for r in rows if r["wariant"] == key) + sum(r["wymiana"] for r in rows if r["p"] is None)
        for f in ("tpms_kw", "przech_kw"):
            var[f] = sum(r[f] for r in rows if r["wariant"] == key) + sum(r[f] for r in rows if r["p"] is None)
        var["uslugi"] = var["tpms_kw"] + var["przech_kw"]
        var["modele"] = sorted({"%s %s" % (r["p"]["producent"].title(), r["p"]["model"]) for r in rows if r["wariant"] == key})
    if not variants and rows:
        variants[("Usługi", 0)] = {"opony": 0.0, "wymiana": sum(r["wymiana"] for r in rows), "tpms_kw": sum(r["tpms_kw"] for r in rows), "przech_kw": sum(r["przech_kw"] for r in rows), "uslugi": sum(r["uslugi"] for r in rows), "modele": []}
    # stany vs potrzeba
    need = {}
    for r in rows:
        if r["p"]: need[r["p"]["id"]] = need.get(r["p"]["id"], 0) + r["ilosc"]
    for pid, n in need.items():
        p = fresh[pid]
        if p and p["ilosc"] < n:
            warnings.append("%s – na stanie %d szt., potrzeba %d" % (p["nazwa"], p["ilosc"], n))
    return rows, variants, warnings

def safe_oid(o):
    o = re.sub(r"[^0-9_]", "", str(o or ""))
    return o or datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

def snap_ofert(rows):
    """Ceny i stany wybranych opon w chwili zapisu – do porównania przy ponownym otwarciu z historii."""
    out, byly = [], set()
    for r in rows:
        p = r.get("p")
        if p and p["id"] not in byly:
            byly.add(p["id"])
            out.append({"id": p["id"], "nazwa": p.get("nazwa", ""), "cena": p.get("cena_brutto", 0), "ilosc": int(p.get("ilosc") or 0)})
    return out


def zmiany_ofert(snap, rows):
    """Co się zmieniło od zapisu oferty: cena, stan, brak opony (lista dla żółtej ramki w Panelu)."""
    teraz, potrzeba = {}, {}
    for r in rows:
        p = r.get("p")
        if p:
            teraz[p["id"]] = p
            potrzeba[p["id"]] = potrzeba.get(p["id"], 0) + int(r.get("ilosc") or 0)
    out = []
    for s in snap or []:
        p = teraz.get(s.get("id"))
        if not p:
            out.append({"nazwa": s.get("nazwa", ""), "co": "niedostępna w xPartner lub nie w wynikach"})
            continue
        if abs(float(p.get("cena_brutto") or 0) - float(s.get("cena") or 0)) >= 0.5:
            out.append({"nazwa": s.get("nazwa", ""), "co": "cena %s → %s" % (pl(float(s.get("cena") or 0)), pl(float(p.get("cena_brutto") or 0))),
                        "w_gore": float(p.get("cena_brutto") or 0) > float(s.get("cena") or 0)})
        il = int(p.get("ilosc") or 0)
        if il < potrzeba.get(p["id"], 0):
            out.append({"nazwa": s.get("nazwa", ""), "co": "stan %d szt. (było %d) – za mało do oferty" % (il, int(s.get("ilosc") or 0)), "w_gore": True})
    return out


def save_hist(req, summ, rows=None):
    if not HIST:
        return
    oid = safe_oid(req.get("oid"))
    rec = {"osobno": req.get("osobno"), "marza": req.get("marza"), "rabat": req.get("rabat"), "ceny": req.get("ceny") or {},
           "rabat_wym": req.get("rabat_wym"), "ceny_wym": req.get("ceny_wym") or {},
           "oid": oid, "data": datetime.datetime.now().strftime("%d.%m.%Y %H:%M"), "klient": req.get("klient", ""),
           "pojazdy": req.get("pojazdy", []), "wybor": req.get("wybor", {}), "sel": req.get("sel", []),
           "warianty": summ, "oddzial": req.get("oddzial") or "", "snap": snap_ofert(rows or []), "uwagi_kl": uwagi_klienta(req)}
    hay = (rec["klient"] + " " + " ".join(v.get("rej", "") + " " + v.get("pojazd", "") + " " + v.get("rozmiar", "") for v in rec["pojazdy"])
           + " " + " ".join(m for w in summ for m in w.get("modele", []))).lower()
    HIST.save(oid, rec["klient"], rec, hay, owner=str(req.get("owner") or "").lower())   # oferta kolegi z oddziału – ten sam wpis

def macierz_hist(m):
    """Skrót felg z Historii (dane z bazy – mogą być zmienione przez kogokolwiek z dostępem): tylko teksty i liczby, najwyżej 3×3."""
    try:
        if not isinstance(m, dict):
            return None
        tx = lambda l: [str(x)[:200] for x in l[:3]] if isinstance(l, list) else []
        if not isinstance(m.get("ceny"), list) or not all(isinstance(r, list) for r in m["ceny"]):
            return None
        ceny = [[round(float(x), 2) for x in r[:3]] for r in m["ceny"][:3]]
        return {"felgi": tx(m.get("felgi")), "opony": tx(m.get("opony")), "ceny": ceny}
    except (TypeError, ValueError, AttributeError, KeyError):
        return None


def list_hist(q=""):
    out = []
    try:
        recs = HIST.list(q) if HIST else []
    except Exception:
        recs = []
    for row in recs:
        r = row.get("dane") or {}
        if not r.get("oid"):
            continue
        out.append({"id": row.get("id"), "kto": row.get("kto") or row.get("owner") or "", "owner": row.get("owner") or "",
                    "oid": r["oid"], "data": r.get("data"), "klient": r.get("klient", ""), "oddzial": r.get("oddzial") or "",
                    "typ": r.get("typ_oferty") or "",
                    "pojazdy": ", ".join(" ".join(x for x in (v.get("rej"), v.get("pojazd")) if x) or v.get("rozmiar", "") for v in r.get("pojazdy", [])),
                    "warianty": [{"wariant": w["wariant"], "modele": ", ".join(w["modele"]), "razem": w["razem"]} for w in r.get("warianty", [])],
                    "razem": max([w.get("razem", 0) for w in r.get("warianty", [])] or [0]),
                    "status": row.get("status") or "nowa", "status_at": row.get("status_at") or "",
                    "oddzwon": do_oddzwonienia(row.get("status"), row.get("status_at")),
                    "uwagi": row.get("uwagi") or "", "uwagi_at": row.get("uwagi_at") or "", "uwagi_kto": row.get("uwagi_kto") or "",
                    "macierz": macierz_hist(r.get("macierz"))})
    return out


STATUSY_OFERT = {"nowa": "Nowa", "wyslana": "Wysłana", "przyjeta": "Przyjęta", "odrzucona": "Odrzucona", "zamowiona": "Zamówiona"}
ODDZWON_DNI = 2


def do_oddzwonienia(status, status_at, teraz=None):
    """Wysłana, a klient nie odpowiedział od 2 dni -> przypomnij, żeby zadzwonić."""
    if status != "wyslana" or not status_at:
        return False
    try:
        t = datetime.datetime.fromisoformat(str(status_at).replace("Z", "+00:00"))
    except ValueError:
        return False
    teraz = teraz or datetime.datetime.now(datetime.timezone.utc)
    return (teraz - t).total_seconds() >= ODDZWON_DNI * 86400


def pl(x):
    s = "{:,.2f}".format(x).replace(",", " ").replace(".", ",")
    return s + " zł"

# ---------------------------------------------------------------- HTTP

# ---------------------------------------------------------------- szablon Excel z pojazdami
SZABLON_KOL = ["Rejestracja", "Marka", "Model", "Rozmiar", "Ilość opon", "Typ auta", "Wymiana", "Czujniki TPMS", "Przechowalnia"]


def szablon_xlsx():
    """Pusty szablon zapytania (lista pojazdów) z listami wyboru i przykładem. Zwraca ścieżkę pliku."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    wb = Workbook()
    ws = wb.active
    ws.title = "Pojazdy"
    ws.append(SZABLON_KOL)
    ws.append(["DW5444LW", "Skoda", "Octavia", "205/55 R16", 4, "osobowy", "TAK", "NIE", "NIE"])
    for c in ws[1]:
        c.font = Font(b=True, color="FFFFFFFF")
        c.fill = PatternFill("solid", fgColor="FFE30613")
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for c in ws[2]:
        c.font = Font(i=True, color="FF7A7A7A")
    for col, w in zip("ABCDEFGHI", [14, 14, 16, 14, 11, 13, 10, 13, 16]):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A2"
    for rng, lst in (("F2:F500", '"osobowy,SUV,dostawczy"'), ("G2:G500", '"TAK,NIE"'),
                     ("H2:H500", '"TAK,NIE"'), ("I2:I500", '"TAK,NIE"')):
        dv = DataValidation(type="list", formula1=lst, allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(rng)
    dv = DataValidation(type="whole", operator="between", formula1="0", formula2="20", allow_blank=True)
    ws.add_data_validation(dv)
    dv.add("E2:E500")
    inf = wb.create_sheet("Instrukcja")
    for line in ("Jak wypełnić:",
                 "• Jeden pojazd = jeden wiersz w arkuszu „Pojazdy”. Wiersz 2 to przykład – nadpisz go albo usuń.",
                 "• Rozmiar w dowolnym zapisie: 205/55 R16, 205/55 16 albo 2055516. To jedyna wymagana kolumna.",
                 "• Ilość opon: 0 = auto tylko na wymianę (bez nowych opon). Puste = 4.",
                 "• Typ auta (osobowy / SUV / dostawczy) oraz Wymiana, Czujniki TPMS, Przechowalnia (TAK / NIE) – wybierz z listy.",
                 "• Czujniki TPMS = TAK: koła mają czujniki ciśnienia – dopłata za obsługę czujnika przy wymianie każdej opony (przy samej wymianie – 4 koła). Przechowalnia = TAK: przechowanie opon.",
                 "• Zapisz plik i w programie kliknij „📤 Wczytaj z Excela”."):
        inf.append([line])
    inf.column_dimensions["A"].width = 100
    inf["A1"].font = Font(b=True, size=13)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "Szablon_zapytania_opony.xlsx")
    try:
        wb.save(path)
    except PermissionError:   # plik otwarty w Excelu
        path = os.path.join(OUT_DIR, "Szablon_zapytania_opony_%s.xlsx" % datetime.datetime.now().strftime("%H%M%S"))
        wb.save(path)
    return path


def _norm_head(h):
    return re.sub(r"[^a-ząćęłńóśźż]", "", str(h or "").lower())


def czytaj_xlsx(data: bytes):
    """Pojazdy z pliku Excel: najpierw po nagłówkach (szablon albo podobna tabela), inaczej każdy wiersz jak tekst."""
    import io
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    ws = wb["Pojazdy"] if "Pojazdy" in wb.sheetnames else wb.worksheets[0]
    rows = [["" if v is None else str(v).strip() for v in r] for r in ws.iter_rows(values_only=True)]
    rows = [r for r in rows if any(r)]
    if not rows:
        return []
    alias = {"rej": ("rejestracja", "nrrej", "nrrejestracyjny", "numerrejestracyjny", "tablica", "rej"),
             "marka": ("marka", "producentauta"), "model": ("model", "pojazd", "samochód", "samochod", "auto"),
             "rozmiar": ("rozmiar", "rozmiaropon", "rozmiaropony", "opony", "opona"),
             "ilosc": ("iloscopon", "ilośćopon", "ilosc", "ilość", "szt", "sztuk"),
             "typ": ("typauta", "typ", "rodzajauta"), "wym": ("wymiana", "montaż", "montaz"),
             "tpms": ("czujnikitpms", "tpms", "czujniki"), "przech": ("przechowalnia", "depozyt"),
             "tak": ("wymaganowychopon", "noweopony", "nowe")}
    head = [_norm_head(h) for h in rows[0]]
    col = {}
    for key, names in alias.items():
        for i, h in enumerate(head):
            if h in names and i not in col.values():
                col[key] = i
                break
    out = []
    if "rozmiar" in col:
        for r in rows[1:]:
            g = lambda k: r[col[k]] if k in col and col[k] < len(r) else ""
            size = norm_size(g("rozmiar"))
            if not size:
                continue
            il_txt = g("ilosc")
            try:
                il = int(float(il_txt.replace(",", "."))) if il_txt != "" else 4
            except ValueError:
                il = 4
            if g("tak").upper() == "NIE":
                il = 0
            typ = g("typ").lower()
            typ = "suv" if ("suv" in typ or "4x4" in typ) else "dostawczy" if "dostaw" in typ else "osobowy"
            pr = g("przech").lower()
            pr = ("kola" if pr.startswith(("koł", "kol")) else "opony" if pr.startswith(("opon", "tak", "t", "1", "x"))
                  and not pr.startswith("tr") else "")
            tv = g("tpms").strip().upper()
            if tv in ("TAK", "T", "X", "PRAWDA", "TRUE"):
                tp = il if il > 0 else 4
            else:
                try:
                    tp = max(0, min(8, int(float(tv.replace(",", ".") or 0))))
                except ValueError:
                    tp = 0
            wym = g("wym").upper() in ("TAK", "T", "1", "X", "PRAWDA", "TRUE") or (il == 0 and g("tak").upper() == "NIE")
            pojazd = " ".join(x.title() if not (len(x) <= 3 and x.isalpha()) else x.upper() for x in (g("marka"), g("model")) if x)
            out.append({"rej": re.sub(r"\s+", "", g("rej")).upper(), "pojazd": pojazd, "rozmiar": size, "ilosc": il,
                        "nowe": il > 0, "wymiana": wym, "typ": typ, "tpms": tp, "przech": pr})
        return out
    return parse_request_text("\n".join(" ".join(r) for r in rows))


# ---------------------------------------------------------------- obsługa poleceń strony (window.pywebview.api.call)
class Odpowiedz(Exception):
    def __init__(self, code, body):
        super().__init__(str(body))
        self.code, self.body = code, body


# ------------------------------------------------------------ PDF oferty (jeden model opony)
# Wzór pdf_wzor.html jest wspólny z aplikacją Android (mobile/www/pdf_wzor.js – kopia, test zgodności pilnuje).
PDF_WZOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdf_wzor.html")
OSTATNIA = {}   # ostatnio wyliczona oferta (dla /api/pdf): req, wiersze
EU_KOLORY = [("A", "#00A651", "#fff"), ("B", "#4CB848", "#fff"), ("C", "#BFD730", "#111"), ("D", "#FFF200", "#111"), ("E", "#F7941D", "#fff")]
KLASA_PDF = {"PREMIUM": "PREMIUM", "MIDDLE": "ŚREDNIA", "BUDGET": "BUDŻET"}
EPREL_IMG = "https://eprel.ec.europa.eu/api/products/tyres/%s/labels?format=PNG"   # oficjalna etykieta UE z kodem QR
ODDZIAL_POLA = ("nazwa", "adres", "tel", "www", "email")

def _esc(v):
    return (str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;"))

def _szukaj(stos, k):
    for c in reversed(stos):
        if isinstance(c, dict) and k in c:
            return c[k]
    return None

_TAG = re.compile(r"\{\{(\{?)([#^/>]?)\s*([\w.]+)\s*\}?\}\}")

def wypelnij(tpl, ctx, stos=None):
    """Wypełnia wzór: {{x}} (tekst zabezpieczony), {{{x}}}, {{#x}}…{{/x}} (gdy jest / każdy element listy), {{^x}}…{{/x}}."""
    stos = (stos or []) + [ctx]
    out, i = [], 0
    while True:
        m = _TAG.search(tpl, i)
        if not m:
            out.append(tpl[i:]); break
        out.append(tpl[i:m.start()])
        raw, typ, k = m.group(1), m.group(2), m.group(3)
        if typ in ("#", "^"):
            # znajdź pasujące zamknięcie (z zagnieżdżeniem tej samej nazwy)
            glab, j, koniec_wn = 1, m.end(), m.end()
            zn = re.compile(r"\{\{([#^/])\s*" + re.escape(k) + r"\s*\}\}")
            while glab:
                n = zn.search(tpl, j)
                if not n:
                    raise ValueError("wzór: brak {{/%s}}" % k)
                glab += -1 if n.group(1) == "/" else 1
                koniec_wn, j = n.start(), n.end()
            wn, v = tpl[m.end():koniec_wn], _szukaj(stos, k)
            if typ == "^":
                if not v:
                    out.append(wypelnij(wn, {}, stos))
            elif isinstance(v, list):
                out.extend(wypelnij(wn, e if isinstance(e, dict) else {".": e}, stos) for e in v)
            elif v:
                out.append(wypelnij(wn, v if isinstance(v, dict) else {}, stos))
            i = j
            continue
        v = _szukaj(stos, k)
        out.append("" if v is None or v is False else (str(v) if raw else _esc(v)))
        i = m.end()
    return "".join(out)

def wzor_pdf():
    """Wzór + fragmenty z dołu pliku (<!--nazwa-->…) wstawione w miejsca {{>nazwa}}."""
    with open(PDF_WZOR, encoding="utf-8") as f:
        czesci = re.split(r"<!--(\w+)-->", f.read())
    t, frag = czesci[0], {czesci[i]: czesci[i + 1].strip() for i in range(1, len(czesci) - 1, 2)}
    for _ in range(3):
        for k, v in frag.items():
            t = t.replace("{{>%s}}" % k, v)
    return t

PDF_POROWNANIE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdf_porownanie.html")
KLASY_EU = "ABCDE"


def _liczba(s):
    """'1 780,00 zł' -> 1780.0 (kwoty z pdf_dane)."""
    try:
        return float(re.sub(r"[^\d,]", "", str(s)).replace(",", "."))
    except ValueError:
        return 0.0


def porownanie_dane(cfg, req, rows, pids, oddzial, kto="", logo=""):
    """2–3 modele obok siebie: od najtańszego; plusy liczone względem najtańszego z etykiety UE (orientacyjnie)."""
    pids = list(dict.fromkeys(int(x) for x in pids))
    if not 2 <= len(pids) <= 3:
        raise ValueError("Porównanie obejmuje 2 lub 3 modele opon – zmień wybór.")
    D = sorted((pdf_dane(cfg, req, rows, pid, oddzial, kto, logo) for pid in pids), key=lambda d: _liczba(d["brutto"]))
    P = {r["p"]["id"]: r["p"] for r in rows if r.get("p")}
    poziomy = ["EKONOMICZNA", "POLECANA", "PREMIUM"] if len(D) == 3 else ["EKONOMICZNA", "PREMIUM"]
    baza = P.get(int(D[0]["xp_id"]), {})
    kol = []
    for i, d in enumerate(D):
        p = P.get(int(d["xp_id"]), {})
        plusy = []
        if i:
            km = KLASY_EU.find(baza.get("mokra") or "?") - KLASY_EU.find(p.get("mokra") or "?")
            if p.get("mokra") and baza.get("mokra") and km > 0:
                plusy.append("hamowanie na mokrym o %d kl. lepsze – do ok. %s m krócej z 80 km/h" % (km, ("%g" % (4.5 * km)).replace(".", ",")))
            ko = KLASY_EU.find(baza.get("opory") or "?") - KLASY_EU.find(p.get("opory") or "?")
            if p.get("opory") and baza.get("opory") and ko > 0:
                plusy.append("opory toczenia o %d kl. niższe – ok. %d l paliwa mniej na 40 000 km" % (ko, 37 * ko))
            if p.get("halas") and baza.get("halas") and int(baza["halas"]) - int(p["halas"]) >= 2:
                plusy.append("ciszej o %d dB" % (int(baza["halas"]) - int(p["halas"])))
        kol.append({"poziom": poziomy[i], "best": (i == 1) if len(D) == 3 else (i == 1), "tytul": d["tytul"],
                    "sezon": d["tag"].replace("OPONA ", "", 1), "indeks": d["indeks"], "dot": d["dot"], "snieg": d["snieg"],
                    "mokra": p.get("mokra") or "", "opory": p.get("opory") or "", "halas": d["halas"],
                    "plusy": [{"t": t} for t in plusy], "cena_szt": d["cena_szt"], "brutto": d["brutto"], "netto": d["netto"], "z_usl": d["uslugi"]})
    d0 = D[0]
    uslugi = [x["nazwa"] for x in d0["pozycje"] if not x["nazwa"].startswith("Opona")]
    return dict({k: d0[k] for k in ("logo", "nr", "data", "wazna", "o_nazwa", "o_adres", "o_tel", "o_www", "o_kom", "klient", "pojazd",
                                     "kto", "rozmiar", "vat_proc", "rabaty")},
                kolumny=kol, uslugi=", ".join(uslugi) if uslugi else "same opony (bez usług)")


def porownanie_html(cfg, req, rows, pids, oddzial, kto="", logo=""):
    with open(PDF_POROWNANIE, encoding="utf-8") as f:
        return wypelnij(f.read(), porownanie_dane(cfg, req, rows, pids, oddzial, kto, logo))


def _skala(lit):
    return [{"l": l, "kolor": k, "tekst": t, "szer": 34 + 9 * i, "on": l == lit} for i, (l, k, t) in enumerate(EU_KOLORY)]

def _data_oid(oid, dni=0):
    try:
        d = datetime.date(int(oid[0:4]), int(oid[4:6]), int(oid[6:8]))
    except (ValueError, TypeError):
        d = datetime.date.today()
    return (d + datetime.timedelta(days=dni)).strftime("%d.%m.%Y")

def z_fotami(rows, fotos):
    """Wiersze oferty ze zdjęciem opony z bazy (data:image/jpeg) zamiast pustego pola – kopie, oferta w pamięci bez zmian."""
    if not isinstance(fotos, dict) or not fotos:
        return rows
    out = []
    for r in rows:
        u = fotos.get(str((r.get("p") or {}).get("id"))) if r.get("p") else None
        out.append(dict(r, p=dict(r["p"], foto=u)) if isinstance(u, str) and FOTO_DATA.fullmatch(u) else r)
    return out


def pdf_dane(cfg, req, rows, pid, oddzial, kto="", logo=""):
    """Dane PDF dla jednego modelu opony: pojazdy z tą oponą, każda usługa osobno, rabat, netto/VAT/brutto."""
    R = [r for r in rows if r.get("p") and r["p"]["id"] == pid]
    if not R:
        raise ValueError("Tej opony nie ma w ofercie – wygeneruj ofertę ponownie.")
    if not oddzial or not all((oddzial.get(k) or "").strip() for k in ("nazwa", "adres", "tel")):
        raise ValueError("Brak danych oddziału (nazwa, adres, telefon) – administrator uzupełnia je w Panelu: Ustawienia → Oddziały.")
    p = R[0]["p"]
    vat = float(cfg.get("vat_proc") or 23)
    try: rab = max(0.0, min(float(cfg.get("rabat_max_opony", 90)), float(req.get("rabat") or 0)))
    except ValueError: rab = 0.0
    przed_szt = p["cena_brutto"] if (p.get("recznie") or not rab) else sell_price(cfg, p["netto"])
    il = sum(int(r.get("ilosc") or 0) for r in R)
    poz = [{"nazwa": "Opona " + p["nazwa"], "q": il, "j": "szt.", "c": przed_szt, "po": p["cena_brutto"],
            "r": rab if przed_szt > p["cena_brutto"] else 0}]
    kola = int(cfg["kola_na_auto"])
    rw, _ = rabat_wymiany(req, cfg.get("rabat_max_wym", 100))
    wym, rabat_wym_kw = {}, 0.0
    for r in R:
        if r.get("wym_tak", r.get("wymiana")):
            n = int(r.get("ilosc") or 0) or kola
            dia = (re.search(r"R(\d{2})", r.get("rozmiar") or "") or [None, ""])[1]
            typ = r.get("typ") or "osobowy"
            szt = r.get("wym_szt", round(r["wymiana"] / n, 2))
            c = r.get("wym_cennik", szt) if (rw and not r.get("wym_recznie")) else szt
            rabat_wym_kw += (c - szt) * n
            key = (dia, typ, round(c, 2), round(szt, 2))
            wym[key] = wym.get(key, 0) + n
    for (dia, typ, c, szt), n in wym.items():
        poz.append({"nazwa": "Wymiana opon – demontaż, montaż, wyważenie (R%s%s)" % (dia, "" if typ == "osobowy" else ", " + TYPY.get(typ, typ)),
                    "q": n, "j": "szt.", "c": c, "po": szt, "r": rw if c > szt else 0})
    n_tp = sum(int(r.get("tpms") or 0) for r in R)
    if n_tp:
        poz.append({"nazwa": "Obsługa czujnika ciśnienia TPMS przy wymianie opony", "q": n_tp, "j": "szt.", "c": float(cfg["tpms_cena"])})
    dep = {}
    for r in R:
        if r.get("przech_kw"):
            key = (r["przech_op"], r["przech_kw"])
            dep[key] = dep.get(key, 0) + 1
    for (op, c), n in dep.items():
        poz.append({"nazwa": "Depozyt – " + op[:1].lower() + op[1:] + ", 1 sezon", "q": n, "j": "kpl.", "c": float(c)})
    przed = round(sum(x["q"] * x["c"] for x in poz), 2)
    rabat_kw = round((przed_szt - p["cena_brutto"]) * il, 2)
    rabat_wym_kw = round(rabat_wym_kw, 2)
    brutto = round(przed - rabat_kw - rabat_wym_kw, 2)
    netto = round(brutto / (1 + vat / 100), 2)
    oid = str(req.get("oid") or "")
    poj = []
    for r in R:
        t = " · ".join(x for x in ((r.get("pojazd") or "").strip(), (r.get("rej") or "").strip().upper()) if x)
        if t and t not in poj:
            poj.append(t)
    sez = (p.get("sezon") or "").upper()
    cechy = dict(CECHY.get(pid) or {}, **{k: v for k, v in (p.get("attrs") or {}).items() if v})
    hk = (cechy.get("Hałas") or "").strip()[:1].upper()
    eprel = re.sub(r"\D", "", cechy.get("Kod EPREL") or "")[:12]
    eu = bool(p.get("mokra") or p.get("opory") or p.get("halas"))
    vp = ("%g" % vat).replace(".", ",")
    return {
        "logo": logo, "nr": "OF/%s/%s/%s-%s" % (oid[0:4], oid[4:6], oid[6:8], oid[9:13]) if len(oid) >= 13 else "OF/" + oid,
        "data": _data_oid(oid), "wazna": _data_oid(oid, int(cfg.get("waznosc_dni") or 7)),
        "o_nazwa": oddzial.get("nazwa", ""), "o_adres": oddzial.get("adres", ""), "o_tel": oddzial.get("tel", ""),
        "o_www": oddzial.get("www", ""), "o_email": oddzial.get("email", ""),
        "o_kom": [{"t": t.strip()} for t in re.split(r"[,;]", oddzial.get("kom", "") or "") if t.strip()],
        "xp_id": str(p.get("id") or ""),
        "klient": (req.get("klient") or "").strip(), "pojazd": ", ".join(poj), "kto": kto,
        "tag": "OPONA " + sez + (" · " + KLASA_PDF[p["klasa"]] if p.get("klasa") in KLASA_PDF else "") + (" · DEMO" if p.get("demo") else "") + (" · RUN FLAT" if p.get("standard") is False else ""),
        "tytul": p["nazwa"], "producent": p.get("producent", ""),
        "model": p.get("model", "") + (" (run flat)" if p.get("standard") is False and p.get("model") else ""), "rozmiar": R[0].get("rozmiar", ""),
        "indeks": p.get("indeks", ""), "dot": p.get("dot", ""), "foto": p.get("foto", ""), "ean": p.get("ean", ""),
        "eu": eu or bool(eprel), "ma_opory": bool(p.get("opory")), "ma_mokra": bool(p.get("mokra")),
        "skala_opory": _skala(p.get("opory")), "skala_mokra": _skala(p.get("mokra")),
        "halas": p.get("halas") or "", "halas_klasa": hk if hk in ("A", "B", "C") else "",
        "snieg": bool((cechy.get("Przyczepność na śniegu") or "").strip()), "lod": bool((cechy.get("Przyczepność na lodzie") or "").strip()),
        "eprel": eprel, "eprel_img": EPREL_IMG % eprel if eprel else "",
        "cena_szt": pl(p["cena_brutto"]), "cena_szt_netto": pl(round(p["cena_brutto"] / (1 + vat / 100), 2)),
        "uslugi": len(poz) > 1,   # same opony -> w ramce ceny „Razem”, nie „Komplet z usługami” (2026-12-09)
        "pozycje": [{"nazwa": x["nazwa"], "ilosc": "%d %s" % (x["q"], x["j"]), "cena": pl(x["c"]),
                     "rab": ("−" + ("%g" % x["r"]).replace(".", ",") + "%") if x.get("r") else "",
                     "cena_po": pl(x.get("po", x["c"])), "wartosc": pl(round(x["q"] * x.get("po", x["c"]), 2))} for x in poz],
        "oszczednosc": pl(round(rabat_kw + rabat_wym_kw, 2)), "cena_szt_przed": pl(przed_szt) if przed_szt > p["cena_brutto"] else "",
        "rabat": (("%g" % rab).replace(".", ",") + "%") if rabat_kw > 0 else "", "przed": pl(przed), "rabat_kw": pl(rabat_kw),
        "rabat_wym": (("%g" % rw).replace(".", ",") + "%") if rabat_wym_kw > 0 else "", "rabat_wym_kw": pl(rabat_wym_kw),
        "rabaty": rabat_kw > 0 or rabat_wym_kw > 0,
        "netto": pl(netto), "vat": pl(round(brutto - netto, 2)), "vat_proc": vp, "brutto": pl(brutto),
    }

def pdf_html(cfg, req, rows, pid, oddzial, kto="", logo=""):
    return wypelnij(wzor_pdf(), pdf_dane(cfg, req, rows, pid, oddzial, kto, logo))

PDF_TEKSTY = ("warunki", "cta_t", "cta_p", "por_t", "por_p")   # teksty PDF oddziału (Ustawienia → PDF i oddziały, admin)
_WAR_RE = re.compile(r'<div class="war">Oferta ważna do (\S+) lub do wyczerpania zapasów\. Ceny zawierają VAT ([\d,]+)%\. Termin montażu do uzgodnienia telefonicznie\.</div>')
_CTA_RE = re.compile(r'(<div class="cta"><div><b>)(.*?)(</b><br><span>)(.*?)(</span>)', re.S)


def teksty_pdf(html, oddzial, porownanie=False):
    """Własne teksty oddziału na PDF (puste = tekst domyślny ze wzoru). Podmiana po wypełnieniu wzoru – wzory i ich kopia
    w aplikacji telefonu zostają bez zmian. W warunkach można użyć {data} (ważna do) i {vat}."""
    escape = _esc
    o = oddzial or {}
    war = (o.get("warunki") or "").strip()
    if war:
        html = _WAR_RE.sub(lambda m: '<div class="war">%s</div>' % escape(war).replace("{data}", m.group(1)).replace("{vat}", m.group(2) + "%"), html)
    t, p = ((o.get("por_t") or "").strip(), (o.get("por_p") or "").strip()) if porownanie else ((o.get("cta_t") or "").strip(), (o.get("cta_p") or "").strip())
    if t or p:
        html = _CTA_RE.sub(lambda m: m.group(1) + (escape(t) if t else m.group(2)) + m.group(3) + (escape(p) if p else m.group(4)) + m.group(5), html)
    return html


UWAGI_KL_MAX = 300


def uwagi_klienta(body, req=None):
    """Uwagi dla klienta wpisane w ofercie (drukują się na PDF) – zwykły tekst, najwyżej 300 znaków."""
    t = (body or {}).get("uwagi_kl")
    if t is None and req:
        t = req.get("uwagi_kl")
    return re.sub(r"\s+", " ", str(t or "")).strip()[:UWAGI_KL_MAX]


def uwagi_pdf(html, txt):
    """Ramka „Uwagi” nad blokiem z telefonem (na każdej stronie PDF); pusty tekst – PDF bez zmian (decyzja właściciela 2026-12-02)."""
    if not txt:
        return html
    ramka = ('<div class="ukl" style="margin:8px 0 0;padding:6px 12px;border:1px solid #ddd;border-left:4px solid #141414;border-radius:8px;'
             'font-size:9pt;line-height:1.35;color:#222;break-inside:avoid;overflow-wrap:anywhere;word-break:break-word"><b style="display:block;font-size:7.5pt;letter-spacing:.06em;color:var(--kt,#E30613);'
             'text-transform:uppercase">Uwagi</b>%s</div>' % _esc(txt))
    return html.replace('<div class="cta">', ramka + '<div class="cta">')


GRAFIKA_MAX = 15_000_000


def grafika_png(body, open_path=None):
    """Grafika na Facebooka (PNG narysowany w Panelu) -> plik w folderze ofert; zwraca {"plik": ścieżka}.
    Przyjmuje tylko prawdziwy PNG (nagłówek pliku), najwyżej 15 MB; nazwa pliku bez znaków specjalnych."""
    import base64
    import binascii
    import datetime
    u = body.get("png")
    if isinstance(u, str) and len(u) > GRAFIKA_MAX * 4 // 3 + 64:
        raise ApiError("Grafika jest za duża.")
    m = re.fullmatch(r"data:image/png;base64,([A-Za-z0-9+/]+={0,2})", u if isinstance(u, str) else "")
    if not m:
        raise ApiError("Brak grafiki do zapisania.")
    try:
        dane = base64.b64decode(m.group(1), validate=True)
    except (binascii.Error, ValueError):
        raise ApiError("Grafika jest uszkodzona.")
    if dane[:8] != b"\x89PNG\r\n\x1a\n" or len(dane) > GRAFIKA_MAX:
        raise ApiError("Grafika jest uszkodzona albo za duża.")
    os.makedirs(OUT_DIR, exist_ok=True)
    nazwa = re.sub(r"[^0-9A-Za-z_-]+", "_", str(body.get("nazwa") or "grafika")).strip("_")[:90] or "grafika"
    p = os.path.join(OUT_DIR, "%s_%s.png" % (nazwa, datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]))
    tmp = p + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(dane)
    os.replace(tmp, p)
    if open_path and not body.get("bez_otwierania"):
        open_path(p)
    return {"plik": p}


def polacz_strony(strony):
    """Kilka PDF-ów (pełne strony HTML z tego samego wzoru) -> jeden dokument, każda opona na osobnej stronie A4."""
    if len(strony) == 1:
        return strony[0]
    glowa = strony[0].split("<body>", 1)[0]
    srodki = [h.split("<body>", 1)[1].rsplit("</body>", 1)[0] for h in strony]
    styl = "<style>.page{break-after:page}.page:last-of-type{break-after:auto}</style>"
    return glowa.replace("</head>", styl + "</head>", 1) + "<body>" + "".join(srodki) + "</body></html>"

FELGI_OSTATNIE = {}   # id -> kafelek z ostatniego wyszukiwania (oferta liczy cenę z tej samej kopii)


def cena_felgi(cfg, netto):
    """Cena felgi brutto wg Ustawień → Felgi: marża % od zakupu netto albo zakup brutto + kwota z progów; zaokrąglenie."""
    vat = 1 + float(cfg.get("vat_proc") or 23) / 100
    if netto <= 0:
        return 0.0
    if cfg.get("felgi_tryb") == "kwota":
        brutto = round(netto * vat, 2)
        c = brutto + doplata_progowa({"progi": cfg.get("felgi_progi") or []}, brutto)
    else:
        c = netto * (1 + float(cfg.get("marza_felgi") or 0) / 100) * vat
    return zaokr(c, cfg.get("zaokr_felgi", 1))


def cena_czujnika(cfg, netto):
    """Czujnik TPMS (część) do kompletu z felgami: zakup netto + marża czujników + VAT, zaokrąglenie jak felgi."""
    if netto <= 0:
        return 0.0
    return zaokr(netto * (1 + float(cfg.get("marza_czujniki") or 0) / 100) * (1 + float(cfg.get("vat_proc") or 23) / 100), cfg.get("zaokr_felgi", 1))


def _proc(v, mx):
    try:
        return max(0.0, min(float(mx), float(str(v or 0).replace(",", "."))))
    except ValueError:
        return 0.0


def _felga_po_id(kat, fid, m, vat, cena=None):
    """Felga z ostatniego wyszukiwania, a gdy jej tam nie ma (oferta z Historii) – z kopii pliku, z aktualną ceną."""
    from oferty import felgi as FG
    f = FELGI_OSTATNIE.get(fid)
    if f:
        return f
    for p in (kat.felgi() if kat and hasattr(kat, "felgi") else None) or []:
        if int(p.get("id") or 0) == fid:
            f = FG.info(p, m, vat, cena)
            FELGI_OSTATNIE[fid] = f
            return f
    return None


CZESCI_XP = {}   # (konto oddziału, id) -> (czas, produkt): opony i czujniki do oferty felg, sprawdzone w xPartner (2 min)


def _czesc_xp(cfg, x, co):
    """Opona / czujnik do kompletu z felgami: z okna przychodzi tylko indeks – nazwa, kod i cena zakupu z xPartner."""
    if not isinstance(x, dict) or not str(x.get("id") or "").strip().isdigit():
        return None
    pid = int(x["id"])
    klucz = (cfg.get("oddzial_xp") or "", pid)   # ceny zakupu mogą się różnić między kontami oddziałów (recenzja 1.2.60)
    t, p = CZESCI_XP.get(klucz, (0, None))
    if not p or time.time() - t > 120:
        try:
            p = get_product(cfg, pid)
        except Exception:
            raise ApiError("Nie udało się sprawdzić ceny %s w xPartner – spróbuj za chwilę." % co)
        CZESCI_XP[klucz] = (time.time(), p)
    if not p or float(p.get("netto") or 0) <= 0:
        raise ApiError("%s o indeksie %d nie ma już w xPartner (albo nie ma ceny) – zmień %s." % ("Opony" if co == "opony" else "Czujnika", pid, "opony" if co == "opony" else "czujnik"))
    roz = find_sizes(p.get("nazwa") or "")
    out = {"id": pid, "nazwa": str(p.get("nazwa") or "")[:200], "kod": str(p.get("kod") or "")[:60], "netto": float(p["netto"]),
           "rozmiar": roz[0] if roz else ""}
    if co == "opony" and isinstance(p.get("attrs"), dict):   # do PDF macierzy felgi × opony: sezon i etykieta UE
        try:
            e = enrich(cfg, dict(p, netto=float(p["netto"])))
            out.update(sezon=e["sezon"], producent=e["producent"], model=e["model"], indeks=e["indeks"], opory=e["opory"],
                       mokra=e["mokra"], halas=e["halas"])
        except (KeyError, TypeError, ValueError, AttributeError):
            pass
    return out


OPONY_MAX = 3   # opon do porównania w ofercie felg (macierz felgi × opony)


def felgi_licz(cfg, body):
    """Oferta felg: 1–3 felgi = 1–3 propozycje; opony, czujniki, montaż i przechowalnia wspólne. Ceny jak w ofercie opon:
    wyliczona (po rabacie) albo wpisana ręcznie; rabat osobno na felgi, opony i montaż (decyzja właściciela 2026-11-26)."""
    from oferty import felgi as FG
    import math
    kat = KONTO.get("katalog")
    m, vat = float(cfg["marza_felgi"]), float(cfg.get("vat_proc") or 23)
    ids = [int(x) for x in (body.get("felgi") or ([body["felga"]] if body.get("felga") else [])) if str(x).strip().isdigit()][:int(cfg["felgi_max"])]
    if not ids:
        raise ApiError("Wybierz felgę z wyników wyszukiwania.")
    felgi = []
    for fid in ids:
        f = _felga_po_id(kat, fid, m, vat, lambda n: cena_felgi(cfg, n))
        if not f:
            raise ApiError("Felgi o indeksie %d nie ma już w ofercie xPartner – usuń ją z oferty." % fid)
        if float(f.get("netto") or 0) <= 0:
            raise ApiError("Felga o indeksie %d nie ma ceny w xPartner – usuń ją z oferty." % fid)
        felgi.append(dict(f, cena=cena_felgi(cfg, float(f["netto"]))))   # zawsze wg aktualnych Ustawień → Felgi
    rab = body.get("rabat") if isinstance(body.get("rabat"), dict) else {}
    rf, ro = _proc(rab.get("f"), cfg["rabat_max_felgi"]), _proc(rab.get("o"), cfg["rabat_max_opony"])
    rw, over_w = rabat_wymiany({"rabat_wym": rab.get("m"), "ceny_wym": body.get("ceny_wym") or {}}, cfg["rabat_max_wym"])
    over = {}
    for k, v in (body.get("ceny") or {}).items():
        try:
            if float(str(v).replace(",", ".")) > 0:
                over[str(k)] = float(math.ceil(float(str(v).replace(",", "."))))
        except ValueError:
            pass
    il = max(1, min(40, int(body.get("ilosc") or 4)))
    edycja = []
    # opony: jedna (komplet) albo do 3 do porównania – PDF „macierz” felgi × opony (decyzja właściciela 2026-12-01)
    lista_op = body.get("opony") if isinstance(body.get("opony"), list) else [body.get("opona")]
    ops, widziane = [], set()
    for x in lista_op[:OPONY_MAX * 3]:
        if len(ops) >= OPONY_MAX:
            break
        o = _czesc_xp(cfg, x, "opony")   # cena i nazwa z xPartner, nie z okna
        if not o or o["id"] in widziane:
            continue
        widziane.add(o["id"])
        auto = cena_po_rabacie(sell_price(cfg, float(o["netto"])), ro)
        o = dict(o, cena_brutto=over.get(str(o.get("id")), auto), przed=sell_price(cfg, float(o["netto"])), nr=len(ops) + 1)
        # krótka nazwa do PDF: „WINDFORCE TERRA MASTER A/S” + „225/45 R18 95W XL” zamiast pełnej nazwy z xPartner
        o["krotka"] = bez_demo(" ".join(t for t in (o.get("producent"), o.get("model")) if t)) or bez_demo(o["nazwa"])
        ind = o.get("indeks") or ""
        o["opis"] = " ".join(t for t in (o.get("rozmiar"), ind, "XL" if re.search(r"\bXL\b", o["nazwa"]) and "XL" not in ind else "") if t) \
            if o.get("producent") or o.get("model") else ""   # bez danych xPartner nazwa ma już rozmiar
        edycja.append({"id": o["id"], "k": "opona", "nazwa": "Opona " + ("%d · " % o["nr"] if len(lista_op) > 1 else "") + str(o.get("nazwa") or ""),
                       "zakup": round(float(o["netto"]) * (1 + vat / 100), 2), "auto": auto, "cena": o["cena_brutto"], "recznie": str(o.get("id")) in over})
        ops.append(o)
    op = ops[0] if ops else None
    cz = _czesc_xp(cfg, body.get("czujnik"), "czujnika")
    c_cz = 0.0
    if cz:
        auto = cena_czujnika(cfg, float(cz["netto"]))
        c_cz = over.get(str(cz.get("id")), auto)
        edycja.append({"id": cz["id"], "k": "czujnik", "nazwa": "Czujnik TPMS " + str(cz.get("nazwa") or ""), "zakup": round(float(cz["netto"]) * (1 + vat / 100), 2),
                       "auto": auto, "cena": c_cz, "recznie": str(cz.get("id")) in over})
    else:
        cz = None
    il_op = max(0, min(40, int(body.get("il_op") if body.get("il_op") not in (None, "") else il))) if op else 0
    il_tp = max(0, min(40, int(body.get("il_tp") or 0)))
    typ = body.get("typ") if body.get("typ") in ("osobowy", "suv", "dostawczy") else "osobowy"
    montaz, depozyt = bool(body.get("montaz")), body.get("depozyt") or ""
    cennik = cfg["wymiana_suv"] if typ == "suv" else cfg["wymiana_dost"] if typ == "dostawczy" else cfg["wymiana_kolo"]
    fotos = body.get("fotos") if isinstance(body.get("fotos"), dict) else {}
    sr_ops = [(o, FG.sred_opony(o)) for o in ops]
    props, wymiany, ef = [], {}, []
    for i, f in enumerate(felgi):
        auto = cena_po_rabacie(f["cena"], rf)
        fe = dict(f, cena=over.get(str(f["id"]), auto), przed=f["cena"])
        zd = [u for u in (fotos.get(str(f["id"])) or []) if foto_ok(u)][:4]
        if zd:
            fe["foto"] = zd[0]
        ef.append({"id": f["id"], "k": "felga", "nr": i + 1, "nazwa": FG.nazwa_poz(f), "zakup": f.get("brutto_zak") or 0,
                   "auto": auto, "cena": fe["cena"], "recznie": str(f["id"]) in over})
        sr = FG.sred(f)
        kw = "R%s|%s" % (sr, typ)
        c0 = float(cennik.get(sr, 0) or 0)
        c_w = over_w.get(kw, cena_po_rabacie(c0, rw))
        if montaz and kw not in wymiany:
            wymiany[kw] = {"klucz": kw, "opis": "Montaż / wymiana R%s (%s)" % (sr, TYPY.get(typ, typ)), "cennik": c0,
                           "auto": cena_po_rabacie(c0, rw), "cena": c_w, "recznie": kw in over_w}
        poz, razem = FG.oferta(cfg, fe, il, op, il_op, cz, il_tp, montaz, typ, depozyt, c_cz, c_w)
        for x in poz:
            if x["k"] == "opona" and op:
                x.update(krotka=op["krotka"], opis_op=op["opis"])
        przed = {"felga": f["cena"], "opona": sell_price(cfg, float(op["netto"])) if op else 0,
                 "czujnik": cena_czujnika(cfg, float(cz["netto"])) if cz else 0, "montaz": c0}
        proc = {"felga": None if str(f["id"]) in over else rf, "opona": None if op and str(op.get("id")) in over else ro,
                "czujnik": None, "montaz": None if kw in over_w else rw}
        for x in poz:   # cena przed rabatem / ręczną obniżką – do PDF (kolumna „Rabat”, 2026-11-27)
            x["przed"] = max(float(x["c"]), float(przed.get(x["k"]) or 0))
            if x["przed"] > x["c"] and proc.get(x["k"]):
                x["rab_proc"] = float(proc[x["k"]])   # rabat wpisany w ofercie (bez skutków zaokrąglenia ceny)
        blad = ostrz = ""
        for o, sr_op in sr_ops:
            if sr_op and sr and sr != sr_op:
                t = 'Felga %d ma %s", opony%s są R%s – nie pasują. Usuń tę felgę albo zmień opony.' % (i + 1, sr, (" %d" % o["nr"]) if len(ops) > 1 else "", sr_op)
                if cfg["felgi_srednica"] == "ostrzez":
                    ostrz = ostrz or t
                else:
                    blad = blad or t
        warianty = []   # ta felga z każdą oponą (macierz) – cena całego kompletu
        zak = {"felga": float(f.get("netto") or 0), "czujnik": float(cz["netto"]) if cz else 0}
        for o in ops:
            pz, rz = FG.oferta(cfg, fe, il, o, il_op, cz, il_tp, montaz, typ, depozyt, c_cz, c_w) if o is not op else (poz, razem)
            warianty.append({"op": o["nr"], "razem": rz, "pozycje": pz, "marza": marza_pozycji(pz, dict(zak, opona=float(o["netto"])), vat)})
        props.append({"nr": i + 1, "felga": fe, "fotos": zd, "pozycje": poz, "razem": razem, "blad": blad, "ostrz": ostrz, "warianty": warianty,
                      "marza": marza_pozycji(poz, dict(zak, opona=float(op["netto"]) if op else 0), vat)})
    return {"props": props, "edycja": ef + edycja, "wymiany": list(wymiany.values()), "opona": op, "opony": ops, "czujnik": cz, "il": il,
            "il_op": il_op, "il_tp": il_tp, "montaz": montaz, "typ": typ, "depozyt": depozyt, "vat": vat, "marza": m,
            "rabat": {"f": rf, "o": ro, "m": rw}}


def felga_krotko(f):
    """„MAK STURM 9X20 5X112 ET35/66.6 CZARNY/POLER” -> „MAK STURM 9X20 CZARNY/POLER” (bez rozstawu, ET i otworu)."""
    n = re.sub(r"\b\d{1,2}[Xx]\d{3}(\.\d+)?\b|\bET\s?-?\d+(\.\d+)?(/\d+(\.\d+)?)?\b|\b\d{2,3}\.\d\b(?![Xx])|\bFELGA\b|\bOBR[EĘ]CZ\b", " ", str(f.get("nazwa") or ""))
    return re.sub(r"\s+", " ", n).strip() or str(f.get("nazwa") or "")


def felgi_zapisz_hist(body, w):
    """Oferta felg w Historii ofert (ten sam wpis przy każdym przeliczeniu – po oid), ze znaczkiem „felgi”."""
    if not HIST or not body.get("oid"):
        return
    oid = safe_oid(body.get("oid"))
    op = w["opona"]
    warianty = [{"wariant": "Felgi – propozycja %d" % p["nr"], "modele": [p["felga"]["nazwa"]] + [o["nazwa"] for o in w["opony"]],
                 "razem": p["razem"]} for p in w["props"]]
    czysc = lambda x: {k: x[k] for k in ("id", "nazwa", "kod", "netto", "rozmiar")} if x else None   # tylko dane z xPartner
    num = lambda d: {str(k): v for k, v in (d or {}).items() if isinstance(v, (int, float))} if isinstance(d, dict) else {}
    rab = body.get("rabat") if isinstance(body.get("rabat"), dict) else {}
    rec = dict(felgi=[p["felga"]["id"] for p in w["props"]], ilosc=w["il"], opona=czysc(op), opony=[czysc(o) for o in w["opony"]], il_op=w["il_op"], czujnik=czysc(w["czujnik"]),
               il_tp=w["il_tp"], montaz=w["montaz"], typ=w["typ"], depozyt=w["depozyt"] if w["depozyt"] in ("opony", "kola") else "",
               ceny=num(body.get("ceny")), ceny_wym=num(body.get("ceny_wym")), auto_pdf=bool(body.get("auto_pdf")),
               auto=body.get("auto") if isinstance(body.get("auto"), dict) and len(json.dumps(body.get("auto"))) < 20000 else None,
               rabat={k: str(rab.get(k) or "")[:6] for k in ("f", "o", "m")}, typ_oferty="felgi", oid=oid, data=datetime.datetime.now().strftime("%d.%m.%Y %H:%M"),
               klient=body.get("klient") or "", oddzial=body.get("oddzial") or "", pojazdy=[], warianty=warianty, uwagi_kl=uwagi_klienta(body),
               felgi_dane=[{k: p["felga"].get(k) for k in ("id", "nazwa", "szer", "sred", "pcd", "et", "otwor", "rodzaj", "producent",
                                                             "model", "kod", "stan", "brutto_zak", "cena", "demo")} for p in w["props"]])
    # skrócony opis do Historii ofert: felgi A/B/C × opony 1/2/3 z cenami kompletów (2026-12-02)
    rec["macierz"] = {"felgi": [felga_krotko(p["felga"]) for p in w["props"]],
                      "opony": [(o.get("krotka") or o.get("nazwa") or "") + (" " + o["rozmiar"] if o.get("rozmiar") and o.get("krotka") else "") for o in w["opony"]],
                      "ceny": [[x["razem"] for x in p["warianty"]] or [p["razem"]] for p in w["props"]]}
    hay = ("felgi " + rec["klient"] + " " + " ".join(m_ for x in warianty for m_ in x["modele"])).lower()
    HIST.save(oid, rec["klient"], rec, hay, owner=str(body.get("owner") or "").lower())


AUTO_PAMIEC = {}   # (metoda, parametry) -> (czas, wynik) – mniej zapytań do wheel-size (darmowy plan: 300 dziennie)
AUTO_BLAD = [0.0, ""]   # ostatni błąd serwera doboru (czas, treść) – przez 5 min bez ponawiania


def _ws(m, par):
    """Zapytanie wheel-size z pamięcią 12 h (darmowy plan: 300 zapytań dziennie)."""
    ws = KONTO.get("ws")
    if not ws:
        raise ApiError("Dobór po aucie nie jest jeszcze dostępny – zaloguj się ponownie.")
    klucz = json.dumps(["surowe", m, par], sort_keys=True)
    t, wynik = AUTO_PAMIEC.get(klucz, (0, None))
    if wynik is None or time.time() - t > 12 * 3600:
        if time.time() - AUTO_BLAD[0] < 300:   # serwer niedawno nie odpowiedział / limit – nie czekamy przy każdym szukaniu
            raise ApiError(AUTO_BLAD[1])
        try:
            wynik = ws(m, par)
        except ApiError as e:
            AUTO_BLAD[:] = [time.time(), str(e)]
            raise
        if len(AUTO_PAMIEC) > 500:
            AUTO_PAMIEC.clear()
        if isinstance(wynik, dict) and isinstance(wynik.get("_licznik"), dict):
            KONTO["ws_licznik"] = wynik["_licznik"]   # ile zapytań dziś zużyto (cała firma) – ostrzeżenie przy 80%
        AUTO_PAMIEC[klucz] = (time.time(), wynik)
    return wynik


def licznik_ws():
    """Ostrzeżenie dla pracownika, gdy dzienny limit doboru po aucie jest prawie wyczerpany (80%)."""
    lic = KONTO.get("ws_licznik") or {}
    try:
        suma, limit = int(lic.get("suma") or 0), int(lic.get("limit") or 0)
    except (TypeError, ValueError):
        return ""
    if limit and suma >= 0.8 * limit:
        return "Zostało mało zapytań doboru po aucie na dziś (%d z %d) – dobieraj po aucie tylko w razie potrzeby." % (suma, limit)
    return ""


def auto_z_tekstu(txt):
    """Szybkie polecenie felg z autem („audi a4 b9 2021 alu”, „vw golf 2019”): (auto, reszta polecenia) albo (None, txt).
    Potrzebna marka + model + rok albo generacja – wtedy wszystkie rozmiary kół auta z wheel-size."""
    from oferty import auto as AU
    if not KONTO.get("ws") or not modul("dobor") or not re.search(r"[a-ząćęłńóśźż]{2}", (txt or "").lower()):
        return None, txt
    from oferty import tpms as TP
    if not TP.marki_z_nazwy(txt) and not re.search(r"\b(mercedes|merc|alfa|skoda|land|range)\b", (txt or "").lower()):
        return None, txt   # bez marki auta w poleceniu – żadnych zapytań do wheel-size
    try:
        marki = AU.lista(_ws("makes", {}))
        mk, i = AU.znajdz_marke(txt, marki)
        if not mk:
            return None, txt
        md, sl_md = AU.znajdz_model(txt, i, AU.lista(_ws("models", {"make": mk})))
        if not md:
            return None, txt
        sl = AU.slowa(txt)
        r = AU.rok(txt)
        reszta = sl[:i] + sl[i + 1 + len(sl_md):]
        gen = ""
        if not r:
            gens = AU.lista(_ws("generations", {"make": mk, "model": md}))
            for w in reszta:
                kw = AU._k(w)
                g = next((x for x in gens if kw == AU._k(x["slug"]) or AU.pasuje_gen(w, x["name"])), None) if kw else None
                if g:
                    gen = g["slug"]
                    reszta = [x for x in reszta if x != w]
                    break
            if not gen:
                return None, txt
        else:
            reszta = [x for x in reszta if x != r]
        par = {"make": mk, "model": md, "year": r} if r else {"make": mk, "model": md, "generation": gen}
        nazwa = " ".join([next((x["name"] for x in marki if x["slug"] == mk), mk), " ".join(w.upper() if len(w) <= 3 else w.capitalize() for w in sl_md)])
        dane = _ws("by_model", par)
        a = AU.auto_wiele(dane, nazwa + (" (%s)" % r if r else ""), wskazowki=reszta if r else ())
        if a and r:   # słowo, które wybrało generację („7” w „golf 7 2013”), nie trafia do szukania felg
            uzyte = [w for w in reszta if any(AU.pasuje_gen(w, (x.get("generation") or {}).get("name"))
                                              for x in (dane or {}).get("data") or [] if isinstance(x, dict))]
            reszta = [w for w in reszta if w not in uzyte[:1]]
        return a, " ".join(reszta)
    except ApiError:
        return None, txt


def auto_route(cfg, body):
    """Dobór po aucie: marki → modele → lata → wersje → rozmiary (wheel-size przez funkcję serwera)."""
    from oferty import auto as AU
    m = body.get("m")
    pola = {"makes": (), "models": ("make",), "years": ("make", "model"), "modifications": ("make", "model", "year"),
            "by_model": ("make", "model", "modification")}
    if m not in pola:
        raise ApiError("Nieznana operacja doboru po aucie.")
    par = {}
    for k in pola[m]:
        v = str(body.get(k) or "").strip()
        if not re.match(r"^[A-Za-z0-9_.\-]{1,60}$", v):
            raise ApiError("Wybierz najpierw markę, model, rok i wersję.")
        par[k] = v
    klucz = json.dumps([m, par], sort_keys=True)
    t, wynik = AUTO_PAMIEC.get(klucz, (0, None))
    if wynik is None or time.time() - t > 12 * 3600:
        dane = _ws(m, par)
        if m == "by_model":
            wynik = AU.auto(dane, par["modification"])
            if not wynik:
                raise ApiError("Brak danych o kołach dla tej wersji auta.")
            wynik["kola_opony"] = [AU.rozmiar_opony(k["przod"]["opona"]) for k in wynik["kola"]]
        else:
            wynik = AU.wersje(dane) if m == "modifications" else AU.lista(dane)
        AUTO_PAMIEC[klucz] = (time.time(), wynik)
    return 200, dict({"lista": wynik} if m != "by_model" else {"auto": wynik}, ostrzezenie=licznik_ws())


def felgi_route(cfg, route, body):
    """Zakładka „Felgi”: wyszukiwanie w kopii pliku, oferta (1–3 felgi, same albo komplet), PDF propozycji i porównanie."""
    from oferty import felgi as FG
    kat = KONTO.get("katalog")
    m, vat = float(cfg["marza_felgi"]), float(cfg.get("vat_proc") or 23)
    if route == "/api/felgi":
        items = kat.felgi() if kat and hasattr(kat, "felgi") else None
        if items is None:
            raise ApiError("Kopia oferty xPartner jest teraz niedostępna – spróbuj za chwilę.")
        a_txt, tekst = auto_z_tekstu(body.get("q") or "")   # „audi a4 b9 2021 alu” = felgi dobrane do auta
        if a_txt and a_txt.get("pcd"):
            tekst = (tekst + " " + a_txt["pcd"]).strip()
        lista, q = FG.szukaj(items, tekst, m, vat, lambda n: cena_felgi(cfg, n))
        a = a_txt or (body.get("auto") if isinstance(body.get("auto"), dict) else None)
        if a:   # dobór po aucie: ocena każdej felgi (pasujące najpierw)
            from oferty import auto as AU
            lista = [dict(f) for f in lista]
            for f in lista:
                try:
                    f["ocena"], f["ocena_txt"] = AU.ocena(f, a, cfg["auto_et_ok"], cfg["auto_et_ostrz"])
                except (KeyError, TypeError, AttributeError, ValueError):   # dane auta z okna / Historii – niezaufane
                    f["ocena"], f["ocena_txt"] = "", ""
            kol = {"ok": 0, "zm": 1, "uw": 2, "nie": 3}
            lista.sort(key=lambda f: kol.get(f["ocena"], 2))
        FELGI_OSTATNIE.clear(); FELGI_OSTATNIE.update({f["id"]: f for f in lista})
        info = KONTO.get("katalog_info")
        wzor = ("cena oferty = zakup brutto + " + ", ".join(("powyżej" if p.get("do") in (None, "") else "do %g zł" % float(p["do"])) + ": %g zł" % float(p.get("kwota") or 0)
                                                          for p in cfg["felgi_progi"])) if cfg["felgi_tryb"] == "kwota" else "cena oferty = zakup netto + marża %g%% + VAT" % m
        if cfg.get("zaokr_felgi", 1) != 1:
            wzor += ", w górę do %d zł" % cfg["zaokr_felgi"]
        return 200, {"lista": lista, "q": q, "marza": m, "wzor": wzor, "zrodlo": info() if info else "", "auto": a_txt,
                     "ostrzezenie": licznik_ws() if a_txt else ""}
    try:
        w = felgi_licz(cfg, body)
    except (ValueError, TypeError, AttributeError):
        raise ApiError("Złe dane oferty felg – odśwież okno i spróbuj ponownie.")
    uwagi = []
    if body.get("zapisz") or route == "/api/felgi_pdf":   # do Historii dopiero PDF / WhatsApp / uwagi – nie samo kliknięcie felgi
        try:
            felgi_zapisz_hist(body, w)
        except Exception as e:
            uwagi.append("Nie zapisano oferty w historii: %s" % e)
    if route == "/api/felgi_oferta":
        return 200, {"propozycje": [dict({k: p[k] for k in ("nr", "pozycje", "razem", "blad", "ostrz", "marza")},
                                         warianty=[{"op": x["op"], "razem": x["razem"], "marza": x["marza"]} for x in p["warianty"]]) for p in w["props"]],
                     "opony": [{"nr": o["nr"], "id": o["id"], "nazwa": o["nazwa"], "cena": o["cena_brutto"], "krotka": o.get("krotka") or "",
                                "rozmiar": o.get("rozmiar") or "", "sezon": o.get("sezon") or ""} for o in w["opony"]],
                     "edycja": w["edycja"], "wymiany": w["wymiany"], "uwagi": uwagi}
    o, dane = oddzial_oferty(body)
    if not all((dane.get(k) or "").strip() for k in ("nazwa", "adres", "tel")):
        raise ApiError("Brak danych oddziału (nazwa, adres, telefon) – administrator uzupełnia je w Panelu: Ustawienia → Oddziały.")
    if len(w["opony"]) > 1:   # kilka opon = zawsze macierz felgi × opony (także przy jednej felgi)
        if not w["il_op"]:
            raise ApiError("Ilość opon jest 0 – wpisz ilość opon albo zostaw jedną oponę.")
        zle = [p["blad"] or p["ostrz"] for p in w["props"] if p["blad"] or p["ostrz"]]   # w macierzy każda opona musi pasować do każdej felgi
        if zle:
            raise ApiError(zle[0])
        h = uwagi_pdf(teksty_pdf(felgi_macierz_html(cfg, body, w, dane), dane, True), uwagi_klienta(body))
        return 200, {"html": strony_zdjec(cfg, body, h, w["props"], dane, ["FELGA " + "ABC"[i] for i in range(len(w["props"]))]), "oddzial": o}
    if body.get("porownanie"):
        if len(w["props"]) < 2:
            raise ApiError("Porównanie potrzebuje co najmniej 2 felg.")
        zle = [p["blad"] for p in w["props"] if p["blad"]]
        if zle:
            raise ApiError(zle[0])
        h = uwagi_pdf(teksty_pdf(felgi_porownanie_html(cfg, body, w, dane), dane, True), uwagi_klienta(body))
        return 200, {"html": strony_zdjec(cfg, body, h, w["props"], dane, ["PROPOZYCJA %d" % p["nr"] for p in w["props"]]), "oddzial": o}
    nr = max(0, min(len(w["props"]) - 1, int(body.get("nr") or 0)))
    p = w["props"][nr]
    if p["blad"]:
        raise ApiError(p["blad"])
    h = uwagi_pdf(teksty_pdf(felgi_pdf_html(cfg, body, p["felga"], p["pozycje"], p["razem"], dane, vat, p["fotos"]), dane), uwagi_klienta(body))
    return 200, {"html": strony_zdjec(cfg, body, h, [p], dane, ["FELGA"]), "oddzial": o}


FOTO_XP = re.compile(r"^https://xpartner\.net\.pl/descriptionFiles/images/\d+/[0-9A-Za-z]+\.(jpe?g|png|webp)$", re.I)
# zdjęcie felgi z bazy (zmniejszony JPEG, 2026-11-27) – wbudowane w stronę i PDF, bez logowania do xPartner
FOTO_DATA = re.compile(r"data:image/jpeg;base64,[A-Za-z0-9+/]{100,600000}={0,2}")


def foto_ok(u):
    return isinstance(u, str) and bool(FOTO_XP.fullmatch(u) or FOTO_DATA.fullmatch(u))
PDF_FELGI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdf_felgi.html")


def _ctx_oddzial(cfg, body, oddzial):
    import datetime
    teraz = datetime.datetime.now()
    oid = teraz.strftime("%Y%m%d_%H%M%S")
    return {"logo": body.get("logo") or "", "nr": "OF/%s/%s/%s-%s" % (oid[0:4], oid[4:6], oid[6:8], oid[9:13]),
            "data": teraz.strftime("%d.%m.%Y"), "wazna": (teraz + datetime.timedelta(days=int(cfg.get("waznosc_dni") or 7))).strftime("%d.%m.%Y"),
            "o_nazwa": oddzial.get("nazwa", ""), "o_adres": oddzial.get("adres", ""), "o_tel": oddzial.get("tel", ""),
            "o_www": oddzial.get("www", ""), "o_email": oddzial.get("email", ""),
            "o_kom": [{"t": t.strip()} for t in re.split(r"[,;]", oddzial.get("kom", "") or "") if t.strip()],
            "klient": (body.get("klient") or "").strip(), "kto": KONTO.get("kto") or "", "auto": auto_pdf(body)}


PDF_FELGI_ZDJ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdf_felgi_zdjecia.html")


def strony_zdjec(cfg, body, html, props, oddzial, etykiety):
    """Za ofertą felg: każda felga ze zdjęciem na osobnej stronie (duże zdjęcia z bazy + parametry i cena) – decyzja
    właściciela 2026-12-03, we wszystkich PDF felg; wyłączane polem „Dołącz strony ze zdjęciami felg” (zdjecia_strony=0)."""
    if str(body.get("zdjecia_strony", 1)) in ("0", "false", "False", ""):
        return html
    lista = []
    for p, lab in zip(props, etykiety):
        f, zd = p["felga"], [u for u in (p.get("fotos") or []) if foto_ok(u)][:2]
        if not zd and foto_ok(f.get("foto") or ""):
            zd = [f["foto"]]
        if not zd:
            continue
        lista.append({"lab": lab, "tytul": f["nazwa"], "zdj": [{"u": u} for u in zd],
                      "rozmiar": ('%s×%s"' % (f["szer"], f["sred"])) if f.get("szer") and f.get("sred") else (f.get("sred") or ""),
                      "et": f.get("et") or "", "pcd": f.get("pcd") or "", "otwor": f.get("otwor") or "", "cena": pl(f["cena"])})
    if not lista:
        return html
    m = re.search(r"<title>(.*?)</title>", html)
    ctx = _ctx_oddzial(cfg, body, oddzial)
    for i, x in enumerate(lista):
        x.update(logo=ctx["logo"], o_nazwa=ctx["o_nazwa"], o_tel=ctx["o_tel"], nr=m.group(1) if m else ctx["nr"], s=i + 2, wszystkich=len(lista) + 1)
    with open(PDF_FELGI_ZDJ, encoding="utf-8") as fh:
        frag = wypelnij(fh.read(), {"strony": lista})
    return html.replace("</body>", frag + "</body>", 1) if "</body>" in html else html + frag


PDF_FELGI_POR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdf_felgi_porownanie.html")


def auto_pdf(body):
    """„Dobrane do: …” na PDF felg – tylko gdy włączony przełącznik przy ofercie (decyzja właściciela 2026-11-27)."""
    a = body.get("auto") if isinstance(body.get("auto"), dict) else {}
    return str(a.get("nazwa") or "").strip()[:160] if body.get("auto_pdf") else ""


USLUGI_K = ("tpms", "montaz", "przech")   # usługi – na PDF felg razem w jednym wierszu, szczegóły w kafelkach na górze


def _kafelki(poz, bez_opony=True):
    """Wspólne elementy kompletu jako kafelki na górze PDF felg („W cenie kompletu”, 2026-12-01)."""
    out = []
    for x in poz:
        if x["k"] == "felga" or (bez_opony and x["k"] == "opona"):
            continue
        sz = "%d %s" % (x["q"], "kpl." if x["k"] == "przech" else "szt.")
        przed = float(x.get("przed") or x["c"])
        # cena każdej usługi widoczna (2026-12-01): „4 × 20,00 zł = 80,00 zł”, przy rabacie cena przed przekreślona
        cena = {"q": x["q"] if x["q"] > 1 else "", "c": pl(x["c"]), "przed": pl(przed) if przed > x["c"] + 0.005 else "", "w": pl(x["w"])}
        if x["k"] == "opona":
            out.append(dict(cena, e="Opony" + ((" · " + x["opis_op"]) if x.get("opis_op") else ""), t=x.get("krotka") or bez_demo(re.sub(r"^Opona\s+", "", x["nazwa"])), il=sz))
        elif x["k"] == "czujnik":
            out.append(dict(cena, e="Czujniki TPMS", t=re.sub(r"^Czujnik ciśnienia TPMS\s+", "", x["nazwa"]), il=sz))
        elif x["k"] == "tpms":
            out.append(dict(cena, e="TPMS", t="Obsługa czujników", il=sz))
        elif x["k"] == "montaz":
            out.append(dict(cena, e="Montaż", t=x["nazwa"].replace("Montaż / wymiana kół", "Wymiana kół").replace("(", "").replace(")", ""), il=sz))
        elif x["k"] == "przech":
            out.append(dict(cena, e="Przechowalnia", t="Koła z felgami" if "kół" in x["nazwa"] else "Opony", il="1 sezon"))
        else:
            out.append(dict(cena, e="", t=x["nazwa"], il=sz))
    return out


def _grupy(poz):
    """Kalkulacja PDF felg w 2–4 wierszach: Felgi, Opony, (Czujniki), Usługi – zamiast listy każdej usługi (2026-12-01)."""
    rows, usl = [], [x for x in poz if x["k"] in USLUGI_K]
    for x in poz:
        if x["k"] in USLUGI_K:
            continue
        przed = float(x.get("przed") or x["c"])
        rows.append({"nazwa": {"felga": "Felgi", "opona": "Opony", "czujnik": "Czujniki TPMS"}.get(x["k"], x["nazwa"]),
                     "opis": (x.get("krotka") + ((" · " + x["opis_op"]) if x.get("opis_op") else "")) if x.get("krotka") else
                             bez_demo(re.sub(r"^(Opona|Czujnik ciśnienia TPMS)\s+", "", x["nazwa"])) if x["k"] in ("opona", "czujnik") else "",
                     "ilosc": "%d szt." % x["q"], "cena": pl(przed), "cena_po": pl(x["c"]), "rab": _proc_txt(przed, x["c"], x.get("rab_proc")),
                     "wartosc": pl(x["w"]), "w": x["w"], "k": x["k"]})
    if usl:
        przed = round(sum(float(x.get("przed") or x["c"]) * x["q"] for x in usl), 2)
        w = round(sum(x["w"] for x in usl), 2)
        procs = {x.get("rab_proc") if float(x.get("przed") or x["c"]) > x["c"] else None for x in usl}
        wspolny = procs.pop() if len(procs) == 1 else None   # rabat tylko na część usług – procent liczony z kwot (recenzja 1.2.35)
        rows.append({"nazwa": "Usługi", "opis": ", ".join(k["t"] for k in _kafelki(usl)), "ilosc": "", "cena": pl(przed), "cena_po": pl(w),
                     "rab": _proc_txt(przed, w, wspolny), "wartosc": pl(w), "w": w, "k": "uslugi"})
    return rows


PDF_FELGI_MAC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdf_felgi_macierz.html")


def felgi_macierz_html(cfg, body, w, oddzial):
    """PDF „macierz”: kolumny = felgi (1–3), wiersze = opony (2–3), w kratce cena całego kompletu; klient podaje numer
    kratki, np. „B2” (decyzja właściciela 2026-12-01)."""
    vat = w["vat"]
    litery = "ABC"
    netto = lambda x: pl(round(x / (1 + vat / 100), 2))
    p0 = w["props"][0]
    wsp = _kafelki(p0["pozycje"])
    usl = round(sum(x["w"] for x in p0["pozycje"] if x["k"] not in ("felga", "opona")), 2)
    usl_przed = round(sum(float(x.get("przed") or x["c"]) * x["q"] for x in p0["pozycje"] if x["k"] not in ("felga", "opona")), 2)
    felgi = []
    for i, p in enumerate(w["props"]):
        f = p["felga"]
        przed = f.get("przed") if f.get("przed") and f["przed"] > f["cena"] else None
        felgi.append({"l": litery[i], "tytul": f["nazwa"], "foto": f.get("foto") or "",
                      "rozmiar": ('%s×%s"' % (f["szer"], f["sred"])) if f.get("szer") and f.get("sred") else (f.get("sred") or ""),
                      "pcd": f.get("pcd") or "", "et": f.get("et") or "", "otwor": f.get("otwor") or "", "xp_id": str(f["id"]), "kod": f.get("kod") or "",
                      "cena_szt": pl(f["cena"]), "przed": pl(przed) if przed else "", "rab": _proc_txt(przed, f["cena"], p["pozycje"][0].get("rab_proc")) if przed else ""})
    najm = min(x["razem"] for p in w["props"] for x in p["warianty"])
    wiersze = []
    for j, o in enumerate(w["opony"]):
        przed = o.get("przed") if o.get("przed") and o["przed"] > o["cena_brutto"] else None
        et = [{"n": n, "w": v} for n, v in (("Opory", o.get("opory")), ("Mokra", o.get("mokra")),
                                             ("Hałas", ("%d dB" % o["halas"]) if o.get("halas") else "")) if v]
        nazwa = o.get("krotka") or bez_demo(o["nazwa"])
        komorki = []
        for i, p in enumerate(w["props"]):
            rz = p["warianty"][j]["razem"]
            komorki.append({"nr": "%s%d" % (litery[i], j + 1), "co": "felga %s + opona %d" % (litery[i], j + 1), "brutto": pl(rz), "netto": netto(rz),
                            "min": rz == najm and len(w["props"]) * len(w["opony"]) > 1})
        wiersze.append({"nr": j + 1, "nazwa": nazwa, "opis": o.get("opis") or "", "sezon": (o.get("sezon") or "").upper(), "rozmiar": o.get("rozmiar") or "",
                        "et": et, "ma_et": bool(et), "cena_szt": pl(o["cena_brutto"]), "przed": pl(przed) if przed else "", "komorki": komorki})
    ile = len(felgi) * len(wiersze)
    ctx = dict(_ctx_oddzial(cfg, body, oddzial), felgi=felgi, wiersze=wiersze, wsp=wsp, ma_wsp=bool(wsp), usl=pl(usl) if usl else "",
               usl_przed=pl(usl_przed) if usl_przed > usl + 0.005 else "", il_txt="%d %s" % (w["il"], "koło" if w["il"] == 1 else "koła" if 2 <= w["il"] % 10 <= 4 and not 12 <= w["il"] % 100 <= 14 else "kół"),
               vat_txt=("%g" % vat).replace(".", ","),
               usl_e="Razem usługi" if not any(x["k"] == "czujnik" for x in p0["pozycje"]) else "Razem usługi i czujniki",
               ile=ile, kol=len(felgi), il=w["il"],
               ile_txt="%d %s × %d opony = %d %s" % (len(felgi), "felga" if len(felgi) == 1 else "felgi", len(wiersze), ile, "komplety" if ile < 5 else "kompletów"),
               vat_proc=("%g" % vat).replace(".", ","))
    with open(PDF_FELGI_MAC, encoding="utf-8") as fh:
        return wypelnij(fh.read(), ctx)


def felgi_porownanie_html(cfg, body, w, oddzial):
    """PDF „porównanie”: wybrane felgi obok siebie na jednej stronie, wspólne elementy kompletu raz na górze;
    każda kolumna ma pełną cenę kompletu (decyzja właściciela 2026-11-26)."""
    vat = w["vat"]
    kol = []
    wsp = _kafelki(w["props"][0]["pozycje"], bez_opony=False)
    for p in w["props"]:
        f = p["felga"]
        kol.append({"nr": p["nr"], "tytul": f["nazwa"], "foto": f.get("foto") or "", "producent": f.get("producent") or "",
                    "model": f.get("model") or "", "rozmiar": ('%s x %s"' % (f["szer"], f["sred"])) if f.get("szer") and f.get("sred") else (f.get("sred") or ""),
                    "pcd": f.get("pcd") or "", "et": f.get("et") or "", "otwor": f.get("otwor") or "", "xp_id": str(f["id"]), "kod": f.get("kod") or "",
                    "linie": [{"t": g["nazwa"] + ((" " + g["ilosc"]) if g["ilosc"] else "") + ((" (rabat %s)" % g["rab"]) if g["rab"] else ""),
                               "w": g["wartosc"]} for g in _grupy(p["pozycje"])],
                    "cena_szt": pl(f["cena"]), "brutto": pl(p["razem"]), "netto": pl(round(p["razem"] / (1 + vat / 100), 2))})
    ctx = dict(_ctx_oddzial(cfg, body, oddzial), kolumny=kol, wsp=wsp, ma_wsp=bool(wsp), ile=len(kol), komplet=bool(w["opona"]),
               tytul_h="Koła kompletne" if w["opona"] else "Felgi", vat_proc=("%g" % vat).replace(".", ","))
    with open(PDF_FELGI_POR, encoding="utf-8") as fh:
        return wypelnij(fh.read(), ctx)


def bez_demo(n):
    """Nazwa opony na PDF dla klienta – bez słowa „DEMO” (decyzja właściciela 2026-11-27)."""
    return re.sub(r"\s{2,}", " ", re.sub(r"(?i)\s*\bDEMO\b", "", n or "")).strip()


def _proc_txt(przed, po, proc=None):
    if przed <= po:
        return ""
    return ("%g" % (proc if proc else round((1 - po / przed) * 100, 1))).replace(".", ",") + "%"


def felgi_pdf_html(cfg, body, f, poz, razem, oddzial, vat, fotos=None):
    """PDF oferty na felgi – układ jak oferta opon: duże zdjęcie felgi (+ miniatury), parametry, ceny, kalkulacja."""
    import datetime
    teraz = datetime.datetime.now()
    oid = teraz.strftime("%Y%m%d_%H%M%S")
    fotki = [u for u in (fotos if fotos is not None else (body.get("fotos") or [])) if foto_ok(u)]
    glowne = f.get("foto") if foto_ok(f.get("foto")) else (fotki[0] if fotki else "")
    netto = round(razem / (1 + vat / 100), 2)
    rodz = {"aluminiowa": "FELGA ALUMINIOWA", "stalowa": "FELGA STALOWA"}.get(f.get("rodzaj"), "FELGA")
    komplet = len(poz) > 1
    ctx = {
        "logo": body.get("logo") or "", "nr": "OF/%s/%s/%s-%s" % (oid[0:4], oid[4:6], oid[6:8], oid[9:13]),
        "data": teraz.strftime("%d.%m.%Y"), "wazna": (teraz + datetime.timedelta(days=int(cfg.get("waznosc_dni") or 7))).strftime("%d.%m.%Y"),
        "o_nazwa": oddzial.get("nazwa", ""), "o_adres": oddzial.get("adres", ""), "o_tel": oddzial.get("tel", ""),
        "o_www": oddzial.get("www", ""), "o_email": oddzial.get("email", ""),
        "o_kom": [{"t": t.strip()} for t in re.split(r"[,;]", oddzial.get("kom", "") or "") if t.strip()],
        "klient": (body.get("klient") or "").strip(), "kto": KONTO.get("kto") or "", "auto": auto_pdf(body),
        "tag": rodz + (" · " + (f.get("przeznaczenie") or "").upper() if f.get("przeznaczenie") else "") + (" · DEMO" if f.get("demo") else "") + (" · KOMPLET" if komplet else ""),
        "tytul": f["nazwa"], "producent": f.get("producent") or "", "model": f.get("model") or "",
        "rozmiar": ('%s x %s"' % (f["szer"], f["sred"])) if f.get("szer") and f.get("sred") else (f.get("sred") or ""),
        "pcd": f.get("pcd") or "", "et": f.get("et") or "", "otwor": f.get("otwor") or "", "xp_id": str(f["id"]), "kod": f.get("kod") or "",
        "foto": glowne, "lista": [{"u": u} for u in fotki if u != glowne][:3],
        "cena_szt": pl(f["cena"]), "cena_szt_netto": pl(round(f["cena"] / (1 + vat / 100), 2)), "komplet": komplet,
        "pozycje": _grupy(poz), "wsp": _kafelki(poz, bez_opony=False), "ma_wsp": len(poz) > 1,
        "netto": pl(netto), "vat": pl(round(razem - netto, 2)), "vat_proc": ("%g" % vat).replace(".", ","), "brutto": pl(razem),
    }
    osz = round(sum((float(x.get("przed") or x["c"]) - x["c"]) * x["q"] for x in poz), 2)
    ctx.update(rabaty=osz >= 0.01, oszczednosc=pl(osz), dlugi=len(ctx["pozycje"]) + bool(ctx["wsp"]) + (osz >= 0.01) + bool(ctx["auto"]) + bool(ctx["klient"]) >= 5)
    if f.get("przed") and f["przed"] > f["cena"]:
        ctx.update(cena_szt_przed=pl(f["przed"]), rabat_szt=_proc_txt(f["przed"], f["cena"], poz[0].get("rab_proc")))
    with open(PDF_FELGI, encoding="utf-8") as fh:
        return wypelnij(fh.read(), ctx)


def oddzial_oferty(req):
    """Oddział do PDF: tylko z przypisanych do konta (KONTO['oddzialy']); przy kilku – wybrany w ofercie."""
    moje = KONTO.get("oddzialy") or []
    dane = KONTO.get("oddzialy_dane") or {}
    if not moje:
        raise ValueError("Twoje konto nie ma przypisanego oddziału – poproś administratora (UŻYTKOWNICY → konto → oddziały).")
    o = req.get("oddzial") if req.get("oddzial") in moje else moje[0]
    return o, dict(dane.get(o) or {}, nazwa=(dane.get(o) or {}).get("nazwa") or o)


def opis_pol(items):
    """Do testu połączenia: co xPartner podaje przy produkcie (zdjęcie, EAN, etykieta UE)."""
    if not items:
        return ""
    p = items[0]
    et = [k for k in ("Opory toczenia", "Przyczepność na mokrej nawierzchni", "Poziom hałasu", "Hałas") if p["attrs"].get(k)]
    return ("\nZdjęcie opony: %s · EAN: %s · etykieta UE: %s\nPola produktu: %s\nCechy: %s" % (
        "TAK" if p.get("foto") else "brak", "TAK" if p.get("ean") else "brak", ", ".join(et) or "brak",
        ", ".join(p.get("pola") or []), ", ".join(sorted(p["attrs"]))))

def modul(nazwa):
    """Części okna ofert włączane osobno w UŻYTKOWNICY (2026-11-27): „felgi” (+ dobór po aucie), „tpms”.
    Bez danych o koncie (testy, stare wersje okna) – dostępne jak dotąd."""
    return bool(KONTO.get(nazwa, True))   # także administrator – wg kratek (2026-12-19)


def moze_zamawiac():
    return bool(KONTO.get("zamawianie", KONTO.get("admin")))


ZAMAWIAM = threading.Lock()   # jedno zamówienie naraz – drugi klik nie wyśle drugiego zamówienia


def koszyk_route(route, body, cfg):
    from oferty import koszyk as K
    if not moze_zamawiac():
        return 403, {"error": "Brak uprawnienia „Zamawianie w xPartner” – poproś administratora (UŻYTKOWNICY → Moduły)."}
    try:
        odk = (body or {}).get("oddzial") or ""   # oddział koszyka = oddział oferty, z której dodano pozycje (2026-12-18)
        moje = KONTO.get("oddzialy") or []
        if odk and moje and odk not in moje:   # także konto z jednym oddziałem: nigdy cudzy oddział na własnym koncie xPartner (2026-12-28)
            return 403, {"error": "Koszyk jest dla oddziału „%s”, a Twoje konto go nie ma – wyczyść koszyk i dodaj pozycje jeszcze raz." % odk}
        if len(moje) == 1:
            odk = moje[0]
        if len(moje) > 1 and odk not in moje:
            return 400, {"error": "Koszyk nie ma oddziału – dodaj pozycje z oferty z wybranym oddziałem."}
        if route == "/api/koszyk/adresy":
            return 200, {"adresy": K.adresy(cfg, [odk] if odk else (KONTO.get("oddzialy_konta") or KONTO.get("oddzialy") or []))}
        if route == "/api/koszyk/odswiez":
            return 200, {"pozycje": K.odswiez(cfg, body.get("pozycje") or [], get_product), "czas": time.strftime("%H:%M")}
        if route == "/api/koszyk/zamow":
            if not ZAMAWIAM.acquire(blocking=False):
                return 409, {"error": "Zamówienie jest właśnie wysyłane – poczekaj na wynik."}
            try:
                K.order_xml(body, cfg["koszyk_max_szt"])   # sprawdzenie całego koszyka (adres, ilości 1–MAX_SZT, uwagi) przed wysłaniem czegokolwiek
                if not body.get("nowy_adres"):   # adres z listy musi być adresem oddziału koszyka na jego koncie (2026-12-18)
                    d = body.get("adres") if isinstance(body.get("adres"), dict) else body
                    para = (int(d.get("recipientId") or 0), int(d.get("deliveryPlaceId") or 0))
                    if para not in {(a["recipientId"], a["deliveryPlaceId"]) for a in K.adresy(cfg, [odk] if odk else (KONTO.get("oddzialy_konta") or KONTO.get("oddzialy") or []))}:
                        return 409, {"error": "Wybrany adres dostawy nie jest adresem oddziału %s – wybierz adres ponownie." % (odk or "Twojego")}
                spr = [p for p in K.odswiez(cfg, body.get("pozycje") or [], get_product) if not p["ok"]]
                if spr:   # zalecenie xPartner: stany sprawdzone tuż przed zamówieniem
                    return 409, {"error": "Zmieniły się stany w xPartner – popraw koszyk.", "pozycje_zle": spr}
                czesci = K.czesci(body.get("pozycje"))   # po maks. 50 szt. jednej opony (jak na stronie xPartner)
                zam, uwagi = [], []
                for i, cz in enumerate(czesci):
                    # wpis w Dzienniku zmian robi serwer (numery zamówień + te szczegóły) – nie da się go podrobić z programu
                    szczegoly = {"dostawa": body.get("adres_opis") or "", "oferta": str(body.get("oid") or "")[:40]}
                    if len(czesci) > 1:
                        szczegoly["czesc"] = "%d/%d" % (i + 1, len(czesci))
                    try:
                        z, u = K.czytaj_wynik(K.wyslij(cfg, K.order_xml(dict(body, pozycje=cz), cfg["koszyk_max_szt"]), dziennik=szczegoly))
                    except Exception as e:
                        if not zam:
                            raise
                        # część zamówień już powstała – pokazujemy numery i to, czego nie wysłano (reszta zostaje w koszyku)
                        reszta = {}
                        for c in czesci[i:]:
                            for p in c:
                                reszta[p["id"]] = reszta.get(p["id"], 0) + p["ilosc"]
                        blad = str(e) if e.__class__.__name__ == "Blad" else "Brak odpowiedzi xPartner (%s)" % e.__class__.__name__
                        return 200, {"zamowienia": zam, "uwagi": uwagi, "czesci": len(czesci), "wyslane_czesci": i,
                                     "niewyslane": [{"id": k, "ilosc": v} for k, v in reszta.items()],
                                     "blad_czesci": "Część %d z %d: %s" % (i + 1, len(czesci), blad)}
                    zam += z
                    uwagi += u
            finally:
                ZAMAWIAM.release()
            return 200, {"zamowienia": zam, "uwagi": uwagi, "czesci": len(czesci)}
    except K.Blad as e:
        return 400, {"error": str(e)}
    except Exception as e:   # błąd xPartner (zamowienia.Blad) – bez treści innych błędów (adres z loginem)
        return 502, {"error": str(e) if e.__class__.__name__ == "Blad" else "Brak odpowiedzi xPartner (%s)" % e.__class__.__name__}
    return 404, {"error": "Nieznane polecenie"}


def handle(path, body=None, open_path=None):
    """Polecenie strony -> (kod, odpowiedź). open_path(ścieżka) otwiera plik/folder w Windows."""
    u = urllib.parse.urlparse(path)
    qs = urllib.parse.parse_qs(u.query)
    route = u.path
    od = (body or {}).get("oddzial") if isinstance(body, dict) else None
    od = od or (qs.get("oddzial") or [""])[0]
    _AKT.oddzial = None
    if od and od in (KONTO.get("oddzialy") or []) and (route in ODD_WYM or route == "/api/cfg"):   # oddział wybrany w ofercie (nie w Zamówieniach) – od niego zależą ceny wspólne (2026-12-18)
        KONTO["oddzial_akt"] = _AKT.oddzial = od
    if (route in ODD_WYM and isinstance(body, dict) and len(KONTO.get("oddzialy") or []) > 1
            and body.get("oddzial") not in KONTO["oddzialy"]):   # kilka oddziałów: oferta tylko z wybranym oddziałem (recenzja 1.2.59)
        return 400, {"error": "Najpierw wybierz oddział tej oferty – pasek na górze okna."}
    cfg = load_cfg()
    # konto xPartner tego zapytania (2026-12-18): oddział z zapytania (oferta / koszyk / zamówienia), w cfg na czas zapytania
    cfg["oddzial_xp"] = od if od in (KONTO.get("oddzialy") or []) else ""
    ucz_marki(cfg)
    if body and route in ("/api/offer", "/api/pdf", "/api/felgi_oferta", "/api/felgi_pdf") and not modul("ceny"):
        # bez uprawnienia „Oferty – własne ceny i rabaty”: tylko ceny wyliczone (2026-11-27)
        body = dict(body, ceny={}, ceny_wym={}, rabat={} if route.startswith("/api/felgi") else 0, rabat_wym=0, marza=None)
    try:
        if route.startswith("/api/koszyk/"):
            return koszyk_route(route, body or {}, cfg)
        if body is None:
            if route == "/api/cfg":
                c = dict(cfg)
                c["login"] = "tak" if cfg.get("login") else ""
                c["marki_xp"] = MARKI_STALE
                c["password"] = ""
                c["oddzialy"], c["oddzialy_dane"], c["admin"] = KONTO.get("oddzialy") or [], KONTO.get("oddzialy_dane") or {}, bool(KONTO.get("admin"))
                c["me"] = (getattr(HIST, "me", "") or "").lower()   # koszyk osobno dla każdego konta (2026-12-28)
                c["zamowienia"] = bool(KONTO.get("zamowienia", KONTO.get("admin")))
                c["oferty_pow"] = bool(KONTO.get("oddzialy"))   # „Powiadom serwis” (2026-12-19) – wpis w bazie przez okno programu
                c["zamawianie"] = moze_zamawiac()
                c["mod_felgi"], c["mod_tpms"], c["mod_ceny"], c["mod_dobor"] = modul("felgi"), modul("tpms"), modul("ceny"), modul("dobor")
                c["ceny_oddzial"] = oddzial_cen() or ""
                c["ceny_edycja"] = bool(not c["ceny_oddzial"] or KONTO.get("admin"))
                c["ceny_brak"] = bool(c["ceny_oddzial"] and not (KONTO.get("ceny_oddz") or {}).get(c["ceny_oddzial"]))   # jeszcze nieustawione
                return 200, c
            if route in ("/api/zamowienia", "/api/zamkniete", "/api/faktury", "/api/faktura"):
                if not KONTO.get("zamowienia", KONTO.get("admin")):
                    return 403, {"error": "Brak dostępu do zamówień – poproś administratora (UŻYTKOWNICY → moduł Zamówienia)."}
                from oferty import zamowienia
                return zamowienia.handle(route, {k: v[0] for k, v in qs.items()}, cfg, bool(KONTO.get("admin")), KONTO.get("oddzialy") or [])
            if route == "/api/history":
                if qs.get("id"):
                    r = HIST.get_id(qs["id"][0]) if HIST else None
                    return (200, r) if r else (404, {"error": "Brak oferty"})
                return 200, {"lista": list_hist(qs.get("q", [""])[0]), "admin": bool(getattr(HIST, "admin", False)),
                             "me": (getattr(HIST, "me", "") or "").lower()}
            if route == "/api/open":
                os.makedirs(OUT_DIR, exist_ok=True)
                if open_path:
                    open_path(OUT_DIR)
                return 200, {"ok": True}
            return 404, {"error": "404"}
        if route == "/api/cfg":
            o = oddzial_cen()
            for k in DEFAULT_CFG:
                if k in body and not (o and k in CENY_WSPOLNE):   # marża wspólna – nie w ustawieniach osobistych
                    cfg[k] = body[k]
            if o and any(k in body for k in CENY_WSPOLNE):
                nowe = dict(((KONTO.get("ceny_oddz") or {}).get(o) or {}),   # zapis częściowy nie kasuje pozostałych cen oddziału
                            **{k: body[k] for k in CENY_WSPOLNE if k in body})
                if KONTO.get("admin") and KONTO.get("zapisz_ceny"):   # pracownik: pola zablokowane, wartości pomijamy
                    KONTO["zapisz_ceny"](o, nowe)
            save_cfg(cfg)
            return 200, {"ok": True}
        if route == "/api/test":
            count, items = api_call(cfg, productName="205/55 R16", resultsPerPage=1)
            return 200, {"ok": True, "msg": "Połączono z xPartner. Przykładowe zapytanie zwróciło %d produktów." % count + opis_pol(items)}
        if route == "/api/pdf":
            if not OSTATNIA.get("rows"):
                return 400, {"error": "Najpierw wygeneruj ofertę."}
            wiersze = z_fotami(OSTATNIA["rows"], body.get("fotos_opon"))
            # id – jedna opona; ids – kilka opon w jednym pliku (strona na oponę)
            ids = [int(x) for x in (body.get("ids") or [body.get("id") or 0])][:30]
            for pid in ids:
                if pid not in CECHY and KONTO.get("katalog_cechy"):
                    try:
                        zapamietaj_cechy({"id": pid, "attrs": KONTO["katalog_cechy"](pid) or {}})
                    except Exception:
                        pass
            o, dane = oddzial_oferty({"oddzial": body.get("oddzial") or OSTATNIA["req"].get("oddzial")})
            if body.get("porownanie"):
                return 200, {"html": uwagi_pdf(teksty_pdf(porownanie_html(cfg, OSTATNIA["req"], wiersze, ids, dane, KONTO.get("kto") or "", body.get("logo") or ""), dane, True),
                                               uwagi_klienta(body, OSTATNIA["req"])),
                             "oddzial": o, "stron": 1}
            strony = [pdf_html(cfg, OSTATNIA["req"], wiersze, pid, dane, KONTO.get("kto") or "", body.get("logo") or "") for pid in ids]
            return 200, {"html": uwagi_pdf(teksty_pdf(polacz_strony(strony), dane), uwagi_klienta(body, OSTATNIA["req"])), "oddzial": o, "stron": len(strony)}
        if route == "/api/status":
            st = body.get("status")
            if st not in STATUSY_OFERT or not HIST or not hasattr(HIST, "status"):
                return 400, {"error": "Zły status"}
            try:
                HIST.status(safe_oid(body.get("oid")), st, owner=str(body.get("owner") or "").lower())
            except Exception:
                return 500, {"error": "Nie udało się zmienić statusu – jeśli to oferta kolegi, administrator musi wkleić plik SQL (supabase/oferty_oddzial_2026-11-17.sql)."}
            return 200, {"ok": True}
        if route == "/api/uwagi":   # wewnętrzne uwagi do oferty – nie trafiają do PDF ani do klienta
            if not HIST or not hasattr(HIST, "uwagi"):
                return 400, {"error": "Historia ofert niedostępna"}
            try:
                HIST.uwagi(str(body.get("uwagi") or "")[:1000], rid=body.get("id") or None, oid=safe_oid(body.get("oid") or ""),
                           owner=str(body.get("owner") or "").lower())
            except Exception:
                return 500, {"error": "Nie udało się zapisać uwag – jeśli to pierwszy raz, administrator musi wkleić plik SQL "
                                      "(supabase/oferty_uwagi_2026-11-16.sql)."}
            return 200, {"ok": True}
        if route == "/api/tpms" and not modul("tpms"):
            return 403, {"error": "Brak dostępu do czujników TPMS – poproś administratora (UŻYTKOWNICY → Oferty – czujniki TPMS)."}
        if route == "/api/grafika_png":   # grafika na Facebooka z oferty felg (2026-12-09)
            if not modul("felgi"):
                return 403, {"error": "Brak dostępu do felg – poproś administratora (UŻYTKOWNICY → Oferty – felgi)."}
            return 200, grafika_png(body, open_path)
        if route in ("/api/felgi", "/api/felgi_oferta", "/api/felgi_pdf") and not modul("felgi"):
            return 403, {"error": "Brak dostępu do felg – poproś administratora (UŻYTKOWNICY → Oferty – felgi)."}
        if route == "/api/tpms":   # zakładka „Czujniki TPMS”: samo wyszukiwanie w kopii pliku + wspólny koszyk (2026-11-17)
            from oferty import tpms as TP
            kat = KONTO.get("katalog")
            items = kat.tpms() if kat and hasattr(kat, "tpms") else None
            if items is None:
                raise ApiError("Kopia oferty xPartner jest teraz niedostępna – spróbuj za chwilę.")
            if not items:
                raise ApiError("W kopii oferty xPartner nie ma jeszcze czujników TPMS – kopia obejmuje na razie tylko opony "
                               "(administrator musi zmienić link do pliku ofertowego na cały asortyment).")
            lista, q = TP.szukaj(items, body.get("q") or "")
            info = KONTO.get("katalog_info")
            return 200, {"lista": lista, "q": q, "rodzaje": TP.RODZAJE,
                         "zrodlo": (info() if info else "").replace("w ofercie – na żywo", "w koszyku – na żywo")}
        if route in ("/api/felgi", "/api/felgi_oferta", "/api/felgi_pdf"):
            return felgi_route(cfg, route, body)
        if route == "/api/auto":
            if not modul("dobor"):
                return 403, {"error": "Brak dostępu do doboru po aucie – poproś administratora (UŻYTKOWNICY → Oferty – dobór po aucie)."}
            return auto_route(cfg, body)
        if route in ("/api/ws_raport", "/api/ws_limit"):
            if not KONTO.get("admin"):
                raise ApiError("Tylko administrator.")
            if route == "/api/ws_limit":
                try:
                    lim = int(body.get("limit"))
                except (TypeError, ValueError):
                    raise ApiError("Podaj limit jako liczbę zapytań dziennie.")
                if not 1 <= lim <= 1000000:
                    raise ApiError("Limit musi być od 1 do 1 000 000.")
                KONTO["ws_limit"](lim)
            return 200, KONTO["ws_raport"](int(body.get("dni") or 7)) or {}
        if route == "/api/quick":
            q = parse_quick(body.get("text", ""))
            if not q["pojazdy"]:
                q.update(szukaj_kodu(cfg, body.get("text", "")))
            return 200, q
        if route == "/api/szablon":
            path_s = szablon_xlsx()
            if open_path:
                open_path(path_s)
            return 200, {"plik": path_s}
        if route == "/api/xlsx":
            import base64
            try:
                poj = czytaj_xlsx(base64.b64decode(body.get("b64", "")))
            except Exception:
                return 400, {"error": "Nie udało się odczytać pliku – zapisz go w Excelu jako .xlsx (np. z szablonu)."}
            if not poj:
                return 400, {"error": "W pliku nie znalazłem żadnego rozmiaru opony (np. 205/55 R16). Użyj szablonu."}
            return 200, {"pojazdy": poj}
        if route == "/api/parse":
            txt = body.get("text", "")
            q = parse_quick(txt)
            return 200, {"pojazdy": parse_request_text(txt), "kryteria": {k: q[k] for k in ("sezony", "klasy", "producenci", "runflat")}}
        if route == "/api/search":
            return 200, do_search(cfg, body)
        if route == "/api/offer":
            rows, variants, warns = build_offer(cfg, body)
            OSTATNIA.clear(); OSTATNIA.update(req=body, rows=rows)
            if not rows:
                return 400, {"error": "Brak wybranych opon."}
            summ = [{"wariant": vlabel(variants, (s, k)), "modele": v["modele"], "opony": round(v["opony"], 2),
                     "wymiana": round(v["wymiana"], 2), "tpms": round(v["tpms_kw"], 2), "przech": round(v["przech_kw"], 2),
                     "razem": round(total(v), 2), "marza": marza_wariantu(cfg, rows, (s, k), v)}
                    for (s, k), v in sorted(variants.items(), key=lambda kv: vkey(kv[0]))]
            szt = {}   # ilość do zamówienia: każde auto raz (warianty tej samej opony się nie sumują)
            for r in rows:
                if r["p"]:
                    szt.setdefault(r["p"]["id"], {})[(r.get("rej"), r.get("pojazd"), r["rozmiar"])] = int(r.get("ilosc") or 0)
            ul, seen = [], set()
            for r in rows:
                p = r["p"]
                if p and p["id"] not in seen:
                    seen.add(p["id"])
                    ul.append({"id": p["id"], "nazwa": p["nazwa"], "cena": p["cena_brutto"], "auto": p["cena_auto"],
                               "recznie": p["recznie"], "zakup": p["brutto_zak"],
                               "szt": sum(szt.get(p["id"], {}).values())})
            try:
                save_hist(body, [{k: v for k, v in w.items() if k != "marza"} for w in summ], rows)   # marża tylko na ekranie
            except Exception as e:
                warns.append("Nie zapisano oferty w historii: %s" % e)
            wc = {}
            for r in rows:
                if r.get("wym_tak") and r.get("wym_klucz") and r["wym_klucz"] not in wc:
                    d, t = r["wym_klucz"].split("|")
                    wc[r["wym_klucz"]] = {"klucz": r["wym_klucz"], "opis": "Wymiana %s%s" % (d, "" if t == "osobowy" else " " + TYPY.get(t, t)),
                                          "cennik": r["wym_cennik"], "auto": r["wym_auto"], "cena": r["wym_szt"], "recznie": r["wym_recznie"]}
            return 200, {"ulotki": ul, "wymiany": list(wc.values()), "zmiany": zmiany_ofert(body.get("porownaj"), rows) if body.get("porownaj") else [],
                         "oddzialy": KONTO.get("oddzialy") or [], "warianty": summ, "uwagi": warns}
    except ApiError as e:
        return 502, {"error": str(e)}
    except Exception as e:
        return 500, {"error": "%s: %s" % (e.__class__.__name__, e)}
    return 404, {"error": "404"}
