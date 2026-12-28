"""OFERTY OPON – strona Panelu (index.html) w przeglądarce bez okna: otwiera każde okno (ustawienia, historia, koszyk,
zamówienia) i sprawdza, że nie ma błędów JavaScript. Wymaga Playwright + Chromium (Linux: zainstalowane; brak = pominięty)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))


def test_okna_ofert_bez_bledow_js():
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("  (pominięty – brak Playwright)")
        return
    cfg = {"zamowienia": True, "zamawianie": True, "admin": True, "premium": [], "progi": [], "marza_proc": 10, "vat_proc": 23,
           "min_stan": 0, "kola_na_auto": 4, "waznosc_dni": 7, "narzut_tryb": "procent", "oddzialy": ["Latex Wrocław"],
           "oddzialy_dane": {"Latex Wrocław": {"nazwa": "Latex", "adres": "x", "tel": "1"}}, "ceny_oddzial": "Latex Wrocław",
           "ceny_edycja": False}
    odp = {"/api/cfg": cfg, "/api/history": {"lista": [], "admin": True, "me": "a@b.pl"}, "/api/koszyk/adresy": {"adresy": []},
           "/api/koszyk/odswiez": {"pozycje": [], "czas": "10:00"}, "/api/zamowienia": {"zamowienia": [], "oddzialy": [], "czas": "10:00"}, "/api/tpms": {"lista": [{"id": 1, "nazwa": "TPMS CZUJNIK KIA", "producent": "CUB", "rodzaj": "zam", "demo": False, "marki": ["KIA"], "zawor": "", "stan": 5, "magazyny": {"Opole": 5}, "netto": 90, "brutto_zak": 110.7, "netto_kat": 90, "grupa": 1}], "q": {"ilosc": 4, "marki": ["KIA"], "slowa": []}, "rodzaje": {"zam": "zamiennik"}, "zrodlo": ""},
           "/api/ws_raport": {"dzis": 250, "limit": 300, "osoby": [{"email": "a@b.pl", "imie": "<b>Jan</b>", "n": 250}], "dni": [{"dzien": "2026-11-27", "n": 250}]},
           "/api/ws_limit": {"dzis": 250, "limit": 5000, "osoby": [], "dni": []},
           "/api/felgi_oferta": {"propozycje": [{"nr": 1, "pozycje": [{"k": "felga", "nazwa": "Felga X", "opis": "alu", "q": 4, "c": 523, "w": 2092}], "razem": 2092, "blad": ""},
                                                {"nr": 2, "pozycje": [{"k": "felga", "nazwa": "Felga Y", "q": 4, "c": 400, "w": 1600}], "razem": 1600, "blad": 'Felga 2 ma 17", opony są R18 – nie pasują.'},
                                                {"nr": 3, "pozycje": [{"k": "felga", "nazwa": "Felga Z", "q": 4, "c": 400, "w": 1600}], "razem": 1600, "blad": "", "ostrz": "Felga 3 ma 16\""}],
                                 "edycja": [{"id": 231798, "k": "felga", "nr": 1, "nazwa": "Felga X", "zakup": 462, "auto": 523, "cena": 523, "recznie": False}],
                                 "wymiany": [{"klucz": "R17|osobowy", "opis": "Montaż R17", "cennik": 50, "auto": 50, "cena": 50, "recznie": False}], "uwagi": []},
           "/api/felgi_pdf": {"plik": "x.pdf"},
           "/api/felgi_zdjecia": {"zdjecia": {"231798": ["https://xpartner.net.pl/descriptionFiles/images/1/abc.jpg"]}},
           "/api/felgi": {"lista": [{"id": 231798, "nazwa": "DIEWE NEVE 7X17 5X112 ET46/57.1", "szer": "7", "sred": "17", "pcd": "5x112", "et": "46",
                                     "otwor": "57.1", "rodzaj": "aluminiowa", "producent": "DIEWE", "model": "NEVE", "kod": "N", "demo": False,
                                     "stan": 4, "brutto_zak": 462.14, "cena": 523, "foto": "", "marki": []}], "q": {"ilosc": 4}, "marza": 13, "zrodlo": ""}}
    mock = ("window.alert=window.confirm=window.prompt=()=>true;const ODP=%s;window.pywebview={api:{call:async(p,b)=>"
            "({code:200,body:ODP[Object.keys(ODP).find(k=>p.startsWith(k))]||{}})}};" % json.dumps(odp))
    html = (ROOT / "app/oferty/index.html").read_text(encoding="utf-8").replace("<head>", "<head><script>" + mock + "</script>", 1)
    p = ROOT / "app/oferty/_test_js.html"
    p.write_text(html, encoding="utf-8")
    bledy = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-sandbox"])
            pg = b.new_page()
            pg.on("pageerror", lambda e: bledy.append(str(e)))
            pg.goto(p.as_uri())
            pg.wait_for_timeout(600)
            for js in ("openCfg()", "saveCfg()", "openCfg()", "cTab(document.querySelector('.ctabs button[data-t=fe]'))",
                       "document.querySelector('input[name=ftryb][value=kwota]').checked=true;drawFProgi()", "FPROGI.push({do:null,kwota:50});drawFProgi()",
                       "document.querySelector('input[name=ntryb][value=kwota]').checked=true;drawProgi()",
                       "cTab(document.querySelector('.ctabs button[data-t=pdf]'))", "cTab(document.querySelector('.ctabs button[data-t=ko]'))",
                       "cTab(document.querySelector('.ctabs button[data-t=og]'))", "wsRaport(5000)", "saveCfg()", "dlg.close()", "openHist()", "hdlg.close()", "openKosz()", "kdlg.close()", "openZam()",
                       "zapTog()", "zapTog()", "widok('t')", "tSzukaj()", "tRender()", "kDodaj(1,4,'TPMS CZUJNIK KIA')",
                       "widok('f')", "fSzukaj()", "fRender()", "fWybierz(231798)", "fLicz()", "fUst('mon',true)", "fUst('rf','10')", "fSetC(231798,'600')", "fSetW('R17|osobowy','40')",
                       "fWybierzCzujniki()", "tSzukaj()", "fDodajCzujnik(1)", "fWybierzOpony()", "fKompletKoniec()", "fZdjecia(true)",
                       "fPdf(document.querySelector('#fUl .ulk:not([disabled])'),0)", "fPdf(document.createElement('button'),-1)", "fZapiszUw()",
                       "fZHist({felgi_dane:[{id:5,nazwa:'GMP',sred:'18'}],ilosc:4,rabat:{f:'5'},typ_oferty:'felgi'},{oid:'x',owner:''})", "fUsun(5)", "fWybierz(231798)", "fWyczysc()", "widok('o')"):
                try:
                    pg.evaluate(js)
                except Exception as e:
                    bledy.append("%s: %s" % (js, e))
                pg.wait_for_timeout(250)
            # status „Zamówiona” tylko dla ofert, z których są pozycje w koszyku (2026-12-22)
            st = pg.evaluate("""(async()=>{const W=[];const o=window.pywebview.api.call;window.pywebview.api.call=async(p,b)=>{if(p==='/api/status')W.push(b.oid+':'+b.status);
              if(p==='/api/koszyk/zamow')return{code:200,body:{zamowienia:[{nr:'1',magazyn:'X'}],czesci:1}};return o(p,b)};
              const ka=window.kAdresy;window.kAdresy=async()=>{};const zam=async()=>{KSENT=false;window._kD={};const b=document.createElement('button');b.id='kZam';$('#kpF').innerHTML='';$('#kpF').append(b);W.length=0;await kZamow();await new Promise(r=>setTimeout(r,120));return W.slice()};
              KOSZ=[];kSave();widok('o');OODD='Latex Wrocław';OID='A';HOWNER='';kDodaj(1,4,'opona A',1);OID='B';kDodaj(2,4,'opona B',1);kUsun(1);const r1=await zam();
              OID='A';kDodaj(3,4,'A',1);OID='B';kDodaj(4,4,'B',1);const r2=await zam();
              OID='A';widok('t');kDodaj(5,4,'czujnik');const r3=await zam();
              STO.O='zamowiona';widok('o');window.pywebview.api.call=o;KOSZ=[];kSave();OID=null;OODD='';window.kAdresy=ka;return [r1,r2,r3]})()""")
            if st != [["B:zamowiona"], ["A:zamowiona", "B:zamowiona"], []]:
                bledy.append("status po zamówieniu: %s" % st)
            # po przyjęciu zamówienia koszyk jest pusty, zanim baza zapisze status (recenzja 1.2.65 – ryzyko podwójnego zamówienia)
            pusty = pg.evaluate("""(async()=>{const o=window.pywebview.api.call,ka=window.kAdresy;window.kAdresy=async()=>{};window.pywebview.api.call=async(p,b)=>{
              if(p==='/api/status'){await new Promise(r=>setTimeout(r,1500));return{code:200,body:{}}}
              if(p==='/api/koszyk/zamow')return{code:200,body:{zamowienia:[{nr:'1',magazyn:'X'}],czesci:1}};return o(p,b)};
              widok('o');OODD='Latex Wrocław';OID='A';kDodaj(1,4,'A',1);KSENT=false;window._kD={};const b=document.createElement('button');b.id='kZam';$('#kpF').innerHTML='';$('#kpF').append(b);
              kZamow();await new Promise(r=>setTimeout(r,300));const n=kLs(KK,[]).length,t=$('#kpB').innerText.includes('przyjął');
              window.pywebview.api.call=o;window.kAdresy=ka;OID=null;OODD='';return [n,t]})()""")
            if pusty != [0, True]:
                bledy.append("koszyk po zamówieniu: %s" % pusty)
            # koszyk osobny dla konta, cudzy oddział opróżniany (2026-12-28)
            kk = pg.evaluate("""(()=>{const c=CFG,o=c.oddzialy,m=c.me,z=[KK,KKO,POW_ZAM];const W=[];
              localStorage.setItem('oferty_koszyk','[{"id":1,"ilosc":4,"nazwa":"x"}]');localStorage.setItem('oferty_koszyk_oddzial','{"o":"Latex Opole"}');
              c.oddzialy=['Latex Wrocław'];c.me='a@x';kKonto();kBadge();W.push(KOSZ.length,kOdd().o);
              c.oddzialy=['Latex Opole'];KOSZ=[{id:2,ilosc:4,nazwa:'y'}];kOddUstaw('Latex Opole');kSave();
              c.me='b@x';c.oddzialy=['Latex Wrocław'];kKonto();kBadge();W.push(KOSZ.length);
              c.me='a@x';c.oddzialy=['Latex Opole'];kKonto();kBadge();W.push(KOSZ.length);
              c.oddzialy=['Latex Wrocław'];kKonto();kBadge();W.push(KOSZ.length,kOdd().o);
              c.oddzialy=o;c.me=m;[KK,KKO,POW_ZAM]=z;kBadge();return W})()""")
            if kk != [0, "", 0, 1, 0, ""]:
                bledy.append("koszyk konta: %s" % kk)
            # „pokazuj od 4 sztuk” (2026-12-11): domyślnie zaznaczone, chowa opony i felgi poniżej 4 szt.
            L = "[{id:1,ilosc:3,homol:[],nazwa:'A',model:'',indeks:''},{id:2,ilosc:4,homol:[],nazwa:'B',model:'',indeks:''}]"
            if pg.evaluate("$('#f_od4').checked&&$('#ff_od4').checked") is not True or pg.evaluate("filt(%s).length" % L) != 1:
                bledy.append("od 4 szt.: domyślnie zaznaczone i chowa 3 szt.")
            # oddział doklejany tylko do ustawień (recenzja 1.2.58: /api/logo?oddzial=… dawało 404 i grafikę bez logo)
            zap = pg.evaluate("""(async()=>{const L=[];const o=window.pywebview.api.call;window.pywebview.api.call=(p,b)=>{L.push(p);return o(p,b)};
              OODD='Stangum Opole';try{await api('/api/logo')}catch(e){}try{await api('/api/cfg')}catch(e){}window.pywebview.api.call=o;OODD='';return L})()""")
            if zap[-2:] != ["/api/logo", "/api/cfg?oddzial=Stangum%20Opole"]:
                bledy.append("api(): oddział w ścieżce %s" % zap[-2:])
            # oddział oferty (2026-12-18): przy kilku oddziałach nowa oferta bez oddziału, bez wyboru nie ma oferty/PDF; wybór koloruje pasek
            w = pg.evaluate("""(async()=>{const st=CFG.oddzialy;CFG.oddzialy=['Latex Wrocław','Latex Opole','Stangum Opole'];oddzNowa();FODD='';let blad='';
              try{await api('/api/offer',{})}catch(e){blad=e.message}const bar1=$('#oddzBar').style.display!=='none'&&$('#oddzBar').classList.contains('brak');
              wybierzOdd('Stangum Opole');const bar2=$('#oddzBar').innerText.includes('Stangum Opole')&&OODD==='Stangum Opole';
              /* recenzja 1.2.59: oferta felg ma własny oddział – widok felg nie zmienia oddziału oferty opon i odwrotnie */
              widok('f');const f1=FODD==='';wybierzOdd('Latex Opole');const f2=FODD==='Latex Opole'&&OODD==='Stangum Opole';
              oddzNowa();const f3=FODD===''&&OODD==='Stangum Opole';widok('o');const f4=$('#oddzBar').innerText.includes('Stangum Opole')&&OODD==='Stangum Opole';
              /* nowe szukanie po gotowej ofercie = wybór oddziału od nowa */
              ULS=[{id:1}];oddzNowaOferta();const f5=OODD===''&&ULS.length===0;
              /* komplet z felgami: wybór opon do felg używa oddziału felg, nie rusza oferty opon (recenzja 1.2.59) */
              OODD='Latex Wrocław';ULS=[{id:1}];FODD='Stangum Opole';KOMPLET='o';widok('o');const k1=oddzW()==='Stangum Opole'&&$('#oddzBar').innerText.includes('Komplet z felgami');
              oddzNowaOferta();const k2=OODD==='Latex Wrocław'&&ULS.length===1;let kb='';try{oddzWymagaj()}catch(e){kb=e.message}KOMPLET='';ULS=[];
              const f6=k1&&k2&&kb==='';
              clearAll();const po=OODD;CFG.oddzialy=st;oddzNowa();widok('o');return [blad,bar1,bar2,po,f1,f2,f3,f4,f5,f6]})()""")
            if "Najpierw wybierz oddział" not in w[0] or not all(w[1:3]) or w[3] != "" or not all(w[4:]):
                bledy.append("oddział oferty: %s" % w)
            if pg.evaluate("SORT.k") != "zakup" or pg.evaluate("sorted([{brutto_zak:300},{brutto_zak:200}])[0].brutto_zak") != 200:
                bledy.append("domyślne sortowanie: zakup brutto od najtańszej")
            if pg.evaluate("$('#f_od4').checked=false;filt(%s).length" % L) != 2:
                bledy.append("od 4 szt.: po odznaczeniu wszystko")
            b.close()
    finally:
        p.unlink()
    assert not bledy, bledy


def test_niepelny_rozmiar_w_oknie():
    """Szybkie polecenie „zima r16” na prawdziwym silniku: pasek rozmiarów filtruje, oferta z opon dwóch rozmiarów
    trafia do silnika jako osobne pozycje z prawdziwymi rozmiarami (bez gwiazdek)."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("  (pominięty – brak Playwright)")
        return
    sys.path.insert(0, str(ROOT / "tests"))
    import test_oferty as T
    from oferty import silnik as S
    T._setup()
    db = T.DB + [T._p(7, "DĘBICA Z195/65 R16 FRIGO 2 92H", 40, 200.0, "DĘBICA", "FRIGO 2", "ZIMOWA", "BUDGET")]

    class Kat:
        def __call__(self, s):
            return None

        def wzorzec(self, wz, marki, sezony):
            return [dict(p) for p in db]
    stare = dict(S.KONTO)
    S.KONTO.update(katalog=Kat(), katalog_info=lambda: "z pliku", oddzialy=["Latex Wrocław"], oddzialy_dane=T.ODDZ, kto="T")
    oferty = []

    def handle(path, body):
        if path == "/api/offer":
            oferty.append(body)
        c, r = S.handle(path, body)
        return [c, r]
    html = (ROOT / "app/oferty/index.html").read_text(encoding="utf-8").replace(
        "<head>", "<head><script>window.alert=window.confirm=()=>true;window.pywebview={api:{call:async(p,b)=>{const r=await window.pyCall(p,b||null);"
        "return{code:r[0],body:r[1]}}}};</script>", 1)
    p = ROOT / "app/oferty/_test_js2.html"
    p.write_text(html, encoding="utf-8")
    bledy = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-sandbox"])
            pg = b.new_page()
            pg.expose_function("pyCall", handle)
            pg.on("pageerror", lambda e: bledy.append(str(e)))
            pg.goto(p.as_uri())
            pg.wait_for_timeout(800)
            pg.evaluate("$('#klient').value='Firma Test'")   # klient wpisany przed „Zrób ofertę” trafia do oferty (2026-12-22)
            pg.fill("#quick", "zima r16")
            pg.evaluate("quick()")
            pg.wait_for_timeout(1200)
            chips = pg.evaluate("[...document.querySelectorAll('#res .rozf button')].map(b=>b.textContent.trim())")
            assert len(chips) == 2 and any(c.startswith("205/55 R16") for c in chips), chips
            assert "R16 – wszystkie rozmiary" in pg.inner_text("#res")
            pg.evaluate("document.querySelector('#res .rozf button').click()")   # filtr: jeden rozmiar
            pg.wait_for_timeout(200)
            widoczne = pg.evaluate("new Set([...document.querySelectorAll('#res tr td:nth-child(3) b')].map(x=>x.textContent)).size")
            assert widoczne == 1, widoczne
            pg.evaluate("document.querySelector('#res .rozf button.on').click()")   # zdjęcie filtra
            pg.wait_for_timeout(200)
            pg.evaluate("""(()=>{const ks=[...document.querySelectorAll('#res .pick')];const roz=new Set();for(const k of ks){
                const r=k.closest('tr').children[2].textContent;if(!roz.has(r)){roz.add(r);k.click()}}})()""")
            pg.evaluate("offer()")
            pg.wait_for_timeout(1500)
            oferta_byla = pg.evaluate("$('#outCard').style.display!=='none'")
            stary_oid = pg.evaluate("OID")
            pg.fill("#quick", "zima r16")   # nowe szybkie polecenie czyści poprzednią ofertę (2026-11-18)
            pg.evaluate("quick()")
            pg.wait_for_timeout(1200)
            po = pg.evaluate("[$('#outCard').style.display, SEL.size, OID, $('#quick').value, $('#klient').value]")
            b.close()
    finally:
        p.unlink()
        S.KONTO.clear(); S.KONTO.update(stare)
    assert not bledy, bledy
    assert oferty, "brak wywołania oferty"
    assert oferty[0]["klient"] == "Firma Test" and po[4] == "", (oferty[0]["klient"], po)   # a po gotowej ofercie następna zaczyna bez klienta
    assert oferta_byla and po[:2] == ["none", 0] and po[2] != stary_oid and po[3] == "zima r16", po
    o = oferty[-1]
    assert sorted(v["rozmiar"] for v in o["pojazdy"]) == ["195/65 R16", "205/55 R16"], o["pojazdy"]
    assert sorted(o["wybor"]) == ["195/65 R16", "205/55 R16"] and all("*" not in k for k in o["sel"]), o




def test_szukanie_zamowienia_po_fakturze():
    """2026-11-18: w „Zrealizowanych” wyszukiwarka znajduje zamówienie po numerze faktury i numerze obcym."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("  (pominięty – brak Playwright)")
        return
    z = {"nr": "25354046318", "nr_erp": "000734816/26", "nr_zew": "zamowienie jakubczyk", "status": 6, "status_txt": "Zrealizowane",
         "data": "2026-11-17", "kto": "Detal Wrocław", "zamowil": "", "magazyn": "Ruda Śląska", "odbiorca": "", "dostawa": {},
         "komentarz": "", "pozycje": [], "faktury": ["CH0461690/26"], "netto": 1108.8, "szt": 4, "do_wydania": 0}
    odp = {"/api/cfg": {"zamowienia": True, "admin": True, "oddzialy": [], "oddzialy_dane": {}, "premium": [], "progi": []},
           "/api/zamkniete": {"zamowienia": [z], "faktur": 1, "od": "2026-11-16", "do": "2026-11-18", "czas": "10:00"},
           "/api/zamowienia": {"zamowienia": [], "czas": "10:00"}}
    mock = ("window.alert=window.confirm=window.prompt=()=>true;const ODP=%s;window.pywebview={api:{call:async(p,b)=>"
            "({code:200,body:ODP[Object.keys(ODP).find(k=>p.startsWith(k))]||{}})}};" % json.dumps(odp))
    html = (ROOT / "app/oferty/index.html").read_text(encoding="utf-8").replace("<head>", "<head><script>" + mock + "</script>", 1)
    p = ROOT / "app/oferty/_test_js2.html"
    p.write_text(html, encoding="utf-8")
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-sandbox"])
            pg = b.new_page()
            pg.goto(p.as_uri())
            pg.wait_for_timeout(500)
            pg.evaluate("openZam()")
            pg.wait_for_timeout(300)
            pg.evaluate("zTab(document.querySelector('.zt[data-t=h]'))")
            pg.wait_for_timeout(500)
            wyn = {}
            for q in ("CH0461690/26", "ch0461690", "jakubczyk", "000734816"):
                pg.evaluate("q=>{$('#zq').value=q;zDraw()}", q)
                wyn[q] = pg.evaluate("document.querySelectorAll('#zL .zk').length")
            b.close()
    finally:
        p.unlink()
    assert all(v == 1 for v in wyn.values()), wyn


def test_pamiec_pol_numery_uwagi():
    """2026-11-20: pola „Numery i uwagi” podpowiadają z historii i zapamiętują po udanym zamówieniu (localStorage)."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("  (pominięty – brak Playwright)")
        return
    odp = {"/api/cfg": {"zamawianie": True, "oferty": True, "admin": True, "oddzialy": [], "oddzialy_dane": {}, "premium": [], "progi": []},
           "/api/koszyk/adresy": {"adresy": []}, "/api/koszyk/odswiez": {"pozycje": [], "czas": "10:00"}}
    mock = ("window.alert=window.confirm=window.prompt=()=>true;const ODP=%s;window.pywebview={api:{call:async(p,b)=>"
            "({code:200,body:ODP[Object.keys(ODP).find(k=>p.startsWith(k))]||{}})}};" % json.dumps(odp))
    html = (ROOT / "app/oferty/index.html").read_text(encoding="utf-8").replace("<head>", "<head><script>" + mock + "</script>", 1)
    p = ROOT / "app/oferty/_test_js3.html"
    p.write_text(html, encoding="utf-8")
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-sandbox"])
            pg = b.new_page()
            pg.goto(p.as_uri())
            pg.wait_for_timeout(400)
            pg.evaluate("openKosz()")
            pg.wait_for_timeout(200)
            # historia w pamięci -> podpowiedź po wpisaniu fragmentu
            pg.evaluate("localStorage.setItem('oferty_pola_hist',JSON.stringify({opis:['DW 912AC','DW 7KT55'],nr:[],uw:[]}))")
            pg.fill("#kOpis", "912")
            pg.wait_for_timeout(150)
            podp = pg.eval_on_selector_all("#kNumUw .khac.on .it .t", "els=>els.map(e=>e.textContent)")
            assert podp == ["DW 912AC"], podp
            # klik w podpowiedź wypełnia pole
            pg.eval_on_selector("#kNumUw .khac.on .it .t", "e=>e.dispatchEvent(new MouseEvent('mousedown',{bubbles:true}))")
            assert pg.input_value("#kOpis") == "DW 912AC"
            # zapamiętywanie: dedup (bez względu na wielkość liter), najnowsze na górze, limit 20
            wynik = pg.evaluate("""()=>{localStorage.removeItem('oferty_pola_hist');
              for(let i=0;i<25;i++)khRemember('nr','NR'+i);
              khRemember('nr','nr3');            // duplikat (inna wielkość liter) -> na górę, bez powtórki
              const a=khLoad().nr;return [a.length,a[0],a.filter(x=>x.toUpperCase()==='NR3').length]}""")
            assert wynik == [20, "nr3", 1], wynik
            b.close()
    finally:
        p.unlink()


def test_faktura_bez_subkonta_widoczna_przy_filtrze_oddzialu():
    """2026-11-20: faktury bez przypisanego oddziału (tylko z faktury / bez zamówienia) nie trafiają pod wybrany
    oddział (xPartner nie oddaje kodu odbiorcy przez API) – widać je dopiero pod „wszystkie subkonta”."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("  (pominięty – brak Playwright)")
        return
    def zam(nr, nr_erp, kto, faktura, netto, zfakt=False, bez=False, status=6, txt="Zrealizowane", mag=""):
        z = {"nr": nr, "nr_erp": nr_erp, "nr_zew": "", "status": status, "status_txt": txt, "data": "2026-11-20",
             "kto": kto, "zamowil": "", "magazyn": mag, "odbiorca": "", "dostawa": {}, "komentarz": "",
             "pozycje": [], "faktury": [faktura], "netto": netto, "szt": 4, "do_wydania": 0}
        if zfakt:
            z["z_faktury"] = True
        if bez:
            z["bez_zamowienia"] = True
        return z
    z_wroc = zam("25354046400", "000740000/26", "Detal Wrocław", "CH0460000/26", 100)          # potwierdzony Wrocław
    z_tylko = zam("", "000747670/26", "", "CH0469205/26", 1778.68, zfakt=True, status=0, txt="tylko z faktury")
    z_bez = zam("", "", "", "CH0470167/26", 999, zfakt=True, bez=True, status=0, txt="faktura bez zamówienia", mag="Opole")
    odp = {"/api/cfg": {"zamawianie": True, "oferty": True, "admin": True, "oddzialy": [], "oddzialy_dane": {}, "premium": [], "progi": []},
           "/api/zamkniete": {"zamowienia": [z_wroc, z_tylko, z_bez], "faktur": 3, "od": "2026-11-18", "do": "2026-11-20", "czas": "12:00"},
           "/api/zamowienia": {"zamowienia": [], "czas": "12:00"}}
    mock = ("window.alert=window.confirm=window.prompt=()=>true;const ODP=%s;window.pywebview={api:{call:async(p,b)=>"
            "({code:200,body:ODP[Object.keys(ODP).find(k=>p.startsWith(k))]||{}})}};" % json.dumps(odp))
    html = (ROOT / "app/oferty/index.html").read_text(encoding="utf-8").replace("<head>", "<head><script>" + mock + "</script>", 1)
    p = ROOT / "app/oferty/_test_js4.html"
    p.write_text(html, encoding="utf-8")
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-sandbox"])
            pg = b.new_page()
            pg.goto(p.as_uri())
            pg.wait_for_timeout(400)
            pg.evaluate("openZam()")
            pg.wait_for_timeout(200)
            pg.evaluate("zTab(document.querySelector('.zt[data-t=h]'))")
            pg.wait_for_timeout(500)
            def tekst():
                return " || ".join(pg.eval_on_selector_all("#zL .zk .h", "els=>els.map(e=>e.textContent)"))
            pg.select_option("#zkto", label="Detal Wrocław")
            pg.wait_for_timeout(150)
            t = tekst()
            assert "000740000/26" in t, t                                       # potwierdzony Wrocław widoczny
            assert "000747670/26" not in t, ("faktura bez oddzialu nie pod Wroclawiem", t)
            assert "CH0470167/26" not in t, ("faktura bez zamowienia (Opole) nie pod Wroclawiem", t)
            pg.select_option("#zkto", value="")   # wszystkie subkonta
            pg.wait_for_timeout(150)
            t2 = tekst()
            assert "000747670/26" in t2 and "CH0470167/26" in t2, ("nieprzypisane faktury widoczne pod wszystkie subkonta", t2)
            b.close()
    finally:
        p.unlink()


def test_bydgoszcz_48h_w_koszyku_i_zamowieniach():
    """2026-11-21: koszyk prognozuje dostawę z Bydgoszczy (pewne/może), potwierdzenie i otwarte zamówienia pokazują 48 h."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("  (pominięty – brak Playwright)")
        return
    otw = {"nr": "25354046500", "nr_erp": "000750000/26", "nr_zew": "", "status": 3, "status_txt": "W realizacji", "data": "2026-11-21",
           "kto": "Detal Wrocław", "zamowil": "", "magazyn": "Bydgoszcz", "odbiorca": "", "dostawa": {}, "komentarz": "",
           "pozycje": [], "faktury": [], "netto": 100, "szt": 4, "do_wydania": 4}
    odp = {"/api/cfg": {"zamawianie": True, "oferty": True, "admin": True, "oddzialy": [], "oddzialy_dane": {}, "premium": [], "progi": []},
           "/api/zamowienia": {"zamowienia": [otw], "czas": "08:00"}}
    mock = ("window.alert=window.confirm=window.prompt=()=>true;const ODP=%s;window.pywebview={api:{call:async(p,b)=>"
            "({code:200,body:ODP[Object.keys(ODP).find(k=>p.startsWith(k))]||{}})}};" % json.dumps(odp))
    html = (ROOT / "app/oferty/index.html").read_text(encoding="utf-8").replace("<head>", "<head><script>" + mock + "</script>", 1)
    p = ROOT / "app/oferty/_test_js5.html"
    p.write_text(html, encoding="utf-8")
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-sandbox"])
            pg = b.new_page()
            pg.goto(p.as_uri())
            pg.wait_for_timeout(400)
            w = pg.evaluate("""()=>[JSON.stringify(kDal({'Bydgoszcz':12},4)),JSON.stringify(kDal({'Bydgoszcz':50,'Czechowice-Dziedzice':50},4)),
               JSON.stringify(kDal({'Opole':50},4)),JSON.stringify(kDal({'Bydgoszcz':50,'Opole':2},4))]""")
            assert '"pewne":true' in w[0] and '"pewne":false' in w[1] and w[2] == "null" and '"pewne":true' in w[3], w
            # 50 = „50+”: przy 60 szt. nie wiemy, czy Czechowice wystarczą – tylko „może”; 49 to dokładna liczba
            w2 = pg.evaluate("""()=>[kDal({'Czechowice-Dziedzice':50,'Bydgoszcz':50},60).pewne,kDal({'Czechowice-Dziedzice':49,'Bydgoszcz':50},60).pewne,
               (CFG.bydgoszcz_dostawa='2 dni robocze',kDal({'Bydgoszcz':5},4).czas+'|'+dal48('Bydgoszcz'))]""")
            assert w2[0] is False and w2[1] is True and w2[2] == "2 dni robocze|2 dni robocze", w2
            pg.evaluate("delete CFG.bydgoszcz_dostawa")
            pg.evaluate("""()=>{KOSZ=[{id:1,nazwa:'A',ilosc:4},{id:2,nazwa:'B',ilosc:4},{id:3,nazwa:'C',ilosc:4}];
               const d=(id,m)=>({id,ok:true,nazwa:'Opona '+id,netto:100,brutto:123,netto_kat:100,stan:50,magazyny:m});
               KDANE={1:d(1,{'Bydgoszcz':12}),2:d(2,{'Bydgoszcz':50,'Czechowice-Dziedzice':50}),3:d(3,{'Opole':50})};kDraw()}""")
            kl = pg.inner_text("#kL")
            assert "1 pozycja (4 szt.) pojedzie co najmniej częściowo z magazynu Bydgoszcz" in kl and "może pójść z Bydgoszczy" in kl, kl
            assert pg.eval_on_selector_all("#kL tr.k48", "e=>e.length") == 1
            assert pg.eval_on_selector_all("#kL .bdg48", "e=>e.length") == 2   # znaczki w wierszach 1 (pewne) i 2 (może)
            pg.evaluate("openZam()")
            pg.wait_for_timeout(500)
            zl = pg.inner_text("#zL")
            assert "ok. 48 h" in zl, zl
            b.close()
    finally:
        p.unlink()


def test_historia_felg_bez_xss_i_whatsapp_bez_starego_pdf():
    """Recenzja 1.2.21: wpis felg w Historii z podrobionymi danymi nie wykonuje skryptu; zmiana oferty kasuje PDF do WhatsApp."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("  (pominięty – brak Playwright)")
        return
    zly = '<img src=x onerror="window.__XSS=1">'
    rec = {"typ_oferty": "felgi", "felgi_dane": [{"id": zly, "nazwa": zly, "stan": zly, "kod": zly}, {"id": 7, "nazwa": "OK", "stan": 4}],
           "opona": {"id": zly, "nazwa": zly}, "czujnik": {"id": 3, "nazwa": zly, "kod": zly}, "ilosc": 4, "rabat": {"f": zly}, "klient": zly}
    odp = {"/api/cfg": {"oddzialy": ["Latex Wrocław"], "zamawianie": True, "admin": False, "felgi_max": 3},
           "/api/history?id": rec, "/api/history": {"lista": [{"id": 5, "oid": "x", "owner": "", "typ": "felgi", "warianty": [], "kto": "a", "klient": zly, "pojazdy": ""}], "admin": False, "me": ""},
           "/api/felgi_oferta": {"propozycje": [{"nr": 1, "pozycje": [{"k": "felga", "nazwa": zly, "q": 4, "c": 1, "w": 4}], "razem": 4, "blad": ""}],
                                 "edycja": [{"id": zly, "k": "felga", "nr": 1, "nazwa": zly, "zakup": 1, "auto": 1, "cena": 1, "recznie": True}], "wymiany": [], "uwagi": []}}
    mock = ("window.alert=window.confirm=window.prompt=()=>true;const ODP=%s;window.pywebview={api:{call:async(p,b)=>"
            "({code:200,body:ODP[Object.keys(ODP).find(k=>p.startsWith(k))]||{}})}};" % json.dumps(odp))
    html = (ROOT / "app/oferty/index.html").read_text(encoding="utf-8").replace("<head>", "<head><script>" + mock + "</script>", 1)
    p = ROOT / "app/oferty/_test_js2.html"
    p.write_text(html, encoding="utf-8")
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-sandbox"])
            pg = b.new_page()
            bledy = []
            pg.on("pageerror", lambda e: bledy.append(str(e)))
            pg.goto(p.as_uri())
            pg.wait_for_timeout(500)
            pg.evaluate("openHist()")
            pg.wait_for_timeout(300)
            pg.evaluate("restoreHist(5)")
            pg.wait_for_timeout(800)
            assert pg.evaluate("window.__XSS") is None, "XSS z Historii ofert felg"
            assert pg.evaluate("FWS.length") == 1 and pg.evaluate("FOPS.length") == 0
            pg.evaluate("FPDF='stary.pdf';fUst('il','3')")
            pg.wait_for_timeout(600)
            assert pg.evaluate("FPDF") == ""
            pg.evaluate("FPDF='stary.pdf';FOPS=[];fWybrane();fLicz()")
            pg.wait_for_timeout(400)
            assert pg.evaluate("FPDF") == "" and pg.evaluate("window.__XSS") is None
            b.close()
    finally:
        p.unlink()
    assert not bledy, bledy


def test_dobor_po_aucie_w_oknie():
    """2026-11-27: okno „Dobierz po aucie” (felgi i opony) – listy, rozmiary, szukanie felg z oceną, opony do szybkiego polecenia."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("  (pominięty – brak Playwright)")
        return
    zly = '<img src=x onerror="window.__XSS=1">'
    auto = {"nazwa": "VW Golf " + zly, "pcd": "5x112", "cb": 57.1, "gwint": "M14 x 1.5", "mocowanie": "Lug bolts", "moment": "140 Nm", "lata": "2019–2024",
            "kola": [{"oe": True, "przod": {"sred": 17.0, "szer": 7.5, "et": 51.0, "felga": "7.5Jx17 ET51", "opona": "225/45ZR17", "opona_txt": "225/45ZR17 91W", "cisn": 2.4},
                      "tyl": None, "zima": False, "rf": False, "xl": False, "stal": False}], "kola_opony": ["225/45 R17"]}
    mock = ("window.alert=window.confirm=window.prompt=()=>true;const AUTO=%s;window.pywebview={api:{call:async(p,b)=>{"
            "if(p.startsWith('/api/cfg'))return{code:200,body:{oddzialy:['Latex Wrocław'],felgi_max:3,mod_ceny:false}};"
            "if(p.startsWith('/api/auto')){const m=b.m;return{code:200,body:m==='by_model'?{auto:AUTO}:{lista:[{slug:'x1',name:m+' '+'%s'}]}}}"
            "if(p.startsWith('/api/felgi'))return{code:200,body:{lista:[{id:2,nazwa:'FELGA',sred:'17',szer:'7.5',pcd:'5x112',et:'51',otwor:'57.1',stan:8,cena:500,brutto_zak:400,ocena:'ok',ocena_txt:'pasuje fabrycznie',kod:'',producent:'X',model:''},"
            "{id:3,nazwa:'FELGA2',sred:'17',pcd:'5x108',stan:8,cena:400,brutto_zak:300,ocena:'nie',ocena_txt:'inny rozstaw',kod:'',producent:'X',model:''}],q:{ilosc:4},wzor:'w'}};"
            "if(p.startsWith('/api/quick'))return{code:200,body:{pojazdy:[{rozmiar:'225/45 R17',ilosc:4}],sezony:[],klasy:[],producenci:[]}};"
            "return{code:200,body:{}}}}};" % (json.dumps(auto), zly.replace("'", "\\'")))
    html = (ROOT / "app/oferty/index.html").read_text(encoding="utf-8").replace("<head>", "<head><script>" + mock + "</script>", 1)
    p = ROOT / "app/oferty/_test_js3.html"
    p.write_text(html, encoding="utf-8")
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-sandbox"])
            pg = b.new_page()
            bledy = []
            pg.on("pageerror", lambda e: bledy.append(str(e)))
            pg.goto(p.as_uri())
            pg.wait_for_timeout(500)
            for js in ("widok('f')", "aOtworz('f')", "$('#a_make').value='x1';aZmiana('make')", "$('#a_model').value='x1';aZmiana('model')",
                       "$('#a_year').value='x1';aZmiana('year')", "$('#a_mod').value='x1';aZmiana('mod')"):
                pg.evaluate(js)
                pg.wait_for_timeout(250)
            assert "225/45ZR17 91W" in pg.inner_text("#aWyn") and "140 Nm" in pg.inner_text("#aWyn")
            pg.evaluate("aFelgi(0)")
            pg.wait_for_timeout(500)
            assert pg.evaluate("$('#fq').value").startswith("5x112 R17")
            assert pg.evaluate("document.querySelectorAll('#fRes .fw').length") == 1   # niepasująca ukryta
            assert "pasuje fabrycznie" in pg.inner_text("#fRes")
            pg.evaluate("ATYLKO=false;fRender(true)")
            assert pg.evaluate("document.querySelectorAll('#fRes .fw').length") == 2
            pg.evaluate("fWybierz(2)")
            pg.wait_for_timeout(400)
            assert "Dobrane do" in pg.inner_text("#fOfAuto") and pg.evaluate("fCialo().auto_pdf") == 1
            assert pg.evaluate("document.body.classList.contains('bezCen')")   # bez uprawnienia do cen – pola cen ukryte
            assert pg.evaluate("[...document.querySelectorAll('#fEdit .cenaEd')].every(e=>getComputedStyle(e).display==='none')")
            pg.evaluate("aOtworz('o')")
            pg.wait_for_timeout(300)
            pg.evaluate("aWczytaj(0)")
            pg.wait_for_timeout(400)
            pg.evaluate("aOpony(0)")
            pg.wait_for_timeout(600)
            assert pg.evaluate("$('#quick').value").startswith("225/45 R17")
            assert pg.evaluate("window.__XSS") is None
            b.close()
    finally:
        p.unlink()
    assert not bledy, bledy


JPG8 = "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAAIAAgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDi6KKK+ZP3E//Z"   # prawdziwy JPEG 8x8


def test_zdjecia_felg_z_bazy_w_oknie():
    """2026-11-27: zdjęcia felg z bazy (data:image/jpeg), „zdjęcie wkrótce” dla niesprawdzonych, bez okna logowania;
    administrator widzi stan zdjęć w Ustawieniach → Felgi."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("  (pominięty – brak Playwright)")
        return
    jpg = JPG8
    f = lambda i: {"id": i, "nazwa": "FELGA %d" % i, "sred": "17", "szer": "7", "pcd": "5x112", "et": "45", "otwor": "57.1", "stan": 8,
                   "cena": 500, "brutto_zak": 400, "kod": "", "producent": "X", "model": "", "foto": "", "marki": []}
    odp = {"/api/cfg": {"oddzialy": ["Latex Wrocław"], "felgi_max": 3, "admin": True},
           "/api/felgi_zdjecia_pelne": {"zdjecia": {"1": [jpg, jpg]}},
           "/api/felgi_zdjecia": {"zdjecia": {"1": jpg, "3": ""}, "wkrotce": [2]},
           "/api/felgi_foto_stan": {"w_bazie": 1200, "sprawdzone": 1500, "trwa": True, "zrobione": 40, "wszystkie": 300, "start": True},
           "/api/felgi": {"lista": [f(1), f(2), f(3)], "q": {"ilosc": 4}, "zrodlo": ""}}
    mock = ("window.alert=window.confirm=window.prompt=()=>true;const ODP=%s;window.pywebview={api:{call:async(p,b)=>"
            "({code:200,body:ODP[Object.keys(ODP).sort((a,b)=>b.length-a.length).find(k=>p.startsWith(k))]||{}})}};" % json.dumps(odp))
    html = (ROOT / "app/oferty/index.html").read_text(encoding="utf-8").replace("<head>", "<head><script>" + mock + "</script>", 1)
    p = ROOT / "app/oferty/_test_js4.html"
    p.write_text(html, encoding="utf-8")
    bledy = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-sandbox"])
            pg = b.new_page()
            pg.on("pageerror", lambda e: bledy.append(str(e)))
            pg.goto(p.as_uri())
            pg.wait_for_timeout(500)
            pg.evaluate("widok('f')")
            pg.fill("#fq", "R17")
            pg.evaluate("fSzukaj()")
            pg.wait_for_timeout(900)
            assert pg.evaluate("document.querySelectorAll('#fRes img.ph').length") == 1
            assert pg.evaluate("document.querySelector('#fRes img.ph').src").startswith("data:image/jpeg")
            assert "zdjęcie wkrótce" in pg.inner_text("#fRes") and pg.inner_text("#fRes").count("zdjęcie wkrótce") == 1
            assert "zaloguj" not in pg.inner_text("#fMsg").lower() and "brak zdjęcia w xPartner" in pg.inner_text("#fRes")
            assert pg.evaluate("Object.keys(fCialo().fotos).length") == 0   # przeliczenie oferty bez zdjęć
            pg.evaluate("fWybierz(1)")
            pg.wait_for_timeout(300)
            pg.evaluate("fPelne()")
            pg.wait_for_timeout(300)
            assert pg.evaluate("fCialo(1).fotos[1].length") == 2   # do PDF pełne zdjęcia z bazy
            # 2026-11-27: zmiana oferty po zrobieniu PDF = nowa oferta (nowy numer), poprzednia zostaje w Historii
            o1 = pg.evaluate("fPoPdf();FOID")
            pg.evaluate("fLicz()")
            pg.wait_for_timeout(200)
            assert pg.evaluate("FOID") == o1   # bez zmian – ta sama oferta
            pg.evaluate("FIL=2;fLicz()")
            pg.wait_for_timeout(200)
            assert pg.evaluate("FOID") != o1 and not pg.evaluate("FZAP") and "NOWA oferta" in pg.evaluate("FNOWA_INFO")
            # 2026-12-02: uwagi dla klienta – ten sam układ co uwagi wewnętrzne (przycisk „Zapisz uwagi”)
            pg.fill("#fukl", "Montaż w cenie")
            pg.evaluate("fZapiszUkl()")
            pg.wait_for_timeout(300)
            assert pg.inner_text("#fuklMsg") == "✔ zapisane" and pg.evaluate("fCialo().uwagi_kl") == "Montaż w cenie"
            assert pg.evaluate("[...document.querySelectorAll('.uwbox')].every(b=>b.querySelector('textarea')&&[...b.querySelectorAll('button')].some(x=>x.textContent==='Zapisz uwagi'))")
            # 2026-12-02: oferta felg z Historii (bez wyszukiwania) – zdjęcia dociągane z bazy przed PDF
            pg.evaluate("FZDJ.clear();FPEL={}")
            pg.evaluate("fPelne()")
            pg.wait_for_timeout(300)
            assert pg.evaluate("FWS.length>0 && FWS.every(f=>FZDJ.has(+f.id))") and pg.evaluate("fCialo(1).fotos[FWS[0].id].length") >= 1
            # 2026-12-09: grafika na Facebooka z oferty felg – edytor, każdy element do zmiany, rysunek bez błędów
            pg.evaluate("""FR={propozycje:[{nr:1,razem:9123.5,blad:'',warianty:[{op:1,razem:9123.5},{op:2,razem:8800}]},{nr:2,razem:7000,blad:'',warianty:[{op:1,razem:7000},{op:2,razem:6900}]}],
              opony:[{nr:1,id:101,nazwa:'MICHELIN X',krotka:'MICHELIN Pilot Alpin 5',rozmiar:'245/40 R19',sezon:'Zimowa'},{nr:2,id:102,nazwa:'CONTI',krotka:'CONTINENTAL TS870P',rozmiar:'245/40 R19',sezon:'Zimowa'}]};
              FWS=[Object.assign({},FWS[0],{id:FWS[0].id,sred:'19'}),Object.assign({},FWS[0],{id:999,nazwa:'GMP SPARTA 8X19 5X112 ET39 CZARNY',sred:'19'})];FOPS=[{id:101,nazwa:'MICHELIN X'},{id:102,nazwa:'CONTI'}];GR=null""")
            if True:
                pg.evaluate("grOtworz()")
                pg.wait_for_timeout(500)
                assert pg.evaluate("grdlg.open") and pg.evaluate("GR.kpl.length") >= 1 and pg.evaluate("/zł$/.test(GR.kpl[0].cena)")
                for t in ("zima", "lato", "calo", "jasne"):
                    pg.evaluate("t=>{GR.tlo=t;grRys()}", t)
                pg.fill("#grForm textarea", "Super\nkoła")
                assert pg.evaluate("GR.tytul") == "Super\nkoła"
                assert pg.evaluate("grZl(12304.4)") == "12 304 zł" and pg.evaluate("grZl(999)") == "999 zł"
                assert len(pg.evaluate("$('#grCv').toDataURL('image/png')")) > 20000   # coś narysowane
                assert pg.evaluate("GR.kpl[0].cena") == "9 124 zł" and pg.evaluate("GR.kpl[0].l2") == "MICHELIN Pilot Alpin 5 · 245/40 R19"
                assert pg.evaluate("GR.kpl[1].l1") == "GMP SPARTA 8X19 CZARNY"
                pg.evaluate("grK(0,'op',1)")
                assert pg.evaluate("GR.kpl[0].cena") == "8 800 zł" and "CONTINENTAL" in pg.evaluate("GR.kpl[0].l2")
                # zmiana tła zmienia teksty sezonu, o ile nie były poprawiane ręcznie
                pg.evaluate("GR.tlo='zima';grF('tlo','lato')")
                assert pg.evaluate("GR.tytul") == "Super\nkoła" and "letnich" in pg.evaluate("GR.kpl[0].nag")
                # bardzo długie teksty – nic nie wychodzi poza grafikę (licznik rysowań poza 0..1080 × 0..1350)
                poza = pg.evaluate("""()=>{const c=$('#grCv').getContext('2d'),o=c.fillText.bind(c);let zle=0;
                  c.fillText=(t,x,y)=>{const w=c.measureText(t).width,a=c.textAlign,l=a==='center'?x-w/2:a==='right'?x-w:x;if(l<-1||l+w>1081||y<0||y>1351)zle++;o(t,x,y)};
                  const D='X'.repeat(240),S=('Bardzo długi tekst ').repeat(14);for(const k of ['sez','tytul','haslo','dla','dlaEt','odEt','odCena','odPod','stN','stA','stTel'])GR[k]=k==='tytul'?S+'\\n'+D+'\\n'+S:D;
                  GR.kpl.forEach(k=>{for(const q of ['nag','roz','l1','l2','cena','pod'])k[q]=S});GR.ik.forEach(i=>i.t=S);grRys();delete c.fillText;return zle}""")
                assert poza == 0, poza
                # zmiany zostają po zamknięciu i ponownym otwarciu tej samej oferty
                pg.evaluate("GR.haslo='MOJE';grdlg.close();grOtworz()")
                pg.wait_for_timeout(300)
                assert pg.evaluate("GR.haslo") == "MOJE"
                # dołożona felga po otwarciu grafiki – nowy komplet w grafice, teksty użytkownika zostają (zgłoszenie 2026-12-09)
                pg.evaluate("""grdlg.close();FWS.push(Object.assign({},FWS[1],{id:998,nazwa:'MAK STOCKHOLM 8X19 SILVER'}));
                  FR.propozycje.push({nr:3,razem:6500,blad:'',warianty:[{op:1,razem:6500},{op:2,razem:6400}]});grOtworz()""")
                pg.wait_for_timeout(300)
                assert pg.evaluate("GR.kpl.length") == 3 and pg.evaluate("GR.haslo") == "MOJE" and "MAK" in pg.evaluate("GR.kpl[2].l1")
                # obrót i szerokość felgi (prostowanie zdjęcia pod kątem)
                assert "Obrót" in pg.inner_text("#grForm") and "Szerokość" in pg.inner_text("#grForm")
                pg.evaluate("grK(0,'rot',12);grK(0,'sx',1.2)");assert pg.evaluate("GR.kpl[0].rot") == 12
                pg.evaluate("grK(0,'t3',25);grRys()");assert "Obrót 3D" in pg.inner_text("#grForm")
                pg.evaluate("grK(0,'rot',0);grK(0,'sx',1);grK(0,'t3',0)")
                # lupa podglądu: kółko myszy przybliża, dwuklik wraca; zapis PNG bez zmian (zawsze pełna grafika)
                pg.hover("#grLupa");pg.mouse.wheel(0,-300);pg.wait_for_timeout(200)
                assert pg.evaluate("GRL.z") > 1 and "scale" in pg.evaluate("$('#grCv').style.transform")
                pg.dblclick("#grLupa");assert pg.evaluate("GRL.z") == 1
                # zdjęcie opony z bazy przy kole (można wyłączyć)
                pg.evaluate("GROPZ[101]=[$('#grCv').toDataURL('image/jpeg')];grForm();grRys()")
                assert "zdjęcie opony" in pg.inner_text("#grForm")
                # obce zdjęcie (nie z bazy) nie blokuje zapisu PNG
                assert pg.evaluate("grObraz('https://example.com/x.jpg')") is None
                pg.evaluate("grdlg.close()")
            # 2026-12-01: do 3 opon w ofercie felg – macierz felgi × opony
            pg.evaluate("FOPS=[{id:11,nazwa:'OPONA A'},{id:12,nazwa:'OPONA B'}];fWybrane()")
            assert pg.evaluate("fCialo().opony.map(o=>o.id).join()") == "11,12" and pg.evaluate("fCialo().opona.id") == 11
            assert pg.inner_text("#fo_opB") == "＋ Dodaj oponę do porównania" and "OPONA B" in pg.inner_text("#fo_opW")
            pg.evaluate("fUlDraw({propozycje:[{nr:1,razem:100,blad:'',warianty:[{op:1,razem:100},{op:2,razem:180}]}]});fSumDraw({propozycje:[{nr:1,razem:100,blad:'',ostrz:'',pozycje:[],warianty:[{op:1,razem:100},{op:2,razem:180}]}]})")
            assert "Wybierz felgę i oponę – 2 komplety" in pg.inner_text("#fUl") and "Zestaw A2" in pg.inner_text("#fSum")
            pg.evaluate("FOPS.push({id:13,nazwa:'C'});fWybrane()")
            assert not pg.is_visible("#fo_opB")   # najwyżej 3 opony
            pg.evaluate("fUsunOpone(0)")
            assert pg.evaluate("FOPS.map(o=>o.id).join()") == "12,13"
            # 2026-12-01: kilka opon naraz – kratki w trybie wyboru opon do felg (łącznie do 3)
            pg.evaluate("FOPS=[];RES={potrzeba:{'205/55 R16':4},wyniki:{'205/55 R16':{wszystkie:[1,2,3,4].map(i=>({id:i,nazwa:'OP'+i,model:'M'+i,producent:'P',netto:100,cena_brutto:150,brutto_zak:120,ilosc:20,ok_stan:true,homol:[]}))}}};fWybierzOpony()")
            assert pg.evaluate("document.querySelectorAll('#res input[onchange^=fTogOp]').length") == 4
            pg.evaluate("[1,2,3].forEach(i=>{const c=document.createElement('input');c.type='checkbox';c.checked=true;fTogOp(c,i)})")
            c4 = pg.evaluate("(()=>{const c=document.createElement('input');c.type='checkbox';c.checked=true;fTogOp(c,4);return c.checked})()")
            assert not c4 and pg.inner_text("#kbDod") == "➕ Dodaj zaznaczone do felg (3)"
            pg.evaluate("fDodajZaznaczone()")
            assert pg.evaluate("FOPS.map(o=>o.id).join()") == "1,2,3" and pg.evaluate("KOMPLET") == "" and pg.evaluate("FSELO.size") == 0
            pg.evaluate("FOPS=[{id:1,nazwa:'OP1'}];fWybierzOpony();(()=>{const c=document.createElement('input');c.type='checkbox';c.checked=true;fTogOp(c,2)})();fDodajOpone(3)")
            assert pg.evaluate("FOPS.map(o=>o.id).join()") == "1,3,2"
            pg.evaluate("FOPS=[];RES=null;fWybrane()")
            pg.evaluate("openCfg()")
            pg.wait_for_timeout(500)
            t = pg.inner_text("#fotoBox")
            assert "1200" in t.replace("\xa0", "").replace(" ", "") and "40" in t and "300" in t
            b.close()
    finally:
        p.unlink()
    assert not bledy, bledy


def test_zdjecia_felg_po_kilku_wyszukiwaniach():
    """Recenzja 1.2.29: po kilku wyszukiwaniach (setki felg) zdjęcia widocznych felg nie znikają z pamięci okna."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("  (pominięty – brak Playwright)")
        return
    jpg = JPG8
    mock = ("window.alert=window.confirm=window.prompt=()=>true;const J='%s';const f=i=>({id:i,nazwa:'FELGA '+i,sred:'17',szer:'7',pcd:'5x112',et:'45',otwor:'57.1',stan:8,cena:500,brutto_zak:400,kod:'',producent:'X',model:'',foto:'',marki:[]});"
            "window.pywebview={api:{call:async(p,b)=>{if(p.startsWith('/api/cfg'))return{code:200,body:{oddzialy:['Latex Wrocław'],felgi_max:3,felgi_na_stronie:200}};"
            "if(p.startsWith('/api/felgi_zdjecia'))return{code:200,body:{zdjecia:Object.fromEntries(b.ids.map(i=>[i,J])),wkrotce:[]}};"
            "if(p.startsWith('/api/felgi')){const [a,n]=b.q.split(' ').map(Number);return{code:200,body:{lista:Array.from({length:n},(_,k)=>f(a+k)),q:{ilosc:4},zrodlo:''}}}"
            "return{code:200,body:{}}}}};" % jpg)
    html = (ROOT / "app/oferty/index.html").read_text(encoding="utf-8").replace("<head>", "<head><script>" + mock + "</script>", 1)
    p = ROOT / "app/oferty/_test_js5.html"
    p.write_text(html, encoding="utf-8")
    bledy = []
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-sandbox"])
            pg = b.new_page()
            pg.on("pageerror", lambda e: bledy.append(str(e)))
            pg.goto(p.as_uri())
            pg.wait_for_timeout(400)
            pg.evaluate("widok('f');FPOK=200")
            for q, n in (("100000 200", 200), ("200000 200", 200), ("10 60", 60), ("5000 200", 200), ("300000 200", 200), ("10 60", 60)):
                pg.fill("#fq", q)
                pg.evaluate("fSzukaj()")
                pg.wait_for_function("!FZDJ_TRWA&&FL.length===%d&&document.querySelectorAll('#fRes .fw').length>0&&document.querySelectorAll('#fRes img.ph').length===document.querySelectorAll('#fRes .fw').length" % n, timeout=20000)
            assert pg.evaluate("FZDJ.size") <= 600
            b.close()
    finally:
        p.unlink()
    assert not bledy, bledy


def test_koszyk_i_zamowienia_wg_oddzialu():
    """2026-12-18: koszyk ma oddział oferty (konto xPartner i adres), nie miesza oddziałów; Zamówienia mają przełącznik oddziału."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("  (pominięty – brak Playwright)")
        return
    od = ["Latex Wrocław", "Latex Opole", "Stangum Opole"]
    odp = {"/api/cfg": {"zamawianie": True, "zamowienia": True, "oferty": True, "admin": False, "oddzialy": od,
                        "oddzialy_dane": {o: {"nazwa": o, "adres": "x", "tel": "1"} for o in od}, "premium": [], "progi": []},
           "/api/koszyk/odswiez": {"pozycje": [], "czas": "10:00"}, "/api/koszyk/adresy": {"adresy": []},
           "/api/zamkniete": {"zamowienia": [], "faktur": 0, "od": "2026-12-01", "do": "2026-12-18", "czas": "10:00"},
           "/api/zamowienia": {"zamowienia": [], "czas": "10:00"}}
    mock = ("window.ALERTY=[];window.WYW=[];window.alert=m=>ALERTY.push(m);window.confirm=window.prompt=()=>true;const ODP=%s;"
            "window.pywebview={api:{call:async(p,b)=>{WYW.push([p,b||null]);return {code:200,body:ODP[Object.keys(ODP).find(k=>p.startsWith(k))]||{}}}}};"
            % json.dumps(odp))
    html = (ROOT / "app/oferty/index.html").read_text(encoding="utf-8").replace("<head>", "<head><script>" + mock + "</script>", 1)
    p = ROOT / "app/oferty/_test_js_odd.html"
    p.write_text(html, encoding="utf-8")
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-sandbox"])
            pg = b.new_page()
            pg.goto(p.as_uri())
            pg.wait_for_timeout(500)
            w = pg.evaluate("""(async()=>{localStorage.clear();KOSZ=[];
              OODD='Stangum Opole';kDodaj(1,4,'A');const o1=kOdd().o;
              OODD='Latex Opole';kDodaj(2,4,'B');const n=kLs(KK,[]).length,al=ALERTY.length;
              WYW.length=0;await openKosz();await new Promise(r=>setTimeout(r,300));
              const kb=WYW.filter(x=>x[0].startsWith('/api/koszyk')).map(x=>x[1]&&x[1].oddzial);kdlg.close();
              KOSZ=[];kSave();const po=kOdd().o;
              OODD='Latex Opole';WYW.length=0;openZam();await new Promise(r=>setTimeout(r,300));
              const z0=ZODD,przyc=document.querySelectorAll('#zOdd button').length,u1=WYW.map(x=>x[0]).filter(x=>x.startsWith('/api/zam'));
              WYW.length=0;zOddZmien('Stangum Opole');await new Promise(r=>setTimeout(r,300));
              const u2=WYW.map(x=>x[0]).filter(x=>x.startsWith('/api/zam'));zdlg.close();
              return {o1,n,al,kb,po,z0,przyc,u1,u2}})()""")
            b.close()
    finally:
        p.unlink()
    assert w["o1"] == "Stangum Opole" and w["n"] == 1 and w["al"] == 1, w          # drugi oddział odrzucony
    assert w["kb"] and all(x == "Stangum Opole" for x in w["kb"]), w              # koszyk pyta konto oddziału koszyka
    assert w["po"] == "", w                                                        # pusty koszyk = bez oddziału
    assert w["z0"] == "Latex Opole" and w["przyc"] == 3, w
    assert w["u1"] and all("oddzial=Latex%20Opole" in u for u in w["u1"]), w
    assert w["u2"] and all("oddzial=Stangum%20Opole" in u for u in w["u2"]), w


def test_powiadom_serwis():
    """2026-12-19: „Powiadom serwis” – okno z danymi oferty, podgląd tekstu, wysyłka z oddziałem oferty."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("  (pominięty – brak Playwright)")
        return
    od = ["Latex Wrocław", "Stangum Opole"]
    odp = {"/api/cfg": {"zamawianie": True, "oferty": True, "oferty_pow": True, "admin": False, "oddzialy": od,
                        "oddzialy_dane": {o: {"nazwa": o} for o in od}, "premium": [], "progi": []}, "/api/powiadom": {"ok": True},
           "/api/history": {"lista": [{"id": 1, "oid": "o1", "owner": "michal@x", "kto": "Michał", "data": "", "warianty": [], "status": "nowa"},
                                      {"id": 2, "oid": "o2", "owner": "ja@x", "kto": "Ja", "data": "", "warianty": [], "status": "nowa"}],
                            "admin": False, "me": "ja@x"}}
    mock = ("window.ALERTY=[];window.WYW=[];window.alert=m=>ALERTY.push(m);window.confirm=()=>true;const ODP=%s;"
            "window.pywebview={api:{call:async(p,b)=>{WYW.push([p,b||null]);return {code:200,body:ODP[Object.keys(ODP).find(k=>p.startsWith(k))]||{}}}}};"
            % json.dumps(odp))
    html = (ROOT / "app/oferty/index.html").read_text(encoding="utf-8").replace("<head>", "<head><script>" + mock + "</script>", 1)
    p = ROOT / "app/oferty/_test_js_pow.html"
    p.write_text(html, encoding="utf-8")
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--no-sandbox"])
            pg = b.new_page()
            bledy = []
            pg.on("pageerror", lambda e: bledy.append(str(e)))
            pg.goto(p.as_uri())
            pg.wait_for_timeout(500)
            w = pg.evaluate("""(async()=>{OODD='Stangum Opole';ULS=[{id:1,nazwa:'OPTIMO 205/55 R16',cena:230,szt:4}];OID='o9';
              $('#klient').value='Jan K';drawUl();drawKz();const widac=$('#powO').style.display!=='none';
              powOtworz('o');const tow=$('#pw_towar').value;
              await powWyslij();const blad=$('#powMsg').textContent;   // bez terminu – nie wysyła
              $('#pw_termin').value='pon 10:00';$('#pw_rej').value='OP 1';powPodglad();const pod=$('#powPodglad').textContent;
              await powWyslij();const wys=WYW.filter(x=>x[0]==='/api/powiadom').map(x=>x[1]);
              await histZPowiadomienia({oid:'o1',szukaj:'OP 1'});const hl=HL.map(h=>h.oid);
              return {widac,tow,blad,pod,wys,hl}})()""")
            b.close()
    finally:
        p.unlink()
    assert not bledy, bledy
    assert w["widac"] and w["tow"] == "OPTIMO 205/55 R16 · 4 szt.", w
    assert "termin" in w["blad"].lower(), w
    assert w["pod"].startswith("✅ ZAMÓWIONE + UMÓWIONY – Stangum Opole: OP 1 · Jan K"), w
    assert len(w["wys"]) == 1 and w["wys"][0]["oddzial"] == "Stangum Opole" and w["wys"][0]["oid"] == "o9", w
    assert w["hl"] == ["o1"], w   # „Otwórz w Ofertach”: oferta kolegi po identyfikatorze, nie tylko „moje”


if __name__ == "__main__":
    test_okna_ofert_bez_bledow_js()
    test_niepelny_rozmiar_w_oknie()
    test_szukanie_zamowienia_po_fakturze()
    test_koszyk_i_zamowienia_wg_oddzialu()
    test_powiadom_serwis()
    test_pamiec_pol_numery_uwagi()
    test_faktura_bez_subkonta_widoczna_przy_filtrze_oddzialu()
    test_bydgoszcz_48h_w_koszyku_i_zamowieniach()
    test_historia_felg_bez_xss_i_whatsapp_bez_starego_pdf()
    test_dobor_po_aucie_w_oknie()
    test_zdjecia_felg_z_bazy_w_oknie()
    test_zdjecia_felg_po_kilku_wyszukiwaniach()
    print("Okna Ofert bez błędów JS")

