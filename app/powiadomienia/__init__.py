"""POWIADOMIENIA przy ofercie (2026-12-19, decyzja właściciela).

„Powiadom serwis” w Ofertach zapisuje wpis w tabeli `powiadomienia` (oddział oferty, rodzaj, klient, towar, termin…).
Handlowcy oddziału (moduł „oferty” + oddział – pilnuje baza, RLS) widzą przycisk „🔔 Powiadomienia (n)” w górnym pasku,
dymek Windows przy nowym wpisie i „Przyjąłem” (funkcja bazy powiadomienie_przyjmij – jeden klik zamyka dla wszystkich).
"""
import datetime
import json
import os
import subprocess
import tempfile
import urllib.parse

RODZAJE = {"zamowione": ("✅", "Zamówione + umówiony"), "umowiony": ("📅", "Umówiony"), "uwagi": ("ℹ️", "Rezygnacja / uwagi")}
POLA = "id,created_at,oddzial,rodzaj,nadawca,nadawca_nazwa,klient,telefon,rej,towar,zamowienie,termin,zlecenie,uwagi,oid,przyjal,przyjal_nazwa,przyjete_at"
CO_ILE_MS = 30 * 1000           # sprawdzanie nowych powiadomień
DNI = 7                         # lista: ostatnie 7 dni
PROSBA = os.path.join(tempfile.gettempdir(), "integracrm_otworz_oferte.json")   # Tk → Panel ofert: „otwórz ofertę”


def tytul(p: dict) -> str:
    ikona, nazwa = RODZAJE.get(p.get("rodzaj"), ("•", p.get("rodzaj") or ""))
    kto = " · ".join(x for x in (p.get("rej"), p.get("klient")) if x)
    return f"{ikona} {nazwa.upper()} – {p.get('oddzial', '')}" + (f": {kto}" if kto else "")


def tekst(p: dict) -> str:
    """Treść jak we wzorze z instrukcji stanowiska (ten sam tekst kopiuje Panel do WhatsApp)."""
    wiersze = [tytul(p)]
    if p.get("telefon"):
        wiersze.append(f"Tel.: {p['telefon']}")
    if p.get("towar"):
        wiersze.append(f"Towar: {p['towar']}" + (f" – zam. xPartner {p['zamowienie']}" if p.get("zamowienie") else ""))
    elif p.get("zamowienie"):
        wiersze.append(f"Zam. xPartner: {p['zamowienie']}")
    if p.get("termin"):
        wiersze.append(f"Wizyta: {p['termin']}" + (f" – zlecenie Integra 7: {p['zlecenie']}" if p.get("zlecenie") else ""))
    elif p.get("zlecenie"):
        wiersze.append(f"Zlecenie Integra 7: {p['zlecenie']}")
    if p.get("uwagi"):
        wiersze.append(f"Uwagi: {p['uwagi']}")
    return "\n".join(wiersze)


def kiedy(iso: str) -> str:
    try:
        t = datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone()
    except ValueError:
        return ""
    dzis = datetime.datetime.now().astimezone().date()
    if t.date() == dzis:
        return "dziś " + t.strftime("%H:%M")
    if t.date() == dzis - datetime.timedelta(days=1):
        return "wczoraj " + t.strftime("%H:%M")
    return t.strftime("%d.%m %H:%M")


def pobierz(session, oddzialy) -> list:
    """Powiadomienia z ostatnich dni dla oddziałów konta (baza i tak pokazuje tylko dozwolone)."""
    od = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=DNI)).strftime("%Y-%m-%dT%H:%M:%SZ")
    odd = set(oddzialy or [])
    filtr = ("&oddzial=in.(" + ",".join(urllib.parse.quote(f'"{o}"') for o in sorted(odd)) + ")") if odd else ""
    w = session.call("GET", f"/rest/v1/powiadomienia?select={POLA}&created_at=gte.{od}{filtr}&order=id.desc&limit=200") or []
    return [p for p in w if not odd or p.get("oddzial") in odd]


def przyjmij(session, pid: int) -> dict:
    return session.call("POST", "/rest/v1/rpc/powiadomienie_przyjmij", {"p_id": int(pid)}) or {}


def nowe(lista, ja: str) -> list:
    """Nieprzyjęte, nie wysłane przez mnie."""
    ja = (ja or "").lower()
    return [p for p in lista if not p.get("przyjal") and (p.get("nadawca") or "").lower() != ja]


def prosba_zapisz(p: dict, nowa=False):
    """Panel ofert (osobny proces) odczyta prośbę i otworzy Historię ofert z tym klientem."""
    tmp = PROSBA + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"oid": p.get("oid") or "", "szukaj": p.get("rej") or p.get("klient") or "", "nowa": bool(nowa),
                   "historia": str(p.get("historia") or "")}, f, ensure_ascii=False)
    os.replace(tmp, PROSBA)


def prosba_odbierz():
    try:
        with open(PROSBA, encoding="utf-8") as f:
            d = json.load(f)
        os.remove(PROSBA)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


_TOAST_PS = r"""
$ErrorActionPreference = 'Stop'
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
$t = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
$n = $t.GetElementsByTagName('text')
$n.Item(0).AppendChild($t.CreateTextNode($env:INTEGRA_T1)) | Out-Null
$n.Item(1).AppendChild($t.CreateTextNode($env:INTEGRA_T2)) | Out-Null
$app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show([Windows.UI.Notifications.ToastNotification]::new($t))
"""


def dymek_windows(t1: str, t2: str) -> bool:
    """Dymek w rogu ekranu Windows (bez dodatkowych bibliotek). Tekst przez zmienne środowiska – bez wstrzyknięć."""
    if os.name != "nt":
        return False
    try:
        env = dict(os.environ, INTEGRA_T1=str(t1)[:120], INTEGRA_T2=str(t2)[:240])
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", _TOAST_PS],
                           env=env, timeout=20, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode == 0
    except Exception:
        return False


def ile(n: int) -> str:
    """1 nieprzyjęte powiadomienie, 2–4 nieprzyjęte powiadomienia, 5+ nieprzyjętych powiadomień (12–14 też)."""
    if n == 1:
        return "1 nieprzyjęte powiadomienie"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return f"{n} nieprzyjęte powiadomienia"
    return f"{n} nieprzyjętych powiadomień"
