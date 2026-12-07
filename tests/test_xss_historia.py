"""Audyt 2026-12: pola „ilość” i „TPMS” z historii ofert (zapisanej też przez innego pracownika) nie mogą
wstrzyknąć HTML – OFERTY w Panelu (addRow w app/oferty/index.html) i w telefonie (addVeh w mobile/www/ui.js)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
ZLE = {"rej": "DW1", "rozmiar": "205/55 R16", "ilosc": '4"><img src=x onerror=alert(1)>', "tpms": '1"><svg onload=alert(2)>'}


def _node(kod):
    if not shutil.which("node"):
        print("  (pominięte – brak node)")
        return None
    return json.loads(subprocess.run(["node", "-e", kod], capture_output=True, text=True, check=True).stdout)


def test_panel_addrow_liczby_z_historii():
    html = (KORZEN / "app/oferty/index.html").read_text(encoding="utf-8")
    esc = re.search(r"^const esc=.*$", html, re.M).group(0)
    add = re.search(r"^function addRow\(.*$", html, re.M).group(0)
    kod = (esc + "\nconst out=[];const document={createElement:()=>({set innerHTML(v){out.push(v)}})};"
           "const $=()=>({append(){}});\n" + add + f"\naddRow({json.dumps(ZLE)});console.log(JSON.stringify(out[0]))")
    w = _node(kod)
    if w is not None:
        assert "<img" not in w and "<svg" not in w and 'value="0"' in w, w


def test_telefon_addveh_liczby_z_historii():
    js = (KORZEN / "mobile/www/ui.js").read_text(encoding="utf-8")
    m = re.search(r"^function addVeh\(v\) \{.*?^\}", js, re.M | re.S)
    kod = "const VEH=[];\n" + m.group(0) + f"\naddVeh({json.dumps(ZLE)});addVeh({{}});addVeh({{ilosc: '2', tpms: '3'}});console.log(JSON.stringify(VEH))"
    w = _node(kod)
    if w is not None:
        assert w[0]["ilosc"] == 0 and w[0]["tpms"] == 0 and w[1]["ilosc"] == 4 and w[1]["tpms"] == 0 \
            and w[2]["ilosc"] == 2 and w[2]["tpms"] == 3, w
