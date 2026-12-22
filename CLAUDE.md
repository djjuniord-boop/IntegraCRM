# IntegraCRM – mapa programu i zasady pracy

Program desktopowy (Windows, Python + Tkinter) dla Latex Serwis: kontrola eksportu zleceń Integra 7 → CRM,
kalkulator MARŻY i WYNIKI, OFERTY OPON z xPartner (oferty, koszyk, zamówienia), konta i uprawnienia; SERWIS QR
(historia serwisowa z naklejkami QR) – wygaszony w programie, strona z kodów QR działa. Dane wspólne
w Supabase (projekt `latex-serwis-qr`, id `nlrwulrtaocuemfmlfav`). Właściciel i administrator: Daniel
(djjuniord@gmail.com). Interfejs i komunikaty: **po polsku**, prostym językiem dla pracowników serwisu.

## Mapa

| Część | Gdzie | Opis |
|---|---|---|
| Rdzeń okna | `app/gui.py` | start, układ, zakładki wg uprawnień, aktualizacje, obsługa błędów |
| Wygląd | `app/ui.py` | kolory Latex, czcionki, `FlatButton`, `card` – wspólne dla modułów |
| Ustawienia | `app/konfig.py`, `app/ustawienia.py` | lokalne `data/config.json` + firmowe z bazy (`COMPANY`) |
| Logowanie | `app/logowanie.py`, `app/cloud.py` | Supabase Auth przez `urllib` (bez dodatkowych bibliotek), profil, uprawnienia |
| Aktualizacje | `app/updater.py`, `app/version.py` | paczka `app/` z GitHub Releases (oficjalnie: najnowsze wydanie z `main`; testowo: `kanal-beta`); zapas: funkcja `aktualizacja` w Supabase |
| **DZIŚ** | `app/dzis/` | → [`app/dzis/README.md`](app/dzis/README.md) – ekran startowy: oddzwonienia, powiadomienia, marża |
| Rejestr błędów | `app/bledy.py` | każdy błąd → `data/error.log` + Dziennik zmian; nowe miejsca zgłaszaj przez `bledy.zglos` |
| **Kontrola CRM** | `app/kontrola/` | → [`app/kontrola/README.md`](app/kontrola/README.md) – **wygaszona** (`konfig.KONTROLA_WYGASZONA`, decyzja 2026-12-22) |
| **MARŻA** | `app/marza/` | → [`app/marza/README.md`](app/marza/README.md) |
| **WYNIKI** | `app/wyniki/` | → [`app/wyniki/README.md`](app/wyniki/README.md) – wyniki marży dla handlowców |
| **SERWIS QR** | `app/serwis/` | → [`app/serwis/README.md`](app/serwis/README.md) – **wygaszony w programie** (`konfig.SERWIS_WYGASZONY`, decyzja 2026-11-16); strona z kodów QR działa |
| **OFERTY OPON** | `app/oferty/` | → [`app/oferty/README.md`](app/oferty/README.md) – oferty na opony z xPartner, koszyk i zamówienia |
| **Aplikacja Android** | `mobile/` | → [`mobile/README.md`](mobile/README.md) – wyniki, oferty opon i depozyt na telefonie |
| **DEPOZYT** | `app/depozyt/` | → [`app/depozyt/README.md`](app/depozyt/README.md) – spis opon w przechowalni, odhaczanie, lista dla magazyniera z raportu Integry |
| **Powiadomienia** | `app/powiadomienia/` | → [`app/powiadomienia/README.md`](app/powiadomienia/README.md) – „Powiadom serwis” w ofertach, 🔔 w górnym pasku, dymki Windows |
| **Użytkownicy** | `app/uzytkownicy/` | → [`app/uzytkownicy/README.md`](app/uzytkownicy/README.md) |
| Baza i serwer | `supabase/` | → [`supabase/README.md`](supabase/README.md) |
| Testy | `tests/`, `app/selftest.py` | → sekcja „Sprawdzanie” niżej |

Zakładki modułów to klasy `*Mixin` (np. `KontrolaMixin`) łączone w `class App(...)` w `gui.py`.
Metody mixinów korzystają z pól okna (`self.session`, `self.fonts`, `self.pages`…).

## Twarde ograniczenia (złamanie = program nie wystartuje u użytkowników)

1. **`app/start.py` i `app/version.py` nie mogą zmienić miejsca** – stary updater szuka `app/version.py`
   (z linią `VERSION = "x.y.z"`), a `IntegraCRM.exe` uruchamia `app/start.py`.
2. **Tylko biblioteki dołączone do .exe.** Kod z `app/` wczytuje się z folderu, ale biblioteki pochodzą z paczki
   `IntegraCRM.exe` (lista w `launcher.py`). Nowy import spoza tej listy (także ze standardowej biblioteki!)
   wymaga nowej paczki .exe – wtedy dopisz go w `launcher.py` i powiedz właścicielowi, że trzeba pobrać nową paczkę.
3. **Wątki nie dotykają okna.** Praca w tle (`threading.Thread`) → wynik do okna tylko przez `self.after(0, …)`
   / `self.ui(…)`. Dane z okna (`StringVar`, `BooleanVar`) odczytuj przed startem wątku.
4. **`data/` należy do użytkownika** – aktualizacja go nie rusza; nie zapisuj tam niczego bez potrzeby, zapis
   atomowy (`.tmp` + `os.replace`).
5. **Uprawnienia sprawdza baza (RLS), nie program.** Ukrycie zakładki to porządek, nie zabezpieczenie. Wszystko,
   co ma być chronione, musi mieć zasadę dostępu w bazie.
6. **Zawsze online.** Bez logowania program się nie otwiera. Minimalną wersję ustawia `app_config.min_version` –
   decyzja właściciela (2026-10-17): **każde wydanie oficjalne (main) od razu podnosi ją automatycznie** (krok CI
   „Minimalna wersja = wydana”, sekret `SUPABASE_SERVICE_ROLE_KEY`), po sprawdzeniu, że wersja jest do pobrania.
   Dlatego na main idzie tylko wersja sprawdzona na becie – przywrócenie poprzedniej wersji wymaga obniżenia
   `min_version` ręcznie (SQL).
7. **Wydania tylko na wyraźne polecenie właściciela** – także na kanał beta (push na `beta` buduje i wydaje paczkę).
   **Decyzja właściciela (2026-12-22): żadnego wydania (beta ani oficjalnego) bez jego potwierdzenia** – zmianę kończymy, sprawdzamy,
   pokazujemy i czekamy na „wydaj”. Wydanie oficjalne = jeden krok: commit na `beta`, merge do `main` i push obu naraz (budują się
   równolegle; `main` i tak przechodzi wszystkie testy na Windows przed wydaniem).
   Recenzent tylko przy dużych zmianach (nowa funkcja, baza, bezpieczeństwo); przy drobnych poprawkach wystarczą testy.
8. **Aplikacja Android – WZNOWIONA (decyzja właściciela 2026-11-25):** zakładki Wyniki, Oferta opon, Depozyt
   (Zamówień w telefonie nie ma). Zmiana silnika ofert, wzorów WYNIKÓW albo wyszukiwania DEPOZYTU w Panelu = ta sama
   zmiana w `mobile/` (testy zgodności Python↔JS). Push na `beta` buduje APK testowe (wydanie `aplikacja-android-beta`),
   na `main` – oficjalne (`aplikacja-android`); podnieś `mobile/VERSION` przy każdej zmianie aplikacji.

## Jak pracujemy (kontroler + agenci)

> **Przed każdą zmianą przeczytaj [`DECYZJE.md`](DECYZJE.md)** (stałe ustalenia właściciela). **Wydanie wyłącznie
> skryptem `tools/wydaj.sh`** – sam uruchamia testy, przerywa przy pierwszym błędzie i mówi „wydane” dopiero po
> budowie tej zmiany na Windows. `tools/wydaj.sh --tylko-testy` – same testy.

Sesja, z którą rozmawia właściciel, jest **kontrolerem**. Kolejność przy każdej zmianie:

1. **Ustal moduł** z mapy wyżej. Czytaj tylko `CLAUDE.md` + README tego modułu + jego pliki.
   Zmiana w jednym module → agent tego modułu (`.claude/agents/agent-<moduł>.md`): `agent-kontrola`, `agent-marza`,
   `agent-wyniki`, `agent-dzis` (ekran DZIŚ), `agent-serwis`, `agent-oferty` (OFERTY OPON i zamówienia), `agent-depozyt` (DEPOZYT), `agent-android`
   (`mobile/`), `agent-uzytkownicy`, `agent-baza` (Supabase). Zmiana silnika ofert albo wzorów WYNIKÓW = także
   ta sama zmiana w telefonie (agent Android).
   Zmiana w kilku modułach albo w rdzeniu → kontroler sam, po kolei, z agentami jako pomocą.
2. **Agent modułu** zmienia tylko swoje pliki (lista w jego definicji), uruchamia testy i zwraca raport:
   co zmienił, czym sprawdził, czego nie mógł sprawdzić.
3. **Kontroler sprawdza raport agenta** (przegląda zmiany `git diff`, uruchamia testy sam) – nigdy nie
   przyjmuje „zrobione” bez dowodu.
4. **Recenzent** (`.claude/agents/recenzent.md`) – przed każdym wydaniem. Nie widział, jak powstawała zmiana:
   uruchamia program jak nowy użytkownik (zrzuty wszystkich zakładek i okien), przegląda kod i bazę,
   zgłasza problemy. Kontroler poprawia, recenzent sprawdza poprawki.
5. **Wydanie**: podnieś `VERSION`, dopisz `CHANGELOG` (po polsku, z punktu widzenia użytkownika), commit na gałęzi
   `praca/…`, potem `tools/wydaj.sh` → GitHub Actions buduje paczkę, testuje na Windows, wydaje na kanał beta i publikuje stronę SERWIS QR.
   Sprawdź wynik (`gh run list -R djjuniord-boop/IntegraCRM -L 1`).
6. **Audyt końcowy**: doradcy Supabase (bezpieczeństwo, wydajność), stan bazy, porównanie zrzutów przed/po,
   krótkie podsumowanie dla właściciela: co działa, co sprawdzić u siebie, co zostało.

## Kilka rozmów naraz (praca równoległa)

Nad programem może pracować kilka rozmów z Claude jednocześnie. Żeby nie nadpisywać sobie zmian:

1. **Zawsze od świeżego stanu:** przed każdą zmianą `git fetch` i `git pull --rebase` na `beta`; przed wydaniem
   jeszcze raz – i sprawdź `VERSION` na `origin/beta` i ostatnie wydanie (`gh api …/releases/latest`).
2. **`PRACA.md`** – zajmij moduł (wiersz: data, temat, gałąź, pliki), commit + push z `[skip ci]`; po skończeniu
   usuń wiersz. Moduł zajęty przez inną rozmowę → nie ruszaj, powiedz właścicielowi.
3. **Praca na własnej gałęzi** `praca/<temat>` (z niej nic się nie buduje); na `beta` trafia dopiero przy wydaniu,
   po `rebase` na aktualną `origin/beta` i ponownych testach.
4. **Nigdy** `git push --force`, `git reset --hard` na cudze commity ani nadpisywanie `beta`/`main` – odrzucony push
   = `git pull --rebase`, rozwiązanie konfliktu, testy, push.
5. **Wersja:** numer podnosi tylko rozmowa, która w tej chwili wydaje; zawsze od wersji z `origin/beta` (nie z pamięci).
6. **Baza (SQL):** przed nową migracją przejrzyj `supabase/` (najnowsze pliki) i stan bazy – inna rozmowa mogła już
   zmienić tę samą funkcję lub tabelę; `create or replace` nadpisuje cudzą wersję funkcji.
7. **Wspólne pliki** (`app/gui.py`, `app/ui.py`, `app/cloud.py`, `launcher.py`, `tests/ui_smoke.py`, `version.py`,
   `.github/workflows/`) – zmieniaj tylko małymi commitami, od razu push; to tu najczęściej są konflikty.

## Sprawdzanie (obowiązkowe przy każdej zmianie)

Środowisko testowe (Linux): systemowy `python3.12` z `python3-tk` (Tk 8.6 jak w .exe; Tk 9 z `uv` nie obsługuje
wywołań z wątków, a Tk 8.6 z `uv` pada na obrazkach PNG pod Xvfb) + `xvfb-run`:

```bash
apt-get install -y python3-tk             # raz
python3.12 -m venv /tmp/venv && /tmp/venv/bin/pip install pdfplumber pytesseract Pillow openpyxl pypdf matplotlib pyflakes reportlab
/tmp/venv/bin/python -m pyflakes app                      # brakujące nazwy, literówki
/tmp/venv/bin/python tests/check_imports.py               # każdy import wskazuje istniejący moduł
xvfb-run -a /tmp/venv/bin/python tests/run_tests.py [kontrola|marza|wyniki|oferty|koszyk|zamowienia|dzis|serwis|rdzen]   # testy modułów (część WYNIKÓW potrzebuje ekranu – xvfb)
/tmp/venv/bin/python tools/make_fixtures.py /tmp/fx      # dane testowe (bez prawdziwych danych firmy)
INTEGRA_SELFTEST=/tmp/fx xvfb-run -a /tmp/venv/bin/python app/start.py   # ścieżka PDF→OCR→porównanie→mail
xvfb-run -a -s "-screen 0 1600x1000x24" /tmp/venv/bin/python tests/ui_smoke.py . /tmp/zrzuty  # okno jak nowy użytkownik
python3 tests/test_oferty_js.py                           # panel OFERT: każde okno bez błędów JS (systemowy Python z Playwright)
```

`selftest` na Linuksie: `serwis_window: false` jest oczekiwane (okno panelu działa tylko na Windows).
GitHub Actions (Windows) uruchamia testy modułów i importów, a na prawdziwym .exe `selftest`, test okna panelu SERWIS QR i zrzuty ekranu.
Zmiany w bazie: testuj zasady dostępu w transakcji z `set local role authenticated` +
`set_config('request.jwt.claims', '{"email": "…"}', true)` i `rollback` – wzory w `supabase/README.md`.

## Repozytorium i wydania

- `beta` – kanał testowy (wydanie `kanal-beta`); `main` – **kanał oficjalny** (od 1.0.0 normalne wydania dla wszystkich;
  każde podnosi `min_version`, zasada 6). Gałąź `gh-pages` –
  strona dla klientów z kodów QR, **budowana automatycznie** z `app/serwis/` (`tools/build_pages.py`).
- Repozytorium jest **publiczne** (aktualizacje pobierają się bez logowania): żadnych haseł, adresów e-mail
  pracowników ani danych klientów w kodzie. Klucz „anon” Supabase w `cloud.py` jest publiczny z założenia.
- Commity po polsku, opis co i dlaczego. Zmiany w bazie zapisuj w `supabase/` (plik `.sql` z datą/etapem).
- Polecenia usuwające w bazie (`drop`, `delete`) wymagają zatwierdzenia właściciela – przygotuj plik `.sql`
  do wklejenia w SQL Editor i powiedz o tym wprost.
