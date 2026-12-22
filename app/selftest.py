"""Test całej ścieżki (PDF → raport .xlsx z CRM → porównanie → liczniki dzienne → e-mail) bez okna.

Uruchamiany w GitHub Actions na gotowym IntegraCRM.exe:  INTEGRA_SELFTEST=<folder>
W folderze muszą być: integra.pdf, crm.xlsx, expected.json  {"missing": [...], "branch": ..., "daily": [...]}.
Wynik zapisuje do <folder>/result.json, kod wyjścia 0 = OK.
"""
import json
import os
import sys
import time
import traceback
from pathlib import Path



def brakujace_importy() -> list:
    """Moduły biblioteki standardowej importowane w app/ (poza blokami try), których nie da się wczytać.
    W .exe biblioteki pochodzą z paczki (lista w launcher.py) – brak = program nie wystartuje po aktualizacji."""
    import ast
    import importlib
    import sys
    std = getattr(sys, "stdlib_module_names", set())
    nazwy = set()

    class W(ast.NodeVisitor):
        def visit_Try(self, node):   # import w try/except – świadomie opcjonalny
            for n in node.handlers + node.orelse + node.finalbody:
                self.visit(n)

        def visit_Import(self, node):
            nazwy.update(a.name for a in node.names)

        def visit_ImportFrom(self, node):
            if node.module and not node.level:
                nazwy.add(node.module)
    for f in Path(__file__).resolve().parent.rglob("*.py"):
        try:
            W().visit(ast.parse(f.read_text(encoding="utf-8")))
        except (SyntaxError, OSError, UnicodeDecodeError):
            continue
    brak = []
    for n in sorted(nazwy):
        if n.split(".")[0] not in std:
            continue
        try:
            importlib.import_module(n)
        except ImportError:
            brak.append(n)
    return brak

def _isolate_data(d: Path) -> None:
    """Selftest pracuje na własnym folderze danych – nie zmienia ustawień, historii ani sesji w data/
    (także wzorcowego data/config.json w repozytorium). Podmienia ścieżki już wczytanych modułów programu."""
    import paths
    old = paths.DATA_DIR.resolve()
    new = d / "data"
    new.mkdir(parents=True, exist_ok=True)
    app_dir = str(paths.APP_DIR.resolve())
    for m in list(sys.modules.values()):
        f = getattr(m, "__file__", None) or ""
        try:
            if not f or not str(Path(f).resolve()).startswith(app_dir):
                continue
        except OSError:
            continue
        for k, v in list(vars(m).items()):
            if isinstance(v, Path):
                try:
                    rel = v.resolve().relative_to(old)
                except (ValueError, OSError):
                    continue
                setattr(m, k, new / rel)


def run(folder: str) -> int:
    d = Path(folder)
    _isolate_data(d)
    res = {"ok": False}
    try:
        from kontrola import crm_report
        from kontrola import mailer
        import paths
        t0 = time.time()
        tess = paths.find_tesseract("")
        res["tesseract"] = tess
        res["root"] = str(paths.ROOT)
        from kontrola import analyze
        exp = json.loads((d / "expected.json").read_text(encoding="utf-8"))
        rows = crm_report.load(d / "crm.xlsx")
        a = analyze.run(str(d / "integra.pdf"), {"rows": crm_report.select(rows, [exp["branch"]]),
                                                 "branches": [exp["branch"]]}, tess)
        integra, crm, missing, uncertain = a["integra"], a["crm"], a["missing"], a["uncertain"]
        res["layout_ok"] = a["layout_ok"]
        res["warnings"] = a["warnings"]
        res["daily"] = a["daily"]
        res["daily_ok"] = a["daily"] == exp["daily"]
        subj, body = mailer.compose(missing, uncertain)
        res.update(integra=integra, crm=crm, missing=missing, uncertain=uncertain,
                   subject=subj, seconds=round(time.time() - t0, 1))
        # raport .xlsx z CRM: porównanie dokładne (podobny numer innego auta nie ukrywa braku)
        from datetime import date as _d
        xr = analyze.run(str(d / "integra.pdf"), {"rows": [{"date": _d(2026, 1, 1), "plate": p, "branch": "T"}
                                                           for p in integra if p != integra[0]] + [
            {"date": _d(2026, 1, 1), "plate": integra[0][:-1] + ("X" if integra[0][-1] != "X" else "Y"), "branch": "T"}],
            "branches": ["T"]}, tess)
        res["xlsx_exact"] = integra[0] in xr["missing"] and not xr["autofix"] and not xr["uncertain"]
        from kontrola import history
        import vault
        enc = vault.protect("abcd efgh ijkl mnop")
        res["vault_encrypted"] = enc.startswith(vault.PREFIX) or os.name != "nt"
        res["vault_error"] = getattr(vault, "LAST_ERROR", "")
        res["vault_roundtrip"] = vault.unprotect(enc) == "abcd efgh ijkl mnop"
        i = history.add_check("test.pdf", len(integra), len(crm), missing, uncertain)
        history.mark_sent(i, ["test@example.com"], missing)
        res["history_rows"] = len(history.read_all())
        res["reported"] = sorted(history.reported())
        subj2, body2 = mailer.compose(missing, uncertain, history.reported())
        res["mail_marks_reported"] = "zgłoszony już" in body2
        # kalkulator marży: biblioteki i wykres (matplotlib) w wersji .exe
        from marza import runner
        res["marza_missing"] = runner.deps_ok()
        import marza.silnik_wroclaw as _sw
        import marza.silnik_opole as _so  # noqa: F401
        import marza.podglad_wroclaw as _pw  # noqa: F401
        png = _sw._generuj_wykres_png("Październik 2026", 300000, 120000, 2026, 10, holidays=set(), log_lines=[])
        res["marza_chart_bytes"] = len(png or b"")
        # SERWIS QR (beta): pliki panelu w paczce i zapis ustawień dla przeglądarki
        from serwis import serwis_qr
        res["serwis_panel"] = serwis_qr.PANEL.exists() and (serwis_qr.PANEL.parent / "qrcode.min.js").exists()
        js = serwis_qr.write_config({"serwis_base": "https://serwis.example.pl/", "serwis_sb_url": "", "serwis_sb_key": ""})
        res["serwis_config"] = "https://serwis.example.pl/" in js.read_text(encoding="utf-8")
        res["serwis_checks"] = (serwis_qr.check_base("serwis.pl") != "" and serwis_qr.check_base("https://serwis.latex.net.pl/") == ""
                                and serwis_qr.check_supabase("https://abc.supabase.co", "") != "")
        js.unlink()
        # etap 1: okno programu dla admina i pracownika (udawana sesja, bez sieci)
        import cloud
        import gui

        class _S(cloud.Session):
            def __init__(self, role, mods, brs):
                self.access = self.refresh_token = "x"
                self.email = "test@example.com"
                self.profile = {"role": role, "modules": mods, "branches": brs, "name": "Test"}

            def list_users(self):
                return [{"email": "a@example.com", "role": "admin", "active": True},
                        {"email": "b@example.com", "role": "user", "modules": ["serwis"],
                         "branches": ["Latex Opole"], "active": False}]
        ui = {}
        for nm, ss in (("admin", _S("admin", [], [])), ("user", _S("user", ["crm"], ["Latex Opole"]))):
            app = gui.App(ss)
            app.update()
            ui[nm] = {"tabs": list(app.pages), "branches": list(app.branch_vars)}
            if "users" in app.pages:
                app._show_users(ss.list_users(), "")
                gui.UserDialog(app, ss.list_users()[1]).destroy()
                ui[nm]["rows"] = len(app.users_tv.get_children())
            app.destroy()
        res["ui"] = ui
        from konfig import KONTROLA_WYGASZONA, SERWIS_WYGASZONY   # SERWIS QR wygaszony = zakładki nie ma także u administratora
        res["ui_ok"] = ("users" in ui["admin"]["tabs"] and ("serwis" in ui["admin"]["tabs"]) == (not SERWIS_WYGASZONY)
                        and ui["admin"].get("rows") == 2 and "users" not in ui["user"]["tabs"]
                        and "serwis" not in ui["user"]["tabs"] and ("main" in ui["user"]["tabs"]) == (not KONTROLA_WYGASZONA)
                        and ui["user"]["branches"] == ["Latex Opole"])
        from serwis import serwis_window
        res["serwis_window"] = serwis_window.is_available() == ""
        res["importy_brak"] = brakujace_importy()   # moduły std użyte w app/, których nie ma w paczce .exe

        res["ok"] = (res["ui_ok"] and res["xlsx_exact"] and res["serwis_panel"] and res["serwis_window"] and res["serwis_config"] and res["serwis_checks"] and res["marza_missing"] == "" and res["marza_chart_bytes"] > 1000 and sorted(missing) == sorted(exp["missing"]) and not uncertain and a["layout_ok"]
                     and sorted(integra) == sorted(exp["integra"]) and not a["warnings"]
                     and res["daily_ok"] and res["vault_encrypted"]
                     and res["vault_roundtrip"] and res["history_rows"] >= 1
                     and res["reported"] == sorted(missing) and res["mail_marks_reported"]
                     and not res["importy_brak"])
    except Exception:
        res["error"] = traceback.format_exc()
    (d / "result.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(run(os.environ.get("INTEGRA_SELFTEST") or sys.argv[1]))
