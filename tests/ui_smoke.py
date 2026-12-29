"""Test okna programu „jak nowy użytkownik” – bez sieci i bez prawdziwego konta.

Uruchamia program z udawaną sesją (admin, pracownik Kontroli CRM z Opola, pracownik MARŻA+SERWIS),
przechodzi przez każdą zakładkę i okno dialogowe, robi zrzuty ekranu i zbiera błędy.
Działa na kopii folderu programu (dane użytkownika nie są ruszane).

Użycie (Linux z wirtualnym ekranem):
    xvfb-run -a -s "-screen 0 1600x1000x24" python tests/ui_smoke.py <folder_programu> <folder_wyników>
Wynik: <folder_wyników>/raport.json + zrzuty PNG. Kod wyjścia 0 = brak błędów.
"""
import json
import os
import shutil
import sys
import tempfile
import traceback
from pathlib import Path

SRC = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=True)

# kopia programu w folderze tymczasowym – testy nie zapisują nic w prawdziwym folderze „data”
WORK = Path(tempfile.mkdtemp(prefix="integra_ui_"))
shutil.copytree(SRC / "app", WORK / "app", ignore=shutil.ignore_patterns("__pycache__"))
(WORK / "data").mkdir()
(WORK / "data" / "config.json").write_text(json.dumps({
    "update_source": "/brak-zrodla-aktualizacji-test", "stats_enabled": False,
    "gmail_user": "test@example.com", "gmail_app_password": "x", "recipients": ["odbiorca@example.com"],
    "marza_folder": ""}), encoding="utf-8")
sys.path.insert(0, str(WORK / "app"))
os.chdir(WORK)

import tkinter as tk  # noqa: E402
from tkinter import messagebox  # noqa: E402

errors, shots, notes = [], [], []

# okna komunikatów nie mogą blokować testu – zapisujemy, co program chciał powiedzieć
for _n in ("showinfo", "showwarning", "showerror", "askyesno", "askokcancel"):
    def _fake(title="", message="", _n=_n, **k):
        notes.append(f"{_n}: {title} – {str(message)[:160]}")
        return False
    setattr(messagebox, _n, _fake)

import cloud  # noqa: E402

COMPANY = {"recipients": ["odbiorca@example.com"], "sender_name": "Kontrola eksportu – Latex Serwis",
           "by_branch": {"Latex Opole": ["opole@example.com"]},
           "marza": {"wroclaw": [{"email": "a@example.com", "on": True}],
                     "opole": [{"email": "b@example.com", "on": False}]}}


def _wyniki_dane():
    """Przykładowe wyniki marży: bieżący miesiąc i 3 poprzednie dla obu oddziałów + aktualizacje z tego miesiąca."""
    import datetime
    t = datetime.date.today()
    names = ["Styczeń", "Luty", "Marzec", "Kwiecień", "Maj", "Czerwiec", "Lipiec", "Sierpień", "Wrzesień",
             "Październik", "Listopad", "Grudzień"]
    months, runs = [], []
    for branch, cel, frac in (("wroclaw", 300000, 0.43), ("opole", 160000, 0.39)):
        y, m = t.year, t.month
        for k in range(12):
            done = round(cel * (frac if k == 0 else (0.86 + 0.07 * (k % 4) - 0.02 * (k % 3))), 2)
            months.append({"branch": branch, "year": y, "month": m, "label": f"{names[m - 1]} {y}", "target": cel,
                           "done": done, "holidays": [], "updated_at": f"{t.isoformat()}T05:40:00Z",
                           "target_pending": branch == "wroclaw" and k == 1, "manual": False})
            y, m = (y - 1, 12) if m == 1 else (y, m - 1)
        if branch == "wroclaw":   # miesiąc dopisany ręcznie przez administratora (sprzed kalkulatora)
            months.append({"branch": branch, "year": t.year - 2, "month": 3, "label": f"Marzec {t.year - 2}",
                           "target": 250000, "done": 262500, "holidays": None, "updated_at": None,
                           "target_pending": False, "manual": True})
        for day in (1, 3, 6):
            if day < t.day:
                runs.append({"branch": branch, "month_label": f"{names[t.month - 1]} {t.year}", "target": cel,
                             "done": round(cel * frac * day / max(t.day, 1), 2),
                             "run_at": t.replace(day=day).isoformat() + "T07:00:00Z"})
    return months, runs


WYNIKI_MONTHS, WYNIKI_RUNS = _wyniki_dane()
_WYN_BRANCH = {"wroclaw": "Latex Wrocław", "opole": "Latex Opole"}


class FakeSession(cloud.Session):
    """Sesja bez sieci: odpowiada przykładowymi danymi."""

    def __init__(self, role, modules, branches, email="test@example.com"):
        self.access = self.refresh_token = "x"
        self.email = email
        self.profile = {"email": email, "name": "Test " + role, "role": role, "modules": modules,
                        "branches": branches, "active": True}

    def call(self, method, path, body=None, prefer=None):
        if path.startswith("/rest/v1/depozyt?") and method == "GET":   # spis zmyślony, jak po imporcie z Excela
            return [{"id": i, "branch": "Latex Wrocław", "sezon": "ZIMA 2026/27", "nr": nr, "lok": lok, "marka": m,
                     "marka2": "", "ilosc": il, "rodzaj": "", "uwagi": uw, "komentarz": kom,
                     "przywiezione": pw, "przywiezione_at": at, "przywiezione_kto": kto, "wyjasnic": wj}
                    for i, (nr, lok, m, il, uw, kom, pw, at, kto, wj) in enumerate([
                        ("DW12345", "K1.4", "YOKOHAMA", "", "", "", True, None, None, False),
                        ("WE7A071", "K1.4", "CONTINENTAL", "3X", "", "felgi w worku", False, None, None, False),
                        ("DX5521K", "K2.3", "PIRELLI", "", "DX5521X?", "", True, "2026-11-25T08:15:00Z", "Jan", False),
                        ("OP1234X", "M8/10", "MICHELIN", "2X", "", "", False, None, None, True),
                        ("DX9M934", "KPOK", "HANKOOK", "", "", "", False, None, None, False)], 1)]
        if "app_config" in path and "crm" in path and method == "GET":
            return [{"value": COMPANY}]
        if ("marza_months" in path or "marza_results" in path) and method == "GET" and (
                "marza_months" in path or "month_label,done" in path):   # jak can_see_marza w bazie
            rows = WYNIKI_MONTHS if "marza_months" in path else WYNIKI_RUNS
            mods = self.profile["modules"]
            return [r for r in rows if self.is_admin or "marza" in mods or
                    ("wyniki" in mods and _WYN_BRANCH[r["branch"]] in self.profile["branches"])]
        if "marza_results" in path and method == "GET":
            return [{"branch": "wroclaw", "month_label": "Październik 2026", "period_from": "2026-10-01",
                     "margin": 12345.5, "target": 300000, "done": 120000.5, "run_at": "2026-10-13T15:40:00Z",
                     "user_email": "test@example.com"}]
        if "checks" in path and method == "GET":   # jak zasada w bazie: admin wszystko, pracownik swoje oddziały
            rows = [{"created_at": "2026-10-13T10:00:00Z", "pdf_name": "wroclaw.pdf", "n_integra": 9, "n_crm": 8,
                     "missing": ["DW3M448"], "uncertain": [], "user_email": "wroclaw@example.com",
                     "branches": ["Latex Wrocław"]},
                    {"created_at": "2026-10-13T11:00:00Z", "pdf_name": "opole.pdf", "n_integra": 5, "n_crm": 5,
                     "missing": [], "uncertain": [], "user_email": "opole@example.com", "branches": ["Latex Opole"]}]
            return [r for r in rows if self.is_admin or set(r["branches"]) & set(self.profile["branches"])]
        if path.startswith("/rest/v1/oferty?") and method == "GET":   # ekran Dziś – zmyślone oferty
            import datetime as d
            t = lambda n: (d.datetime.now(d.timezone.utc) - d.timedelta(days=n)).isoformat()
            o = lambda i, st, n, kl, poj: {"oid": f"o{i}", "status": st, "status_at": t(n), "created_at": t(n), "klient": kl,
                                           "typ": None, "oddzial": "Latex Wrocław", "pojazdy": [poj]}
            return [o(1, "wyslana", 3, "Jan Kowalski", {"rej": "OP 12345"}), o(2, "wyslana", 2.1, "", {"rozmiar": "205/55 R16"}),
                    o(3, "nowa", 1, "", {"rozmiar": "225/45 R17"}), o(4, "przyjeta", 1, "Firma Przykład", {"rej": "DW 9K001"})]
        if path.startswith("/rest/v1/powiadomienia?"):
            import datetime as d
            return [{"id": 7, "created_at": d.datetime.now(d.timezone.utc).isoformat(), "oddzial": "Latex Wrocław", "rodzaj": "umowiony",
                     "nadawca": "m@example.com", "nadawca_nazwa": "Michał", "klient": "Jan Kowalski", "rej": "DW12345",
                     "towar": "Optimo 205/55 R16, 4 szt.", "termin": "jutro 10:00", "przyjal": None}]
        if "audit_log" in path:
            return [{"at": "2026-10-13T15:40:00Z", "email": "test@example.com", "action": "mail",
                     "entity": "sprawdzenie", "label": "test.pdf", "detail": {"do": "a@example.com"}}]
        return []

    def rpc(self, fn, **a):
        return None

    def refresh(self):
        pass

    def list_users(self):
        return [{"email": "admin@example.com", "role": "admin", "active": True, "last_seen": "2026-10-13T15:00:00", "app_version": "0.21.2", "last_device": "PC-BIURO / Daniel", "last_ip": "83.1.2.3", "last_active": "2026-10-15T06:30:00+00:00", "active_version": "0.21.5"},
                {"email": "opole@example.com", "name": "Jan", "role": "user", "modules": ["crm"],
                 "branches": ["Latex Opole"], "active": False}]

    def min_version(self):
        return ""


SCENARIOS = [
    ("admin", FakeSession("admin", [], [])),
    ("kontrola_opole", FakeSession("user", ["crm", "historia"], ["Latex Opole"])),
    ("marza_serwis", FakeSession("user", ["marza", "serwis"], ["Latex Wrocław"])),
    ("handlowiec_wroclaw", FakeSession("user", ["wyniki"], ["Latex Wrocław"])),
    ("handlowiec_oferty", FakeSession("user", ["oferty", "zamowienia", "zamawianie"], ["Latex Wrocław"])),
    ("handlowiec_stangum", FakeSession("user", ["wyniki"], ["Stangum Opole"])),
]


def grab(win, path):
    """Zrzut okna osobnym procesem (ImageMagick „import”) – bez łączenia się z ekranem z tego procesu."""
    import subprocess
    win.update_idletasks()
    x, y, w, h = win.winfo_rootx(), win.winfo_rooty(), win.winfo_width(), win.winfo_height()
    subprocess.run(["import", "-window", "root", "-crop", f"{w}x{h}+{x}+{y}", "+repage", str(path)],
                   check=True, timeout=30, capture_output=True)


def shot(app, name):
    try:
        p = OUT / f"{name}.png"
        grab(app, p)
        shots.append(p.name)
    except Exception as e:
        errors.append(f"zrzut {name}: {e}")


def run_scenario(label, sess):
    """Kroki wykonywane w pętli okna (mainloop) – tak jak u użytkownika, łącznie z danymi wczytywanymi w tle."""
    import gui as g
    try:
        app = g.App(sess)
    except Exception:
        errors.append(f"[{label}] start okna: {traceback.format_exc()}")
        return {}
    app.report_callback_exception = lambda *a: errors.append(
        f"[{label}] zdarzenie: {''.join(traceback.format_exception(*a))[-1500:]}")
    # okno jak zmaksymalizowane na danym ekranie (laptop 1366×768: 1366×705 – pasek zadań), najwyżej 1400×900
    app.geometry("%dx%d+0+0" % (min(1400, app.winfo_screenwidth()), min(900, app.winfo_screenheight() - 63)))
    info = {"tabs": list(app.pages)}
    steps = []

    def tab_step(key):
        def go():
            app.show_tab(key)
        def snap():
            shot(app, f"{label}__{key}")
        steps.extend([(go, 900), (snap, 100)])

    for key in list(app.pages):
        tab_step(key)
    if "wyniki" in app.pages:   # WYNIKI: widok kwartałów i roku
        def wyn_rok():
            app.show_tab("wyniki")
            app.wyniki_widok("rok")

        def wyn_rok_snap():
            shot(app, f"{label}__wyniki_rok")
            app.wyniki_widok("miesiac")
        steps.extend([(wyn_rok, 900), (wyn_rok_snap, 100)])
    if "main" in app.pages and sess.is_admin:   # KONTROLA po sprawdzeniu – treść e-maila musi być widoczna
        def kontrola_wynik():
            app.show_tab("main")
            app.pdf_path.set("Integra zakończone 09.11.pdf")
            app.crm_file = "Lista kontrolna 09.11.xlsx"
            app.set_chips(["DW12345", "WE7A071", "OP 1234X", "DX5521K"], [("DX7806F", "DX78O6F")])
            app.set_banner("bad", "✖  W CRM brakuje 4 i 1 do weryfikacji z 37 zleceń. E-mail jest gotowy.")
            app.subject.set("Brak zleceń w CRM – prośba o eksport")
            app.mail_body.delete("1.0", "end")
            app.mail_body.insert("1.0", "Dzień dobry,\n\nw CRM brakuje zleceń o numerach: DW12345, WE7A071.\n")
            app.btn_send.set_enabled(True, "Wyślij e-mail")
            app._kontrola_zwin_jesli_nisko()

        def kontrola_snap():
            app.update_idletasks()
            info["mail_tresc_px"] = app.mail_body.winfo_height()
            info["okno_px"] = [app.winfo_width(), app.winfo_height()]
            shot(app, f"{label}__main_po_sprawdzeniu")
        steps.extend([(kontrola_wynik, 900), (kontrola_snap, 100)])

        def kontrola_auto():   # prawdziwe pliki testowe: oba wczytane → sprawdzenie rusza samo
            import subprocess
            fx = WORK / "fx"
            subprocess.run([sys.executable, str(SRC / "tools" / "make_fixtures.py"), str(fx)], check=True,
                           capture_output=True)
            app.kontrola_zwin(False)
            app.set_pdf(str(fx / "integra.pdf"))
            app.set_report(str(fx / "crm.xlsx"))

        def kontrola_auto_wynik():
            info["kontrola_auto_etap"] = app.kontrola_etap
            info["kontrola_auto_braki"] = list((app.result or [[]])[0]) if getattr(app, "result", None) else []
            shot(app, f"{label}__main_kreator")
        steps.extend([(kontrola_auto, 8000), (kontrola_auto_wynik, 100)])
    dialogs = [("ustawienia", lambda: g.SettingsDialog(app))]
    if sess.is_admin:
        dialogs += [("uzytkownik", lambda: g.UserDialog(app, sess.list_users()[1])),
                    ("nowy_uzytkownik", lambda: g.UserDialog(app)),
                    ("dziennik", lambda: g.AuditWindow(app))]
    if sess.is_admin and "wyniki" in app.pages:   # WYNIKI: zmiana celu i dopisanie miesiąca (administrator)
        def _wyn_reczny():
            app.wyniki_pokaz("wroclaw")
            rows = [r for r in app.wyn_data["wroclaw"]["months"] if r.get("manual")]
            return app.wyniki_zmien_cel(rows[0]) if rows else None
        dialogs += [("wyniki_zmien_cel", lambda: app.wyniki_zmien_cel()),
                    ("wyniki_zmien_cel_reczny", _wyn_reczny),
                    ("wyniki_dodaj_miesiac", lambda: app.wyniki_dodaj_miesiac()),
                    ("wyniki_cele_roku", lambda: app.wyniki_cele_roku())]
    if sess.can("marza"):
        dialogs += [("marza_odbiorcy", lambda: g.MarzaRecipientsDialog(app))]
    holder = {}

    def dialog_step(name, make):
        def open_():
            holder["w"] = make()
        def snap_close():
            w = holder.pop("w", None)
            if w is None:
                return
            try:
                grab(w, OUT / f"{label}__okno_{name}.png")
                shots.append(f"{label}__okno_{name}.png")
            except Exception as e:
                errors.append(f"zrzut okna {name}: {e}")
            w.destroy()
        steps.extend([(open_, 1200), (snap_close, 100)])

    for name, make in dialogs:
        dialog_step(name, make)

    def collect():
        if "main" in app.pages:
            info["branches_crm"] = list(app.branch_vars)
        if getattr(app, "dzis_liczniki", None):
            info["dzis_liczniki"] = [app.dzis_liczniki[k][1].cget("text") for k in ("oddzwon", "powiadomienia", "niewyslane", "przyjete")]
        if "users" in app.pages:
            info["users_rows"] = len(app.users_tv.get_children())
        if "depozyt" in app.pages:
            info["depozyt_wiersze"] = len(app.dep_tree.get_children())
            app.dep_q.set("DX5521X")
            app._dep_render()
            info["depozyt_szukaj"] = [app.dep_tree.item(i, "values")[1] for i in app.dep_tree.get_children()]
        if "hist" in app.pages:
            info["history_rows"] = len(app.hist_tree.get_children())
        if "wyniki" in app.pages:
            info["wyniki_oddzialy"] = list(app.wyn_branches)
            info["wyniki_dane"] = sorted(app.wyn_data)
            info["wyniki_pokazane"] = bool(app.wyn_main.winfo_ismapped()) if app.wyn_data else False
            info["wyniki_procent"] = app.wyn_pct.cget("text")
            info["wyniki_przyciski_edycji"] = len(app.wyn_admin_btns)
            if "wroclaw" in app.wyn_data:
                app.wyniki_pokaz("wroclaw")
                tabela = []
                for y in sorted({int(r["year"]) for r in app.wyn_data["wroclaw"]["months"]}):
                    app.wyniki_rok(y)
                    tabela += [list(app.wyn_hist.item(i, "values")) for i in app.wyn_hist.get_children()]
                info["wyniki_tabela"] = tabela
                info["wyniki_kwartaly"] = [q["pct"].cget("text") for q in app.wyr_q]
                app.wyniki_widok("miesiac")
    steps.append((collect, 10))

    def run(i=0):
        if i >= len(steps):
            app.quit()
            return
        fn, delay = steps[i]
        try:
            fn()
        except Exception:
            errors.append(f"[{label}] krok {i} ({getattr(fn, '__name__', '?')}): {traceback.format_exc()}")
        app.after(delay, run, i + 1)

    app.after(500, run)
    app.after(120000, app.quit)   # bezpiecznik
    app.mainloop()
    try:
        app._on_close() if hasattr(app, "_on_close") else app.destroy()
    except Exception:
        try:
            app.destroy()
        except Exception:
            pass
    return info


def run_login():
    """Okno logowania (bez zapamiętanej sesji): zrzut i zamknięcie."""
    import gui
    orig = tk.Tk.mainloop

    def mainloop(self, n=0):
        def snap():
            try:
                grab(self, OUT / "logowanie.png")
                shots.append("logowanie.png")
            except Exception as e:
                errors.append(f"zrzut logowania: {e}")
            self.destroy()
        self.after(1500, snap)
        return orig(self, n)
    tk.Tk.mainloop = mainloop
    try:
        sess = gui.login_flow()
        if sess is not None:
            errors.append("logowanie: okno zwróciło sesję bez wpisania hasła")
    except Exception:
        errors.append(f"logowanie: {traceback.format_exc()}")
    finally:
        tk.Tk.mainloop = orig
    return {"shown": "logowanie.png" in shots}


def main():
    only = os.environ.get("UI_SMOKE_ONLY")
    if only == "logowanie":
        info = run_login()
        (OUT / "_logowanie.json").write_text(json.dumps({"info": info, "errors": errors, "messages": notes,
                                                         "shots": shots}, ensure_ascii=False), encoding="utf-8")
        shutil.rmtree(WORK, ignore_errors=True)
        os._exit(0)
    if only:   # proces potomny: jeden scenariusz
        sess = dict(SCENARIOS)[only]
        info = run_scenario(only, sess)
        (OUT / f"_{only}.json").write_text(json.dumps({"info": info, "errors": errors, "messages": notes,
                                                       "shots": shots}, ensure_ascii=False), encoding="utf-8")
        shutil.rmtree(WORK, ignore_errors=True)
        os._exit(0)
    import subprocess
    result, all_err, all_notes, all_shots = {}, [], [], []
    for label in ["logowanie"] + [lb for lb, _ in SCENARIOS]:
        env = dict(os.environ, UI_SMOKE_ONLY=label)
        p = subprocess.run([sys.executable, __file__, str(SRC), str(OUT)], env=env, timeout=300,
                           capture_output=True, text=True)
        part = OUT / f"_{label}.json"
        if p.returncode != 0 or not part.exists():
            all_err.append(f"[{label}] proces zakończony kodem {p.returncode}: {(p.stderr or '')[-1500:]}")
            continue
        d = json.loads(part.read_text(encoding="utf-8"))
        part.unlink()
        result[label] = d["info"]
        all_err += d["errors"]
        all_notes += d["messages"]
        all_shots += d["shots"]
    checks = {
        "admin_ma_wszystkie_zakladki": all(t in result.get("admin", {}).get("tabs", []) for t in
                                           ("dzis", "marza", "wyniki", "oferty", "depozyt", "users", "help")),
        "bez_statystyk_i_serwisu": not ({"stat", "serwis"} & set(result.get("admin", {}).get("tabs", []))),
        "depozyt_spis_i_szukanie": (result.get("admin", {}).get("depozyt_wiersze") == 5
                                    and result.get("admin", {}).get("depozyt_szukaj", [""])[0].startswith("DX5521K")
                                    and "depozyt" not in result.get("kontrola_opole", {}).get("tabs", [])),
        "admin_lista_uzytkownikow": result.get("admin", {}).get("users_rows") == 2,
        "okno_logowania": result.get("logowanie", {}).get("shown") is True,
        # KONTROLA CRM i HISTORIA wygaszone (2026-12-22) – nikt nie widzi zakładek
        "kontrola_wygaszona": all(not ({"main", "hist"} & set(r.get("tabs", ["main"]))) for k, r in result.items() if k != "logowanie"),
        "sama_kontrola_tylko_pomoc": result.get("kontrola_opole", {}).get("tabs") == ["help"],
        "marza_ma_wyniki": "wyniki" in result.get("marza_serwis", {}).get("tabs", []),
        "admin_wyniki_oba_oddzialy": result.get("admin", {}).get("wyniki_dane") == ["opole", "wroclaw"],
        "handlowiec_tylko_wyniki": result.get("handlowiec_wroclaw", {}).get("tabs") == ["wyniki", "help"],
        "handlowiec_tylko_wroclaw": (result.get("handlowiec_wroclaw", {}).get("wyniki_oddzialy") == ["wroclaw"]
                                     and result.get("handlowiec_wroclaw", {}).get("wyniki_dane") == ["wroclaw"]),
        "handlowiec_widzi_wynik": result.get("handlowiec_wroclaw", {}).get("wyniki_procent") == "43%",
        "admin_wyniki_edycja": result.get("admin", {}).get("wyniki_przyciski_edycji") == 3,
        "handlowiec_bez_edycji_wynikow": (result.get("handlowiec_wroclaw", {}).get("wyniki_przyciski_edycji") == 0
                                          and result.get("marza_serwis", {}).get("wyniki_przyciski_edycji") == 0),
        "wyniki_oznaczenia": (any(r[0].endswith("(ręcznie)") for r in result.get("admin", {}).get("wyniki_tabela", []))
                              and any(r[2].endswith("✎") for r in result.get("admin", {}).get("wyniki_tabela", []))),
        "dzis_dla_kilku_modulow": (result.get("admin", {}).get("tabs", [""])[0] == "dzis"
                                   and result.get("marza_serwis", {}).get("tabs", [""])[0] == "dzis"
                                   and "dzis" not in result.get("kontrola_opole", {}).get("tabs", [])
                                   and "dzis" not in result.get("handlowiec_wroclaw", {}).get("tabs", [])),
        "stangum_bez_wynikow": result.get("handlowiec_stangum", {}).get("wyniki_oddzialy") == [],
    }
    report = {"ok": not all_err and all(checks.values()), "checks": checks, "scenarios": result,
              "errors": all_err, "messages": all_notes, "screenshots": all_shots}
    (OUT / "raport.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "checks": checks, "errors": len(all_err), "screens": len(all_shots)},
                     ensure_ascii=False))
    for e in all_err:
        print("BŁĄD:", e[-800:])
    shutil.rmtree(WORK, ignore_errors=True)
    os._exit(0 if report["ok"] else 1)


main()
