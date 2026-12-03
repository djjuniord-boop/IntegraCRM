/**
 * DEPOZYT ↔ arkusz Google (Apps Script). Wklej w arkuszu: Rozszerzenia → Apps Script → Kod.gs.
 *
 * Arkusz → program: zmiana komórki (checkbox PRZYWIEZIONE, NR, LOK, marka, ilość, sezon, uwagi, komentarz)
 *   od razu idzie do bazy funkcją depozyt_zmien – jak w programie, z wpisem w historii.
 *   Nowy wiersz (NR + LOK, bez ID) → depozyt_dodaj.
 * Program → arkusz: baza od razu wysyła każdą zmianę do aplikacji internetowej tego skryptu (doPost, klucz),
 *   a co minutę – na wszelki wypadek – pobierane są pozycje zmienione od ostatniej synchronizacji (`zmieniono`).
 *
 * Zakładka „Arkusz1” (stary układ spisu) też jest połączona w obie strony: wpis w komórce → program,
 *   pokolorowanie wiersza na czerwono → przywiezione (wyzwalacz „Przy zmianie” + sprawdzenie co minutę),
 *   nowy wiersz (NR + LOK) → nowa pozycja. Ukryta kolumna J = ID. Przed pierwszą przebudową kopia „archiwum”.
 * Usunięcie wiersza albo wyczyszczenie w nim numeru i lokalizacji (w DEPOZYT albo w Arkusz1) = usunięcie pozycji w programie (ukrycie, z historią, do przywrócenia
 *   w programie: „Usunięte”). Więcej niż LIMIT_USUN naraz → wiersze wracają (ochrona przed pomyłką).
 *
 * Konto: osobne konto programu z modułem „depozyt” i oddziałem (np. „Arkusz Google”). E-mail i hasło wpisuje
 * właściciel w menu Depozyt → Ustawienia połączenia (zapisują się we właściwościach skryptu, nie w arkuszu).
 * Bez haseł i danych klientów w tym pliku – jest w publicznym repozytorium.
 */
var URL = 'https://nlrwulrtaocuemfmlfav.supabase.co';
var ANON = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im5scnd1bHJ0YW9jdWVtZm1sZmF2Iiwi' +
           'cm9sZSI6ImFub24iLCJpYXQiOjE3OTE4ODY2NTYsImV4cCI6MjEwNzQ2MjY1Nn0.F6Qd7vvYuDZs4Opt_4dnOPmPpsKB8rzAZ5iF47h6gtk';
var ARKUSZ = 'DEPOZYT';
var PODGLAD = 'Arkusz1';
var PODGLAD_NAGL = ['NR REJ.', 'LOK', 'MARKA', 'MARKA', 'ILOŚĆ', 'SEZON', 'UWAGI', 'KOMENTARZ', 'DATA I GODZINA', 'ID', 'STAN'];
var A1_ID = 10, A1_STAN = 11;   // ukryte: ID pozycji i ostatni zapisany stan „przywiezione” (do wykrywania koloru)
var LIMIT_USUN = 10;   // tyle pozycji naraz można usunąć w arkuszu
var POLE_A1 = {1: 'nr', 2: 'lok', 3: 'marka', 4: 'marka2', 5: 'ilosc', 6: 'rodzaj', 7: 'uwagi', 8: 'komentarz'};
// kolumny (1 = A)
var K = {PRZYW: 1, NR: 2, LOK: 3, MARKA: 4, MARKA2: 5, ILOSC: 6, RODZAJ: 7, UWAGI: 8, KOM: 9, KIEDY: 10, KTO: 11,
         ID: 12};
var NAGLOWKI = ['PRZYWIEZIONE', 'NR REJ.', 'LOK', 'MARKA', 'MARKA 2', 'ILOŚĆ', 'SEZON', 'UWAGI', 'KOMENTARZ',
                'DATA I GODZINA', 'KTO', 'ID (nie zmieniać)'];
var POLE = {}; POLE[K.NR] = 'nr'; POLE[K.LOK] = 'lok'; POLE[K.MARKA] = 'marka'; POLE[K.MARKA2] = 'marka2';
POLE[K.ILOSC] = 'ilosc'; POLE[K.RODZAJ] = 'rodzaj'; POLE[K.UWAGI] = 'uwagi'; POLE[K.KOM] = 'komentarz';
POLE[K.PRZYW] = 'przywiezione';

function onOpen() {
  SpreadsheetApp.getUi().createMenu('Depozyt')
    .addItem('Ustawienia połączenia…', 'ustawienia')
    .addItem('Wczytaj cały spis z programu (od nowa)', 'wczytajWszystko')
    .addItem('Synchronizuj teraz', 'synchronizuj')
    .addItem('Włącz automatyczną synchronizację', 'wlaczAutomat')
    .addItem('Odśwież zakładkę Arkusz1 od nowa', 'odswiezPodglad')
    .addItem('Natychmiastowe zmiany z programu – dane dla bazy', 'daneDlaBazy')
    .addToUi();
}

function P() { return PropertiesService.getScriptProperties(); }

function ustawienia() {
  var ui = SpreadsheetApp.getUi();
  var pola = [['EMAIL', 'E-mail konta programu (moduł depozyt)'], ['HASLO', 'Hasło tego konta'],
              ['ODDZIAL', 'Oddział (np. Latex Wrocław)'], ['SEZON', 'Sezon spisu (np. ZIMA 2026/27)']];
  for (var i = 0; i < pola.length; i++) {
    var r = ui.prompt('Depozyt – połączenie', pola[i][1] + (pola[i][0] === 'HASLO' ? '' :
                      '\nTeraz: ' + (P().getProperty(pola[i][0]) || '—')), ui.ButtonSet.OK_CANCEL);
    if (r.getSelectedButton() !== ui.Button.OK) return;
    if (r.getResponseText().trim()) P().setProperty(pola[i][0], r.getResponseText().trim());
  }
  P().deleteProperty('TOKEN');
  token_();
  ui.alert('Połączono. Teraz: Depozyt → Wczytaj cały spis z programu, potem Włącz automatyczną synchronizację.');
}

function token_() {
  var t = P().getProperty('TOKEN'), wygasa = Number(P().getProperty('TOKEN_DO') || 0);
  if (t && Date.now() < wygasa - 120000) return t;
  var odsw = P().getProperty('REFRESH');
  var odp = odsw ? http_('post', '/auth/v1/token?grant_type=refresh_token', {refresh_token: odsw}, true, null) : null;
  if (!odp || !odp.access_token) {
    odp = http_('post', '/auth/v1/token?grant_type=password',
                {email: P().getProperty('EMAIL'), password: P().getProperty('HASLO')}, false, null);
  }
  if (!odp || !odp.access_token) throw new Error('Nie udało się zalogować – sprawdź Depozyt → Ustawienia połączenia.');
  P().setProperties({TOKEN: odp.access_token, REFRESH: odp.refresh_token,
                     TOKEN_DO: String(Date.now() + (odp.expires_in || 3600) * 1000)});
  return odp.access_token;
}

function http_(metoda, sciezka, body, cicho, tok) {
  var opt = {method: metoda, muteHttpExceptions: true, contentType: 'application/json',
             headers: {apikey: ANON, Authorization: 'Bearer ' + (tok || ANON), Prefer: 'return=representation'}};
  if (body) opt.payload = JSON.stringify(body);
  var r = UrlFetchApp.fetch(URL + sciezka, opt);
  var kod = r.getResponseCode(), txt = r.getContentText();
  if (kod >= 300) {
    if (cicho) return null;
    var msg = txt;
    try { var j = JSON.parse(txt); msg = j.message || j.error_description || j.msg || txt; } catch (e) {}
    throw new Error(msg);
  }
  return txt ? JSON.parse(txt) : null;
}

function api_(metoda, sciezka, body) {
  var odp = http_(metoda, sciezka, body, false, token_());
  return (sciezka.indexOf('/rpc/') >= 0 && Array.isArray(odp)) ? odp[0] : odp;   // funkcja zwraca jeden wiersz
}

function filtr_() {
  return 'branch=eq.' + encodeURIComponent(P().getProperty('ODDZIAL')) +
         '&sezon=eq.' + encodeURIComponent(P().getProperty('SEZON'));
}

function pobierz_(dodatkowy) {
  var out = [], off = 0;
  while (true) {
    var rows = api_('get', '/rest/v1/depozyt?select=*&' + filtr_() + (dodatkowy || '') +
                    '&order=id&limit=1000&offset=' + off) || [];
    out = out.concat(rows);
    if (rows.length < 1000) return out;
    off += 1000;
  }
}

function czas_(iso) {
  if (!iso) return '';
  return Utilities.formatDate(new Date(iso), 'Europe/Warsaw', 'dd.MM.yyyy HH:mm');
}

function wiersz_(p) {
  var w = [];
  w[K.PRZYW - 1] = !!p.przywiezione; w[K.NR - 1] = p.nr; w[K.LOK - 1] = p.lok; w[K.MARKA - 1] = p.marka;
  w[K.MARKA2 - 1] = p.marka2; w[K.ILOSC - 1] = p.ilosc; w[K.RODZAJ - 1] = p.rodzaj; w[K.UWAGI - 1] = p.uwagi;
  w[K.KOM - 1] = p.komentarz;
  w[K.KIEDY - 1] = p.przywiezione ? (p.przywiezione_at ? czas_(p.przywiezione_at) : 'wg Excela') : '';
  w[K.KTO - 1] = p.przywiezione ? (p.przywiezione_kto || '') : '';
  w[K.ID - 1] = p.id;
  return w;
}

function arkusz_() {
  var ss = SpreadsheetApp.getActive();
  return ss.getSheetByName(ARKUSZ) || ss.insertSheet(ARKUSZ, 0);
}

/** Buduje zakładkę DEPOZYT od nowa z bazy (pozostałe zakładki zostają bez zmian). */
function wczytajWszystko() {
  var rows = pobierz_('').filter(function (p) { return !p.usunieta; });
  var sh = arkusz_();
  sh.clear();
  sh.clearConditionalFormatRules();
  sh.getProtections(SpreadsheetApp.ProtectionType.RANGE).forEach(function (x) { x.remove(); });
  sh.getRange(1, 1, 1, NAGLOWKI.length).setValues([NAGLOWKI]).setFontWeight('bold')
    .setBackground('#1d2330').setFontColor('#ffffff');
  if (rows.length) sh.getRange(2, 1, rows.length, NAGLOWKI.length).setValues(rows.map(wiersz_));
  var n = Math.max(rows.length + 300, 500);   // zapas na nowe wiersze
  if (sh.getMaxRows() < n + 1) sh.insertRowsAfter(sh.getMaxRows(), n + 1 - sh.getMaxRows());
  sh.getRange(2, K.PRZYW, n, 1).insertCheckboxes();
  sh.getRange(1, K.KIEDY, n + 1, 1).setNumberFormat('@');
  var caly = sh.getRange(2, 1, n, NAGLOWKI.length);
  sh.setConditionalFormatRules([
    SpreadsheetApp.newConditionalFormatRule().whenFormulaSatisfied('=$A2=TRUE').setBackground('#ff9999')
      .setRanges([caly]).build()]);
  sh.setFrozenRows(1);
  sh.setFrozenColumns(2);
  sh.getRange(2, K.KIEDY, n, 2).setFontColor('#990000');
  sh.getRange(1, K.ID, n + 1, 1).setFontColor('#999999');
  sh.getRange(1, K.KIEDY, n + 1, 2).protect().setDescription('Wypełnia program').setWarningOnly(true);
  sh.getRange(1, K.ID, n + 1, 1).protect().setDescription('Łączy wiersz z programem – nie zmieniać').setWarningOnly(true);
  if (sh.getFilter()) sh.getFilter().remove();
  sh.getRange(1, 1, n + 1, NAGLOWKI.length).createFilter();
  [110, 100, 70, 120, 100, 60, 70, 180, 220, 130, 120, 80].forEach(function (w, i) { sh.setColumnWidth(i + 1, w); });
  P().setProperty('OSTATNIO', new Date().toISOString());
  SpreadsheetApp.getActive().toast('Wczytano ' + rows.length + ' pozycji z programu.', 'Depozyt');
}

/** Program → arkusz: tylko pozycje zmienione od ostatniej synchronizacji. */
function synchronizuj() {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(20000)) return;
  try {
    var od = P().getProperty('OSTATNIO') || '1970-01-01T00:00:00Z';
    var start = new Date().toISOString();
    try { skanKolorow_(); } catch (e0) {}
    try { wykryjUsuniete_(); } catch (e1) {}
    var rows = pobierz_('&zmieniono=gt.' + encodeURIComponent(od));
    if (!rows.length) { P().setProperty('OSTATNIO', start); return; }
    rows.forEach(wszedzie_);
    var maks = rows.reduce(function (m, p) { return p.zmieniono > m ? p.zmieniono : m; }, od);
    P().setProperty('OSTATNIO', maks > start ? maks : start);
  } finally {
    lock.releaseLock();
  }
}

/** Arkusz → program: wyzwalacz „Przy edycji” (instalowany – ma dostęp do sieci). */
function przyEdycji(e) {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(120000)) return;   // czekamy, aż skończy się poprzednia zmiana – żadna edycja nie przepada
  try { przyEdycjiBez_(e); } finally { lock.releaseLock(); }
}

function przyEdycjiBez_(e) {
  if (!e || !e.range) return;
  var sh = e.range.getSheet();
  if (sh.getName() === PODGLAD && e.range.getRow() >= 2) return edycjaArkusz1_(e);
  if (sh.getName() !== ARKUSZ || e.range.getRow() < 2) return;
  var r0 = e.range.getRow(), c0 = e.range.getColumn();
  var nr = e.range.getNumRows(), nc = e.range.getNumColumns();
  if (nr * nc > 200) {
    SpreadsheetApp.getActive().toast('Zmieniono naraz zbyt dużo komórek – wysyłam tylko do 200. Użyj programu do zmian hurtowych.',
                                     'Depozyt', 8);
  }
  var bledy = [];
  var wyczysc = wyczyszczone_(sh, r0, Math.min(nr, 200), K.ID, [K.NR, K.LOK]);
  for (var r = r0; r < r0 + nr && r < r0 + 200; r++) {
    var wiersz = sh.getRange(r, 1, 1, NAGLOWKI.length).getValues()[0];
    var id = wiersz[K.ID - 1];
    if (id && wyczysc[r]) { usunPozycje_(id); continue; }
    try {
      if (!id) {   // nowy wiersz: dodaj, gdy jest numer i lokalizacja
        if (wiersz[K.NR - 1] && wiersz[K.LOK - 1]) {
          var p = api_('post', '/rest/v1/rpc/depozyt_dodaj', {
            p_branch: P().getProperty('ODDZIAL'), p_sezon: P().getProperty('SEZON'), p_nr: String(wiersz[K.NR - 1]),
            p_lok: String(wiersz[K.LOK - 1]), p_marka: String(wiersz[K.MARKA - 1] || ''),
            p_ilosc: String(wiersz[K.ILOSC - 1] || ''), p_rodzaj: String(wiersz[K.RODZAJ - 1] || ''),
            p_uwagi: String(wiersz[K.UWAGI - 1] || '')});
          if (p && p.id) {
            sh.getRange(r, K.ID).setValue(p.id);
            p = uzupelnij_(p, wiersz[K.MARKA2 - 1], wiersz[K.KOM - 1]);
            wszedzie_(p, {arkusz: ARKUSZ, kols: []});
          }
        }
        continue;
      }
      for (var c = c0; c < c0 + nc; c++) {
        var pole = POLE[c];
        if (!pole) continue;   // DATA, KTO, ID – wypełnia program
        var v = wiersz[c - 1];
        var wart = pole === 'przywiezione' ? (v === true ? '1' : '0') : String(v);
        var nowy = api_('post', '/rest/v1/rpc/depozyt_zmien', {p_id: Number(id), p_pole: pole, p_wartosc: wart});
        if (nowy && nowy.id) wszedzie_(nowy, {arkusz: ARKUSZ, kols: [c]});
      }
    } catch (err) {
      bledy.push('wiersz ' + r + ': ' + err.message);
      try {   // odrzucona zmiana (np. cofnięcie tylko dla administratora) – przywróć stan z programu
        var teraz = id ? api_('get', '/rest/v1/depozyt?select=*&id=eq.' + Number(id)) : null;
        if (teraz && teraz.length) wszedzie_(teraz[0]);
      } catch (e2) {}
    }
  }
  if (bledy.length) SpreadsheetApp.getActive().toast('Nie zapisano w programie:\n' + bledy.slice(0, 5).join('\n'), 'Depozyt', 10);
}

function wlaczAutomat() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('przyEdycji').forSpreadsheet(SpreadsheetApp.getActive()).onEdit().create();
  ScriptApp.newTrigger('synchronizuj').timeBased().everyMinutes(1).create();
  ScriptApp.newTrigger('przyZmianie').forSpreadsheet(SpreadsheetApp.getActive()).onChange().create();
  SpreadsheetApp.getUi().alert('Automatyczna synchronizacja włączona: zmiany z arkusza idą od razu, ' +
                               'zmiany z programu pojawiają się w ciągu minuty.');
}

/** Adres aplikacji internetowej i klucz do wpisania w bazie (plik SQL od Claude). */
function daneDlaBazy() {
  var klucz = P().getProperty('KLUCZ');
  if (!klucz) {
    klucz = Utilities.getUuid().replace(/-/g, '') + Utilities.getUuid().replace(/-/g, '');
    P().setProperty('KLUCZ', klucz);
  }
  var url = ScriptApp.getService().getUrl();
  var html = HtmlService.createHtmlOutput(
    '<div style="font:13px Arial">' + (url ? '' : '<p style="color:#b00"><b>Najpierw wdróż skrypt jako aplikację ' +
    'internetową</b> (Wdróż → Nowe wdrożenie → Aplikacja internetowa; wykonuj jako: Ja; dostęp: Każdy).</p>') +
    '<p>Adres:</p><textarea style="width:100%;height:60px" onclick="this.select()">' + (url || '') + '</textarea>' +
    '<p>Klucz:</p><textarea style="width:100%;height:40px" onclick="this.select()">' + klucz + '</textarea>' +
    '<p>Wklej oba do pliku SQL od Claude (zamiast ADRES i KLUCZ).</p></div>').setWidth(520).setHeight(300);
  SpreadsheetApp.getUi().showModalDialog(html, 'Depozyt – dane dla bazy');
}

/** Powiadomienie z bazy o zmianie jednej pozycji (aplikacja internetowa). */
function doPost(e) {
  var d;
  try { d = JSON.parse(e.postData.contents); } catch (err) { return ContentService.createTextOutput('zly json'); }
  if (!d || d.klucz !== P().getProperty('KLUCZ') || !d.wiersz) return ContentService.createTextOutput('odmowa');
  var p = d.wiersz;
  if (p.branch !== P().getProperty('ODDZIAL') || p.sezon !== P().getProperty('SEZON')) {
    return ContentService.createTextOutput('inny spis');
  }
  var lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    wszedzie_(p);
  } finally {
    lock.releaseLock();
  }
  return ContentService.createTextOutput('ok');
}

/* ---------- Zakładka „Arkusz1” – stary układ, połączona w obie strony ---------- */

function podglad_(w) {   // wiersz DEPOZYT → wiersz Arkusz1
  return [w[K.NR - 1], w[K.LOK - 1], w[K.MARKA - 1], w[K.MARKA2 - 1], w[K.ILOSC - 1], w[K.RODZAJ - 1],
          w[K.UWAGI - 1], w[K.KOM - 1], w[K.KIEDY - 1], w[K.ID - 1], w[K.PRZYW - 1] === true ? 'T' : 'N'];
}
var CZERWONY = '#ff0000';
function czerwony_(kolor) {   // każdy czerwonawy kolor tła = przywiezione
  var m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(kolor || '');
  if (!m) return false;
  var r = parseInt(m[1], 16), g = parseInt(m[2], 16), b = parseInt(m[3], 16);
  return r >= 200 && g <= 160 && b <= 160 && r - g >= 80;
}

function podgladArkusz_() {
  var ss = SpreadsheetApp.getActive();
  var sh = ss.getSheetByName(PODGLAD);
  if (sh && !P().getProperty('ARCHIWUM') &&
      !ss.getSheets().some(function (x) { return x.getName().indexOf(PODGLAD + ' – archiwum') === 0; })) {
    sh.copyTo(ss).setName(PODGLAD + ' – archiwum ' + Utilities.formatDate(new Date(), 'Europe/Warsaw', 'dd.MM'));
  }
  P().setProperty('ARCHIWUM', '1');
  return sh || ss.insertSheet(PODGLAD);
}

function wierszWg_(sh, kol, id) {   // nr wiersza z danym ID (albo 0)
  var n = sh.getLastRow();
  if (n < 2) return 0;
  var ids = sh.getRange(2, kol, n - 1, 1).getValues();
  for (var i = 0; i < ids.length; i++) if (String(ids[i][0]) === String(id)) return i + 2;
  return 0;
}

function poOstatnim_(sh, kol) {   // pierwszy wiersz za ostatnim z ID (puste checkboxy się nie liczą)
  var n = sh.getLastRow();
  if (n < 2) return 2;
  var ids = sh.getRange(2, kol, n - 1, 1).getValues();
  for (var i = ids.length - 1; i >= 0; i--) if (ids[i][0] !== '' && ids[i][0] !== null) return i + 3;
  return 2;
}

/** Jeden wiersz Arkusz1 (szukany po ID w ukrytej kolumnie J). */
function podgladWiersz_(w, kols) {
  // kols = kolumny, w które właśnie pisze użytkownik (wiersz źródłowy): zapisujemy tylko je i kolumny programu,
  // żeby nie nadpisać tego, co ktoś w tej chwili wpisuje obok. Bez kols – cały wiersz.
  if (!P().getProperty('ARCHIWUM')) return;
  var sh = SpreadsheetApp.getActive().getSheetByName(PODGLAD);
  if (!sh || !w[K.ID - 1]) return;
  var r = wierszWg_(sh, A1_ID, w[K.ID - 1]) || poOstatnim_(sh, A1_ID);
  sh.getRange(r, 9).setNumberFormat('@');   // data jako tekst (bez zamiany na datę)
  var v = podglad_(w);
  if (kols) {
    kols.concat([9, A1_ID, A1_STAN]).forEach(function (c) { sh.getRange(r, c).setValue(v[c - 1]); });
  } else {
    sh.getRange(r, 1, 1, PODGLAD_NAGL.length).setValues([v]);
  }
  sh.getRange(r, 1, 1, PODGLAD_NAGL.length).setBackground(w[K.PRZYW - 1] === true ? CZERWONY : null);
}

/** Wiersz z programu → DEPOZYT i Arkusz1. */
function wszedzie_(p, zr) {
  // zr = {arkusz: nazwa zakładki, w której pisze użytkownik, kols: kolumny, które zmienił} – tam zapis częściowy.
  if (p.usunieta) return usunWszedzie_(p.id);
  var w = wiersz_(p);
  var dep = arkusz_();
  var r = wierszWg_(dep, K.ID, p.id) || poOstatnim_(dep, K.ID);
  if (zr && zr.arkusz === ARKUSZ) {
    zr.kols.concat([K.KIEDY, K.KTO, K.ID]).forEach(function (c) { dep.getRange(r, c).setValue(w[c - 1]); });
  } else {
    dep.getRange(r, 1, 1, NAGLOWKI.length).setValues([w]);
  }
  podgladWiersz_(w, zr && zr.arkusz === PODGLAD ? zr.kols : null);
}

/** Nowa pozycja: pola, których depozyt_dodaj nie przyjmuje (marka 2, komentarz), wysyłamy osobno. */
function uzupelnij_(p, marka2, komentarz) {
  if (marka2) p = api_('post', '/rest/v1/rpc/depozyt_zmien', {p_id: p.id, p_pole: 'marka2', p_wartosc: String(marka2)}) || p;
  if (komentarz) p = api_('post', '/rest/v1/rpc/depozyt_zmien', {p_id: p.id, p_pole: 'komentarz', p_wartosc: String(komentarz)}) || p;
  return p;
}

/** Cały Arkusz1 od nowa z zakładki DEPOZYT. */
function odswiezPodglad() {
  var dep = SpreadsheetApp.getActive().getSheetByName(ARKUSZ);
  if (!dep) return;
  var sh = podgladArkusz_();
  var n = Math.max(dep.getLastRow() - 1, 0);
  var w = n ? dep.getRange(2, 1, n, NAGLOWKI.length).getValues().filter(function (x) { return x[K.ID - 1]; }) : [];
  sh.clear();
  sh.getProtections(SpreadsheetApp.ProtectionType.SHEET).forEach(function (x) { x.remove(); });
  sh.getProtections(SpreadsheetApp.ProtectionType.RANGE).forEach(function (x) { x.remove(); });
  if (sh.getFilter()) sh.getFilter().remove();
  if (sh.getMaxRows() < w.length + 300) sh.insertRowsAfter(sh.getMaxRows(), w.length + 300 - sh.getMaxRows());
  sh.getRange(1, 1, 1, PODGLAD_NAGL.length).setValues([PODGLAD_NAGL]).setFontWeight('bold');
  sh.getRange(1, 9, sh.getMaxRows(), 1).setNumberFormat('@');   // data jako tekst
  if (w.length) {
    sh.getRange(2, 1, w.length, PODGLAD_NAGL.length).setValues(w.map(podglad_))
      .setBackgrounds(w.map(function (x) {
        var k = x[K.PRZYW - 1] === true ? CZERWONY : null;
        return PODGLAD_NAGL.map(function () { return k; });
      }));
  }
  sh.setFrozenRows(1);
  sh.getRange(1, 9, sh.getMaxRows(), 1).setFontColor('#990000');
  sh.hideColumns(A1_ID, 2);
}

function stanKolorow_(sh) {   // {id: czerwony?}
  var n = sh.getLastRow(), st = {};
  if (n < 2) return st;
  var ids = sh.getRange(2, A1_ID, n - 1, 2).getValues();
  var kol = sh.getRange(2, 1, n - 1, 1).getBackgrounds();
  for (var i = 0; i < ids.length; i++) {
    if (ids[i][0] && (ids[i][1] === 'T' || ids[i][1] === 'N')) st[ids[i][0]] = {czerw: czerwony_(kol[i][0]), stan: ids[i][1] === 'T'};
  }
  return st;
}

/** Wpis w komórce Arkusz1 → program. */
function edycjaArkusz1_(e) {
  var sh = e.range.getSheet();
  var r0 = e.range.getRow(), c0 = e.range.getColumn();
  var nr = Math.min(e.range.getNumRows(), 200), nc = e.range.getNumColumns();
  var bledy = [];
  var wyczysc = wyczyszczone_(sh, r0, nr, A1_ID, [1, 2]);
  for (var r = r0; r < r0 + nr; r++) {
    var w = sh.getRange(r, 1, 1, PODGLAD_NAGL.length).getValues()[0];
    var id = w[A1_ID - 1];
    if (id && wyczysc[r]) { usunPozycje_(id); continue; }
    try {
      if (!id) {
        if (w[0] && w[1]) {
          var p = api_('post', '/rest/v1/rpc/depozyt_dodaj', {
            p_branch: P().getProperty('ODDZIAL'), p_sezon: P().getProperty('SEZON'), p_nr: String(w[0]),
            p_lok: String(w[1]), p_marka: String(w[2] || ''), p_ilosc: String(w[4] || ''),
            p_rodzaj: String(w[5] || ''), p_uwagi: String(w[6] || '')});
          if (p && p.id) {
            sh.getRange(r, A1_ID).setValue(p.id);
            p = uzupelnij_(p, w[3], w[7]);
            wszedzie_(p, {arkusz: PODGLAD, kols: []});
          }
        }
        continue;
      }
      for (var c = c0; c < c0 + nc; c++) {
        if (!POLE_A1[c]) continue;
        var nowy = api_('post', '/rest/v1/rpc/depozyt_zmien', {p_id: Number(id), p_pole: POLE_A1[c], p_wartosc: String(w[c - 1])});
        if (nowy && nowy.id) wszedzie_(nowy, {arkusz: PODGLAD, kols: [c]});
      }
    } catch (err) {
      bledy.push('wiersz ' + r + ': ' + err.message);
      try {
        var t = api_('get', '/rest/v1/depozyt?select=*&id=eq.' + Number(id));
        if (t && t.length) wszedzie_(t[0]);
      } catch (e2) {}
    }
  }
  if (bledy.length) SpreadsheetApp.getActive().toast('Nie zapisano w programie:\n' + bledy.slice(0, 5).join('\n'), 'Depozyt', 10);
}

/** Zmiana koloru w Arkusz1 (wyzwalacz „Przy zmianie”). */
function przyZmianie(e) {
  if (e && e.changeType && ['FORMAT', 'OTHER', 'EDIT', 'REMOVE_ROW'].indexOf(e.changeType) < 0) return;
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(20000)) return;
  try {
    if (!e || e.changeType === 'REMOVE_ROW' || e.changeType === 'OTHER') wykryjUsuniete_();
    if (!e || e.changeType !== 'REMOVE_ROW') skanKolorow_();
  } finally { lock.releaseLock(); }
}

/** Czerwony wiersz w Arkusz1 = przywiezione; zdjęty kolor = cofnięcie (tylko administrator). */
function skanKolorow_() {
  // Zmiana tylko wtedy, gdy kolor wiersza różni się od stanu, który skrypt sam ostatnio zapisał (ukryta kolumna K).
  // Dzięki temu opóźniona aktualizacja z programu nigdy nie jest odsyłana z powrotem.
  var sh = SpreadsheetApp.getActive().getSheetByName(PODGLAD);
  if (!sh || !P().getProperty('ARCHIWUM')) return;
  var st = stanKolorow_(sh), bledy = [];
  Object.keys(st).forEach(function (id) {
    if (st[id].czerw === st[id].stan) return;
    try {
      var nowy = api_('post', '/rest/v1/rpc/depozyt_zmien',
                      {p_id: Number(id), p_pole: 'przywiezione', p_wartosc: st[id].czerw ? '1' : '0'});
      if (nowy && nowy.id) wszedzie_(nowy, {arkusz: PODGLAD, kols: []});
    } catch (err) {
      bledy.push(err.message);
      try {
        var t = api_('get', '/rest/v1/depozyt?select=*&id=eq.' + Number(id));
        if (t && t.length) wszedzie_(t[0]);
      } catch (e2) {}
    }
  });
  if (bledy.length) SpreadsheetApp.getActive().toast('Nie zapisano w programie:\n' + bledy.slice(0, 3).join('\n'), 'Depozyt', 10);
}

/* ---------- Usuwanie wierszy ---------- */

function idy_(sh, kol) {
  var n = sh.getLastRow(), out = {};
  if (n < 2) return out;
  sh.getRange(2, kol, n - 1, 1).getValues().forEach(function (x) { if (x[0] !== '' && x[0] !== null) out[String(x[0])] = 1; });
  return out;
}

/** Pozycja usunięta (w programie albo w arkuszu) – znika z obu zakładek. */
function usunWszedzie_(id) {
  var ss = SpreadsheetApp.getActive();
  [[ss.getSheetByName(ARKUSZ), K.ID], [ss.getSheetByName(PODGLAD), A1_ID]].forEach(function (x) {
    if (!x[0]) return;
    var r = wierszWg_(x[0], x[1], id);
    if (r) x[0].deleteRow(r);
  });
}

/** Wiersz usunięty w jednej zakładce (jest w drugiej) = usunięcie pozycji w programie. */
function wykryjUsuniete_() {
  var ss = SpreadsheetApp.getActive();
  var dep = ss.getSheetByName(ARKUSZ), a1 = ss.getSheetByName(PODGLAD);
  if (!dep || !a1 || !P().getProperty('ARCHIWUM')) return;
  var wDep = idy_(dep, K.ID), wA1 = idy_(a1, A1_ID);
  var braki = Object.keys(wDep).filter(function (id) { return !wA1[id]; })
    .concat(Object.keys(wA1).filter(function (id) { return !wDep[id]; }));
  if (!braki.length) return;
  if (braki.length > LIMIT_USUN) {   // pomyłka? – przywracamy wiersze z programu
    var rows = api_('get', '/rest/v1/depozyt?select=*&id=in.(' + braki.map(Number).join(',') + ')') || [];
    rows.forEach(wszedzie_);
    ss.toast('Usunięto naraz ' + braki.length + ' pozycji – to za dużo (najwyżej ' + LIMIT_USUN + '), wiersze wróciły. ' +
             'Większe usuwanie zrób w programie.', 'Depozyt', 15);
    return;
  }
  var bledy = [];
  braki.forEach(function (id) {
    try {
      var p = api_('post', '/rest/v1/rpc/depozyt_zmien', {p_id: Number(id), p_pole: 'usunieta', p_wartosc: '1'});
      if (p && p.usunieta) usunWszedzie_(id);
      else if (p && p.id) wszedzie_(p);   // baza bez usuwania – wiersz wraca
    } catch (err) {
      bledy.push(err.message);
      try {
        var t = api_('get', '/rest/v1/depozyt?select=*&id=eq.' + Number(id));
        if (t && t.length) wszedzie_(t[0]);
      } catch (e2) {}
    }
  });
  if (bledy.length) ss.toast('Nie usunięto w programie (wiersze wróciły):\n' + bledy.slice(0, 3).join('\n'), 'Depozyt', 10);
  else ss.toast('Usunięto ze spisu: ' + braki.length + '. Przywrócić można w programie (Depozyt → Usunięte).', 'Depozyt', 8);
}

/** Wiersze z ID, w których wyczyszczono numer i lokalizację (Delete na wierszu) = usunięcie pozycji.
 *  Więcej niż LIMIT_USUN naraz – nic nie usuwamy, wiersze wracają z programu. Zwraca {nr_wiersza: true}. */
function wyczyszczone_(sh, r0, n, kolId, kolPuste) {
  var dane = sh.getRange(r0, 1, n, Math.max(kolId, kolPuste[1])).getValues(), out = {}, ile = 0;
  dane.forEach(function (w, i) {
    if (w[kolId - 1] && kolPuste.every(function (c) { return String(w[c - 1]).trim() === ''; })) { out[r0 + i] = true; ile++; }
  });
  if (ile > LIMIT_USUN) {
    Object.keys(out).forEach(function (r) {
      var id = sh.getRange(Number(r), kolId).getValue();
      var t = api_('get', '/rest/v1/depozyt?select=*&id=eq.' + Number(id));
      if (t && t.length) wszedzie_(t[0]);
    });
    SpreadsheetApp.getActive().toast('Wyczyszczono naraz ' + ile + ' pozycji – to za dużo (najwyżej ' + LIMIT_USUN +
                                     '), wiersze wróciły. Większe usuwanie zrób w programie.', 'Depozyt', 15);
    return {};
  }
  return out;
}

function usunPozycje_(id) {
  try {
    var p = api_('post', '/rest/v1/rpc/depozyt_zmien', {p_id: Number(id), p_pole: 'usunieta', p_wartosc: '1'});
    if (p && p.usunieta) {
      usunWszedzie_(id);
      SpreadsheetApp.getActive().toast('Usunięto ze spisu: ' + (p.nr || '') + '. Przywrócić można w programie (Depozyt → Usunięte).', 'Depozyt', 8);
    }
  } catch (err) {
    SpreadsheetApp.getActive().toast('Nie usunięto w programie: ' + err.message, 'Depozyt', 10);
    try {
      var t = api_('get', '/rest/v1/depozyt?select=*&id=eq.' + Number(id));
      if (t && t.length) wszedzie_(t[0]);
    } catch (e2) {}
  }
}
