"""Rejestr błędów programu (decyzja właściciela 2026-12-22: wszystkie błędy muszą zapisywać się w logach).

zglos(...) zapisuje błąd w dwóch miejscach: data/error.log na tym komputerze i Dziennik zmian w bazie
(czynność „błąd”, widzi go administrator). Bez internetu wpis czeka w data/bledy_kolejka.jsonl i wysyła się później.
Przed zapisem do bazy zasłaniamy e-maile, telefony, numery rejestracyjne i VIN (imion nie da się rozpoznać – nie wpisuj ich do
treści błędów); login i hasło xPartner są zasłaniane wszędzie, także w pliku. Funkcje tego modułu nigdy nie rzucają błędu.
Wywoływać można z każdego wątku i z obu procesów (program i okno Ofert).
"""
import datetime
import json
import os
import re
import threading
import time

import paths
from version import VERSION

KOLEJKA = paths.DATA_DIR / "bledy_kolejka.jsonl"
MAX_LOG = 1_000_000      # bajtów – większy plik zostaje jako error.stary.log
MAX_KOLEJKA = 300
POWTORKA_S = 60          # ten sam błąd w tym czasie = jeden wpis
POWTORKA_SIEC_S = 600    # brak internetu: jeden wpis na 10 minut (program pyta bazę co kilkanaście sekund)
WYSLIJ = None            # funkcja (obiekt, etykieta, szczegóły) -> zapis w bazie; ustawia program po zalogowaniu
_blok = threading.Lock()
_wysylka = threading.Lock()
_ostatnie = {}
_w_trakcie = threading.local()

_HASLA = re.compile(r"\(\s*login\s*,\s*has[łl]o\s*\)\s*=\s*\([^)]*\)?", re.I)   # xPartner odsyła w błędzie login i hasło
_MASKI = ((re.compile(r"\b(?=[A-Z0-9]*\d)[A-HJ-NPR-Z0-9]{17}\b", re.I), "[VIN]"),
          (re.compile(r"(?<!\d)\d{2}[ -]\d{3}[ -]\d{2}[ -]\d{2}(?!\d)"), "[telefon]"),
          (re.compile(r"\b[A-Z]\d ?[A-Z0-9]{3,5}\b"), "[nr rej.]"),
          (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[e-mail]"),
          (re.compile(r"(?<!\d)(?:\+?48[ -]?)?\d{3}[ -]?\d{3}[ -]?\d{3}(?!\d)"), "[telefon]"),
          (re.compile(r"\b[A-Z]{2,3}[ -]?(?=[A-Z0-9]*\d)[A-Z0-9]{4,5}\b", re.I), "[nr rej.]"))


def bez_hasel(tekst) -> str:
    return _HASLA.sub("[dane logowania xPartner – ukryte]", str(tekst or ""))


def bez_danych(tekst) -> str:
    t = bez_hasel(tekst)
    for wzor, na in _MASKI:
        t = wzor.sub(na, t)
    return t


def _slad(exc) -> str:
    import traceback
    try:
        ramki = traceback.extract_tb(exc.__traceback__)
        return " > ".join(f"{os.path.basename(r.filename)}:{r.lineno} {r.name}" for r in ramki if r.filename.endswith(".py"))[-300:]
    except Exception:
        return ""


def _siec(typ, tekst) -> bool:
    return typ in ("URLError", "TimeoutError", "timeout", "ConnectionResetError", "BrakOdpowiedzi") or "Brak połączenia" in tekst


def zglos(blad, gdzie, **dodatkowe) -> bool:
    """blad = wyjątek albo tekst. Zwraca True, gdy powstał nowy wpis (False = powtórka albo zapis właśnie trwa)."""
    if getattr(_w_trakcie, "tak", False):   # błąd samego zapisu błędu – bez pętli
        return False
    _w_trakcie.tak = True
    try:
        wyjatek = isinstance(blad, BaseException)
        typ = type(blad).__name__ if wyjatek else "komunikat"
        tekst = bez_hasel(blad)
        klucz = (typ, tekst[:200])
        teraz = time.monotonic()
        with _blok:
            if teraz - _ostatnie.get(klucz, -1e9) < (POWTORKA_SIEC_S if _siec(typ, tekst) else POWTORKA_S):
                return False
            _ostatnie[klucz] = teraz
            if len(_ostatnie) > 400:
                _ostatnie.clear()
        _do_pliku(blad if wyjatek else None, typ, tekst, gdzie, dodatkowe)
        szcz = {"wersja": VERSION, "opis": bez_danych(tekst)[:300], "czas": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        if wyjatek:
            szcz["miejsce"] = _slad(blad)
        szcz.update({k: bez_danych(v)[:300] for k, v in dodatkowe.items() if v not in (None, "")})
        _dopisz([[str(gdzie)[:60], typ[:60], szcz]])
        threading.Thread(target=wyslij_kolejke, daemon=True).start()
        return True
    except Exception:
        return False
    finally:
        _w_trakcie.tak = False


def _do_pliku(exc, typ, tekst, gdzie, dodatkowe):
    import traceback
    try:
        paths.DATA_DIR.mkdir(parents=True, exist_ok=True)
        if paths.LOG_PATH.exists() and paths.LOG_PATH.stat().st_size > MAX_LOG:
            os.replace(paths.LOG_PATH, paths.LOG_PATH.with_name("error.stary.log"))
        dod = "".join(f"  {k}={v}" for k, v in dodatkowe.items() if v not in (None, ""))
        with open(paths.LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"\n[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] {gdzie} – {typ}: {tekst}{dod}\n")
            if exc is not None and exc.__traceback__ is not None:
                f.write(bez_hasel("".join(traceback.format_exception(type(exc), exc, exc.__traceback__))))
    except OSError:
        pass


def _dopisz(wpisy):
    with _blok:
        try:
            paths.DATA_DIR.mkdir(parents=True, exist_ok=True)
            with open(KOLEJKA, "a", encoding="utf-8") as f:
                for w in wpisy:
                    f.write(json.dumps(w, ensure_ascii=False) + "\n")
        except OSError:
            pass


def _zabierz() -> list:
    """Zabiera kolejkę (przez zmianę nazwy – program i okno Ofert mają wspólny plik i nie wyślą wpisu dwa razy)."""
    moj = KOLEJKA.with_name(f"bledy_kolejka.{os.getpid()}.tmp")
    with _blok:
        try:
            os.replace(KOLEJKA, moj)
            linie = moj.read_text(encoding="utf-8").splitlines()
            moj.unlink()
        except OSError:
            return []
    out = []
    for ln in linie:
        try:
            w = json.loads(ln)
            if isinstance(w, list) and len(w) == 3:
                out.append(w)
        except ValueError:
            continue
    return out[-MAX_KOLEJKA:]


def wyslij_kolejke() -> int:
    """Wysyła czekające wpisy do bazy. Niewysłane wracają do kolejki."""
    if WYSLIJ is None or not _wysylka.acquire(blocking=False):
        return 0
    n = 0
    _w_trakcie.tak = True
    try:
        wpisy = _zabierz()
        while wpisy:
            try:
                WYSLIJ(*wpisy[0])
            except Exception:
                _dopisz(wpisy[1:] + wpisy[:1])   # pechowy wpis na koniec – nie zatrzyma reszty
                break
            wpisy.pop(0)
            n += 1
        return n
    finally:
        _w_trakcie.tak = False
        _wysylka.release()


def podlacz_okno():
    """Program główny: komunikaty o błędach (messagebox.showerror) i nieobsłużone błędy wątków też trafiają do rejestru."""
    from tkinter import messagebox
    if not getattr(messagebox, "_bledy_podlaczone", False):
        stare = messagebox.showerror

        def showerror(title=None, message=None, **kw):
            if not str(message or "").startswith("Wystąpił nieoczekiwany błąd"):   # ten jest już zgłoszony ze śladem
                zglos(str(message or title or ""), f"okno: {title or 'błąd'}")
            return stare(title, message, **kw)
        messagebox.showerror = showerror
        messagebox._bledy_podlaczone = True
    podlacz_watki("praca w tle")


def podlacz_watki(gdzie):
    def hak(args):
        if args.exc_type is not SystemExit and args.exc_value is not None:
            zglos(args.exc_value, gdzie)
    threading.excepthook = hak
