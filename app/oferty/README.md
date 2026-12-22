# Moduł OFERTY OPON

**Co robi:** wyszukuje opony w hurtowni xPartner (Latex) na żywo przez XML API (`productsList`) i robi ofertę dla
klienta: karty wariantów, PDF oferty (pojedynczy i porównanie), uwagi wewnętrzne, historię ofert, koszyk xPartner
(zamawianie, `koszyk.py`) i zamówienia/faktury. Treść e-maila, arkusz XLSX i link dla klienta usunięte (2026-11). Uprawnienie: moduł `oferty`. Każdy użytkownik ma **własne** konto API xPartner – login i hasło
wpisuje administrator w oknie użytkownika (UŻYTKOWNICY).

## Układ okna (2026-12-22)
Górny pasek: Opony / Felgi / Czujniki, oddział oferty (`#oddzBar`; „zmień” rozwija listę), Nowa oferta, Historia, Zamówienia, Koszyk.
Pod ofertą po prawej „Co dalej z tą ofertą” (`.kroki`): 1 WhatsApp, 2 odpowiedź klienta (`krokStatus` / `krokUstaw` → `/api/status`),
3 koszyk (`#kz`, `#fKz`), 4 „Powiadom serwis”. Po przyjęciu całego zamówienia oferta, z której dodano towar, dostaje status
„zamowiona” (`zamowionaStatus`). Ikony: `<use href="#i-…">`, bez emoji. Błędy strony i silnika: `okno.Api.call` → `bledy.zglos`.

## Pliki

| Plik | Rola |
|---|---|
| `xp.py` | połączenie z API xPartner – przez pośrednika na serwerze (funkcja `xpartner`, ustawiana w `okno.posrednik_xpartner`); hasło B2B nie trafia do komputera (od 0.26.0) |
| `silnik.py` | cała logika bez okna: rozpoznawanie zapytań (rozmiar w dowolnym zapisie – połówka średnicy `R17.5` i „C” `R16C` są częścią rozmiaru i filtrują wyniki, od 0.26.0; rejestracje, usługi), API xPartner, oferta (PDF); `handle(ścieżka, dane)` – polecenia strony |
| `index.html` | interfejs (jeden plik HTML/JS); polecenia przez `window.pywebview.api.call(ścieżka, dane)` |
| `okno.py` | proces okna (`start.py --oferty`): pywebview/Edge WebView2, `Api.call` → `silnik.handle`, konto i historia z bazy |
| `zakladka.py` | `OfertyMixin` – osadzenie okna w zakładce (jak SERWIS QR; używa `serwis/embed_win.py`) |

## Wyszukiwanie z pliku ofertowego xPartner

- xPartner zaleca: oferta z **pliku** (co 30–60 min), API tylko do sprawdzenia wybranych produktów. Automat
  `.github/workflows/xp_oferta.yml` → `tools/xp_oferta_sync.py` (sekrety `XPARTNER_OFERTA_URL`, `SUPABASE_SERVICE_ROLE_KEY`)
  ładuje CSV (CSV, UTF-8, OPONY, wszystkie kolumny) do tabeli `xp_oferta` (`supabase/xp_oferta_2026-11-06.sql`): tylko zmiany,
  plik < 50% tabeli = stop, w logach tylko liczby; stan w `app_config` `xp_oferta_stan`.
- `search_size` pyta najpierw `KONTO["katalog"]` (Panel: `okno.Katalog`, aplikacja: `app.js`); kopia starsza niż 3 h / brak → API.
  Ceny w kopii są z konta, które wygenerowało link; oferta (`build_offer`) i tak odświeża produkty przez API z konta pracownika.
- Cechy tylko z pliku (EPREL, śnieg, lód) trzyma `CECHY` (API ich nie ma); PDF: oficjalna etykieta EPREL (obrazek z rejestru UE,
  gdy się nie wczyta – rysowana), znaczki 3PMSF/lód.

## PDF oferty (jeden model opony)

- Przycisk przy każdej oponie w sekcji 4 → `/api/pdf` → `pdf_dane` + `wypelnij(pdf_wzor.html)` → HTML → **Edge headless**
  (`--print-to-pdf`, jest w każdym Windows 10/11) zapisuje PDF w `Dokumenty\Oferty opon` i otwiera go. Brak Edge/Chrome → HTML do „Drukuj → PDF”.
- Pozycje osobno: opona, wymiana (per średnica/typ auta), TPMS, depozyt; rabat tylko na opony (jak w silniku), netto/VAT/brutto.
  Puste pola (klient, pojazd, rabat, usługi) znikają. Zdjęcie – tylko gdy API poda adres https (`_foto`), etykieta UE z cech API.
- **Oddział na PDF z konta** (`app_users.branches`, admin – wszystkie z danymi); strona może wybrać tylko spośród nich (`oddzial_oferty`).
- **Wygląd oddziału** (2026-12-18): wzory `pdf_*.html` mają kolory w zmiennych CSS `--k/--kt/--kn` (domyślnie Latex); `silnik.MOTYWY` + `motyw_pdf()` nadpisuje je dla Stangum Opole, `okno.py` daje logo oddziału (`assets/logo_stangum.png`). Ceny wspólne (`ODDZ_CEN`: Wrocław, Stangum) wg oddziału wybranego w ofercie (`KONTO['oddzial_akt']` z pola `oddzial` w zapytaniu / `?oddzial=`).
  Dane oddziałów: `app_config` klucz `oddzialy` (SQL `supabase/oddzialy_pdf_2026-11-05.sql`), edycja: Ustawienia → „Dane oddziałów na PDF” (admin).
- Wzór wspólny z aplikacją Android: po zmianie `pdf_wzor.html` uruchom `python3 mobile/zrob_wzor.py` (test zgodności tego pilnuje).
- Test na prawdziwym Windows/Edge: `tests/pdf_edge.py` (krok CI).

## Zamówienia xPartner

`zamowienia.py` (aplikacja: `mobile/www/zamowienia.js`, zgodność: `mobile/test/zamowienia_zgodnosc.py`) – tylko odczyt
z konta xPartner pracownika: `getOpenOrders` (zamówione opony), `getInvoices`/`getInvoice` (faktury KSeF, od 2026-02-01).
Dostęp: moduł `zamowienia` (UŻYTKOWNICY) albo administrator; faktury – tylko administrator (to porządek, nie
zabezpieczenie – pracownik widzi faktury na stronie xPartner). „Wysłane opony” (listy przewozowe) wymagają tokenu
głównego konta xPartner – na razie brak.
Zamówienia zrealizowane (`/api/zamkniete`): xPartner nie ma ich listy – `getInvoices` z okresu → `getInvoice` (NrZamowienia)
→ `getOrder`; zrealizowane i numery z faktur są zapamiętywane w pamięci programu. Zamówienie bez faktury tu nie trafi. Pozycje zamówień zamkniętych – z faktury (getOrder ich nie podaje).
Pracownik widzi tylko zamówienia swoich oddziałów: `createdBy` „Detal Wrocław” = oddział „Wrocław” (`tylko_oddzialy`);
to filtr w programie, nie w xPartner – login xPartner pracownika i tak widzi wszystko na stronie xPartner.

## Dane w bazie

- `oferty_konta` – `xp_login`, hasło w **Vault** (`xp_haslo_id`; odczyt tylko na serwerze – funkcja Edge `xpartner` przez `xpartner_dane` (od 0.26.0; dawne `oferty_moje_haslo()` odebrane etapem 2), admin: `oferty_ma_haslo(email)`; jawna kolumna `xp_haslo` pusta po etapie 2 – SQL `oferty_haslo_vault_etap1/2_2026-11-06.sql`), `ustawienia` (marża, VAT, cenniki wymiany osobowe/SUV/dostawcze, TPMS,
  przechowalnia, marki premium/średnie/budżet, podpis). Odczyt: swój wiersz albo admin. Zapis: `oferty_admin_set_konto`
  (admin, puste hasło = bez zmiany), `oferty_zapisz_ustawienia` (właściciel, bez loginu i hasła).
- `oferty` – historia (`owner`, `oid`, `klient`, `dane` jsonb, `szukaj`): każdy widzi swoje, administrator wszystkie (kolumna „Kto”, podsumowanie); zmieniać można tylko swoje.

## Uwagi

- Logowanie: okno używa tokenu programu (`serwis_qr.write_token`, odświeżany co 30 min w `gui._keep_session`).
- Ulotki PDF generuje strona xPartner (`m=getPDF`) – otwierają się w przeglądarce zalogowanej do xPartner.
- Pozycje z ceną 0 w xPartner (niedostępne dla konta) są pomijane.
- Testy: `tests/test_oferty.py` (bez sieci; API xPartner podstawiane).

## Statusy, porównanie (0.25; link dla klienta usunięty 2026-11-16)

  (supabase/oferty_status_link_2026-11-08.sql). Bez nich program działa jak wcześniej (lista bez statusów).
- Status zmienia właściciel (`oferty_status`). „📞 oddzwoń” = wysłana ≥ 2 dni bez odpowiedzi.
- Oferta z historii: `snap` (cena i stan opon przy zapisie) → `/api/offer` z `porownaj` zwraca `zmiany`.
- PDF „Porównanie” (`pdf_porownanie.html`, `porownanie_dane`): 2–3 modele od najtańszego; plusy z etykiety UE orientacyjnie:
  ok. 4,5 m krótsza droga hamowania z 80 km/h na klasę mokrej (A→E do 18 m, Hankook), ok. 37 l/40 000 km na klasę oporów (A→E ok. 150 l, Michelin).
- Zrzuty w Edge na Windows: tests/ui_oferty_win.py (krok w build.yml, artefakt „zrzuty”).


Link dla klienta (strona oferta.html) usunięty 2026-11-16 – funkcje w bazie skasowane (supabase/porzadki_2026-11-16.sql).

## Znane ograniczenie (zaakceptowane przez właściciela 2026-11-16)

Zamówienia i faktury xPartner innych oddziałów filtruje program, nie serwer (funkcja `xpartner`). Konto z modułem
`zamowienia`/`zamawianie` mogłoby poza programem pobrać dane całej firmy. Decyzja: zostaje tak w 1.0; ewentualne
przeniesienie filtra na serwer – osobna zmiana.

## Oferty wspólne w oddziale (2026-11-17)

Handlowcy z tym samym oddziałem (`app_users.branches`) widzą i współdzielą oferty: podgląd, status (`oferty_status_o`),
uwagi (`oferty_uwagi`), „Otwórz i odśwież” aktualizuje wpis autora (PATCH). Usuwa tylko autor. Zasady w bazie:
`supabase/oferty_oddzial_2026-11-17.sql` (`oferty_wspolna(owner)`). Historia: „moje” / „cały oddział”.

Blokada w bazie (`supabase/oferty_blokada_wlasciciela_2026-11-17.sql`, wyzwalacz `oferty_straz`): zwykłe konto nie zmieni
`owner`/`oid`/`id`/`created_at`, a w ofercie kolegi – statusu i uwag poza funkcjami `oferty_status_o`/`oferty_uwagi`.

Niepełny rozmiar w szybkim poleceniu (2026-11-17): „20555”, „205/55”, „R20”, „205 R16”, „r17c”, sama marka / sezon / klasa →
klucz wzorca (`*/* R20`, `205/55 R*` … – `silnik.wzorzec_z_tekstu`), szukany tylko w kopii pliku (`Katalog.wzorzec`, marka
i sezon zawężają w bazie, od największego stanu, max 5000), pokazujemy max 1000 (`WZOR_LIMIT`). Dostawcze (C) i połówki
tylko, gdy wpisane. W oknie: kolumna Rozmiar + pasek rozmiarów (filtr). Przy ofercie `wzRozwin()` zamienia grupę wzorca na
osobne pozycje z prawdziwymi rozmiarami zaznaczonych opon (dalej wszystko jak przy pełnym rozmiarze).

Podział zamówienia (2026-11-17): w koszyku do 200 szt. jednej opony (`koszyk.MAX_SZT`), wysyłane w częściach po maks. 50 szt.
jednej opony (`CZESC_SZT`, jak na stronie xPartner; limit API nieznany – dokumentacja podaje tylko ≥1). Część 1 = wszystkie opony,
kolejne – reszta dużych ilości (`koszyk.czesci`). Błąd w części >1: odpowiedź 200 z numerami wysłanych części, `niewyslane`
(zostają w koszyku) i `blad_czesci`; niepewny błąd blokuje ponowne wysłanie jak zwykle.

Czujniki TPMS (2026-11-17, `tpms.py`, trasa `/api/tpms`, widok `#mainT` przełączany w nagłówku): samo wyszukiwanie w kopii
pliku (asortyment „CZUJNIKI CIŚNIENIA TPMS”, `Katalog.tpms()`), bez ofert; koszyk wspólny z oponami. Rodzaj (OE / zamiennik /
uniwersalny / akcesoria), DEMO, zawór i marki aut – z nazwy czujnika (xPartner nie podaje listy aut). Grupy wyników: 1 dokładne,
2 ta sama marka, 3 uniwersalne (przy szukaniu po aucie). Kopia musi obejmować cały asortyment (link w sekrecie XPARTNER_OFERTA_URL);
wyszukiwanie opon ogranicza się do `Asortyment=OPONY` (`okno.TYLKO_OPONY`).

Kto zamówił (2026-11-18): `zamowienia.dopisz_kto` – numer zamówienia -> osoba z Dziennika zmian (funkcja w bazie
`zamowienia_kto`, `supabase/zamowienia_kto_2026-11-18.sql`; tylko oddział jak przy ofertach – `oferty_wspolna`). Bez funkcji
w bazie (`kto_ok=false`) okno działa jak dawniej, bez znaczków i filtra osób.

## Felgi (`felgi.py`, zakładka „⚙️ Felgi”) – od 1.2.10
Felgi z kopii pliku xPartner (asortyment FELGA: Rozstaw śrub, ET, Otwór centralny, Szerokość, Średnica, Typ, Model).
`/api/felgi` (szukanie, cena = zakup netto + `marza_felgi` + VAT), `/api/felgi_oferta` (`silnik.felgi_licz`: `felgi` = do 3
indeksów = propozycje; wspólne: opona z oferty opon z marżą opon, czujnik TPMS z marżą felg, „Koła z TPMS” `il_tp` = obsługa
TPMS (+ tyle czujników), montaż wg cennika wymiany, depozyt wg cennika przechowalni; `rabat` {f,o,m}, `ceny` {indeks: zł},
`ceny_wym` {"R18|osobowy": zł} jak w oponach; felga spoza ostatniego wyszukiwania – z kopii pliku (oferta z Historii);
opona o innej średnicy = `blad` propozycji; zapis w Historii po `oid`, `typ_oferty: "felgi"`), `/api/felgi_pdf` (`nr` –
PDF jednej propozycji `pdf_felgi.html`; `porownanie` – `pdf_felgi_porownanie.html`, 2–3 felgi na stronie; błąd = odmowa). Od 1.2.35: do 3 opon (`body.opony`, `FOPS` w oknie, `OPONY_MAX`) – przy 2–3 oponach PDF zawsze `pdf_felgi_macierz.html` (`felgi_macierz_html`: felgi A–C × opony 1–3, w kratce `warianty[j].razem` z `felgi_licz`). Wszystkie PDF felg: kafelki wspólnych elementów (`_kafelki`) i kalkulacja w grupach Felgi/Opony/Czujniki/Usługi (`_grupy`). Zdjęcia (1.2.12): `okno.Api._zdjecia` – ukryte okno konfiguratora xPartner (ta sama domena co `konfigurator-api…/xpartner-product-images/<indeks>`, ciasteczko logowania xPartner w profilu WebView2); serwery xPartner blokują zapytania spoza przeglądarki (także z Supabase). Brak sesji → okno się pokazuje, użytkownik loguje się sam. Od 1.2.29 (`zdjecia.py`): zdjęcia z bazy – schowek `felgi-foto` (`<indeks>_m.jpg` miniatura 280 px, `<indeks>_<n>.jpg` ≤2 zdjęcia 640 px) + tabela `xp_felgi_foto` (pliki, sprawdzono; RLS: czyta moduł „felgi”, pisze administrator). Panel: `/api/felgi_zdjecia` → `{zdjecia: {id: miniatura|""}, wkrotce}` (miniatury także na dysku `data/felgi_miniatury`), pełne tylko do PDF: `/api/felgi_zdjecia_pelne` (`fPelne`, `fCialo(1)`). Pracownik nigdy nie dostaje okna xPartner. Administrator: brakujące pobiera z xPartner (`_zdjecia_xp` → `_male` zmniejsza w oknie xpartner.net.pl → `ZdjeciaBaza.zapisz`; 0 zdjęć tylko gdy karta produktu wprost ich nie ma), a w tle (`tlo_start` przy Felgach, do `TLO_NA_SESJE`=400 na uruchomienie) nowe felgi i co tydzień te bez zdjęcia; stan: `/api/felgi_foto_stan` (Ustawienia → Felgi). Do PDF: adresy `xpartner.net.pl/descriptionFiles/…` albo `data:image/jpeg` (`silnik.foto_ok`).

## Grafika na Facebooka (od 1.2.44)
- W ofercie felg przycisk „🖼 Grafika na Facebooka” – edytor (`#grdlg`, funkcje `gr*` w `index.html`) rysuje post pionowy 1080×1350 na `<canvas>`
  (bez bibliotek). Wypełnia się z oferty (`FR`, `FWS`, `FOPS`, `FAUTO`, dane oddziału), każdy element można zmienić albo ukryć.
- Rysowane są tylko zdjęcia z bazy (`data:`) – obcy adres zablokowałby zapis PNG. Teksty nie wychodzą poza grafikę (zmniejszanie czcionki, potem „…”).
- Zapis: `/api/grafika_png` (`silnik.grafika_png`: tylko PNG, najwyżej 15 MB, folder ofert, zapis atomowy); logo: `/api/logo` (okno.py);
  WhatsApp przyjmuje też PNG z folderu ofert.
- Zmiany w edytorze zostają dla tej samej oferty (`GR_OID`); „↺ Przywróć z oferty” pyta przed skasowaniem.

## Ustawienia w zakładkach (od 1.2.21)
Okno Ustawień (`index.html`: `.ctabs` / `.cpane`, `openCfg` / `saveCfg`). Nowe klucze w `silnik.DEFAULT_CFG` (zakresy pilnuje
`_normuj_cfg` przy każdym `load_cfg` – zły zapis w bazie nie psuje cen); ceny i reguły w `CENY_WSPOLNE` (Wrocław – admin).
Ceny: `sell_price` (opony, `zaokr_opony`), `cena_felgi` (felgi: `felgi_tryb` procent/kwota + `felgi_progi`, `zaokr_felgi`),
`cena_czujnika` (`marza_czujniki`). Felgi w ofercie zawsze przeliczane od zakupu netto wg bieżących ustawień.
Teksty PDF oddziału (`app_config.oddzialy`: `warunki`, `cta_t`, `cta_p`, `por_t`, `por_p`) – `silnik.teksty_pdf` podmienia je
po wypełnieniu wzoru, więc wzory (i ich kopia w telefonie `mobile/www/pdf_wzor.js`) zostają bez zmian.
Koszyk: `koszyk_max_szt` (bezpiecznik ilości); podział zamówienia po 50 szt. to wymóg xPartner – stała `CZESC_SZT`.

## Dobór po aucie (od 1.2.22)
`auto.py` (bez sieci): odpowiedzi wheel-size → listy, dane auta (`auto()`), ocena felgi (`ocena()`, zakresy `auto_et_ok` /
`auto_et_ostrz`). `silnik.auto_route` (`/api/auto`: makes → models → years → modifications → by_model, pamięć 12 h
`AUTO_PAMIEC`); `/api/felgi` z `auto` dokłada `ocena` do felg. Zapytania idą przez `okno.posrednik_ws` do funkcji Supabase
`supabase/functions/wheel-size` (klucz w sekrecie `WHEELSIZE_API_KEY`, dostęp: zalogowany z modułem oferty).
