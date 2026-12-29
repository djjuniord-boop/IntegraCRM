"""Wersja programu i lista zmian (wyświetlana w zakładce Pomoc)."""

VERSION = "1.2.67"
RELEASED = "2026-12-28"

# Domyślne źródło aktualizacji (adres do version.json albo folder). Można je nadpisać
# w Ustawieniach (data/config.json -> update_source). Puste = aktualizacje wyłączone.
DEFAULT_UPDATE_SOURCE = "https://github.com/djjuniord-boop/IntegraCRM/releases/latest/download/version.json"

# Adres odbioru anonimowych statystyk (Google Apps Script). Puste = zdarzenia czekają w kolejce.
STATS_URL = "https://script.google.com/macros/s/AKfycby7Du6o7t6jtA9jDKrAXQsONfz33y1Aga1V4OGrHlBYmrcFo5WV184ttB66bPJOtgqy/exec"

CHANGELOG = [
    {
        "version": "1.2.67",
        "date": "2026-12-29",
        "changes": ["WYNIKI: nowy widok „Kwartały i rok” – wynik każdego kwartału i całego roku w % i w zł, wykres miesięcy z podziałem na kwartały i tabela z sumami; wybór roku (2026, 2027)",
                    "WYNIKI: administrator wpisuje cele na cały rok w jednym oknie („✎ Cele roku…”) – z podpowiedzią z poprzedniego roku; cele trafiają do kalkulatora przy aktualizacji MARŻY",
                    "WYNIKI: czytelniejszy wykres miesiąca (daty, prognoza, różnica do planu na dziś) i kafle z krótkim wyjaśnieniem; poprzednie miesiące jako wykres słupkowy",
                    "Aplikacja na telefon: kwartały i rok także w zakładce Wyniki"],
    },
    {
        "version": "1.2.66",
        "date": "2026-12-28",
        "changes": ["Koszyk należy do konta, a nie do komputera: po zmianie osoby nie widać cudzego koszyka, a zamówienie na oddział spoza Twojego konta jest blokowane (stary, wspólny koszyk zostanie raz opróżniony)",
                    "Poprawka: „Zrób ofertę” nie kasuje już wpisanego klienta (oferty zapisywały się w Historii bez klienta)",
                    "Po udanym zamówieniu oferta sama dostaje status „Zamówiona”, a ponowna wysyłka przez WhatsApp nie cofa statusu",
                    "Wszystkie błędy programu zapisują się w dzienniku; administrator widzi je w Dzienniku zmian („Tylko błędy programu”)",
                    "Po 8 godzinach program pyta, czy go zamknąć – sam się już nie zamyka",
                    "Zakładki KONTROLA i HISTORIA (sprawdzanie CRM) zostały wyłączone"],
    },
    {
        "version": "1.2.64",
        "date": "2026-12-19",
        "changes": ["Nowość – powiadomienia przy ofercie: pod gotową ofertą opon i felg przycisk „🔔 Powiadom serwis” – wybierasz rodzaj (zamówione + umówiony, umówiony, rezygnacja / uwagi), program wypełnia klienta, towar i numer zamówienia z oferty; „Kopiuj do WhatsApp” daje ten sam tekst",
                    "Handlowcy oddziału oferty widzą w górnym pasku „🔔 Powiadomienia (liczba)”, dostają dymek Windows przy nowym powiadomieniu i klikają „Przyjąłem” (jedno kliknięcie zamyka dla wszystkich; wysyłający widzi, kto przyjął)",
                    "„Otwórz w Ofertach” przy powiadomieniu otwiera Historię ofert z tym klientem"],
    },
    {
        "version": "1.2.63",
        "date": "2026-12-19",
        "changes": ["Administrator pracuje wg swoich kratek: zakładki (moduły), części ofert (felgi, czujniki, zamówienia, koszyk, własne ceny) i oddziały – w ofertach, KONTROLI, DEPOZYCIE i na ekranie DZIŚ – jak zaznaczono przy jego koncie",
                    "Uprawnienia administratora zostają: UŻYTKOWNICY, ustawienia, ceny wspólne oddziałów, wgląd w dane wszystkich oddziałów (Historia ofert, Wyniki, faktury i zamówienia xPartner, Dziennik)",
                    "Administrator bez żadnej zaznaczonej kratki ma – jak dotąd – wszystko",
                    "Aplikacja na telefon: to samo (zakładki i oddziały administratora wg kratek)"],
    },
    {
        "version": "1.2.62",
        "date": "2026-12-19",
        "changes": ["Gotowa oferta opon i felg: dwa wyraźne kroki – „1. Dla klienta – PDF oferty” (ceny sprzedaży) i niżej zielona ramka „2. Klient przyjął? Zamów u dostawcy (xPartner)” z przyciskami „Do koszyka: …”, żeby PDF dla klienta nie mylił się z zamówieniem"],
    },
    {
        "version": "1.2.61",
        "date": "2026-12-19",
        "changes": ["Historia ofert: bez tabeli podsumowania – od razu lista ofert",
                    "Historia ofert: szersze i wyższe okno, bez poziomego suwaka; przyciski „Otwórz i odśwież” i „Zamów” jeden pod drugim",
                    "Historia ofert (też w telefonie): przy ofertach kolegów z oddziału zawsze imię i nazwisko zamiast adresu e-mail"],
    },
    {
        "version": "1.2.60",
        "date": "2026-12-19",
        "changes": ["Konta xPartner oddziałów: każdy oddział (Latex Wrocław, Latex Opole, Stangum Opole) może mieć osobne konto API – wyszukiwanie, ceny zakupu i stany, koszyk i zamówienie idą z konta oddziału oferty",
                    "Koszyk ma oddział – ten z oferty, z której dodano pierwszą pozycję (widać go w nagłówku koszyka i przy potwierdzeniu); pozycji z oferty innego oddziału nie da się dołożyć, adres dostawy jest sprawdzany z listą adresów tego oddziału",
                    "Zamówienia xPartner: przełącznik oddziału u góry okna – lista zamówień, zrealizowanych i faktur z konta wybranego oddziału",
                    "Przy kilku oddziałach zamówienie idzie wyłącznie z konta oddziału – dopóki administrator go nie wpisze, zamawianie dla tego oddziału jest wstrzymane (wyszukiwanie działa kontem podstawowym)",
                    "UŻYTKOWNICY → konto osoby: jedna tabela kont xPartner – konto podstawowe i konto każdego oddziału (login, hasło, stan)",
                    "Aplikacja na telefon: wyszukiwanie z konta oddziału oferty"],
    },
    {
        "version": "1.2.59",
        "date": "2026-12-18",
        "changes": ["Konta z kilkoma oddziałami: pasek oddziału na górze ofert – oferta opon (z czujnikami) i oferta felg mają każda swój oddział; każda nowa oferta (także nowe szukanie po gotowej ofercie) zaczyna bez oddziału; bez wyboru program nie szuka, nie liczy i nie robi PDF",
                    "Zmiana oddziału gotowej oferty tylko z potwierdzeniem – oferta przelicza się i zapisuje z nowym oddziałem; oferta otwarta z Historii wraca ze swoim oddziałem",
                    "Historia ofert: oddział przy każdej ofercie i filtr oddziału",
                    "Ostrzeżenie, gdy auto (numer rejestracyjny) miało już ofertę w innym oddziale",
                    "Nazwa pliku PDF zaczyna się od oddziału (LATEX_WROCLAW, LATEX_OPOLE, STANGUM)",
                    "Aplikacja na telefon: ten sam wybór oddziału oferty i oddział w Historii"],
    },
    {
        "version": "1.2.58",
        "date": "2026-12-18",
        "changes": ["Oddział Stangum Opole w ofertach: PDF ofert opon i felg w kolorach Stangum (pomarańczowy) z logo i danymi kontaktowymi Stangum",
                    "Ceny Stangum (marża, usługi) ustala administrator osobno – jak dla Wrocławia; w Ustawieniach administrator wybiera, którego oddziału ceny zmienia",
                    "Zmiana „Oddział na PDF” w gotowej ofercie przelicza ją cenami tego oddziału"],
    },
    {
        "version": "1.2.57",
        "date": "2026-12-11",
        "changes": ["Oferty opon (też wybór opon do felg) i aplikacja na telefon: wyniki zawsze ułożone od najtańszego zakupu brutto – po każdym wyszukaniu; inne sortowanie nadal można wybrać"],
    },
    {
        "version": "1.2.56",
        "date": "2026-12-11",
        "changes": ["Oferty opon, oferta felg (lista felg i wybór opon do felg) i aplikacja na telefon: kratka „pokazuj od 4 sztuk” – domyślnie zaznaczona, chowa pozycje, których w xPartner jest mniej niż 4 szt.; odznacz, aby zobaczyć wszystkie"],
    },
    {
        "version": "1.2.55",
        "date": "2026-12-09",
        "changes": ["PDF oferty na opony: zdjęcia przy wszystkich oponach (wcześniej tylko przy pierwszych trzech); PDF administratora nie czeka na xPartner – brakujące zdjęcia dociągają się w tle",
                    "PDF porównania opon: przy samych oponach „razem” zamiast „komplet z usługami”",
                    "Aplikacja na telefon: długa oferta PDF przechodzi na drugą stronę zamiast ucinać dół",
                    "Grafika na Facebooka: podgląd mieści się na niższym ekranie, mniejsze zdjęcie opony przy 2–3 kompletach, sezon letni od września z przyszłym rokiem, poprawione teksty tła „jasne”"],
    },
    {
        "version": "1.2.54",
        "date": "2026-12-09",
        "changes": ["Grafika na Facebooka: gdy felga ma kilka zdjęć, program sam wybiera to od frontu (najbardziej okrągłe)",
                    "Grafika na Facebooka: suwak „Obrót 3D (felga z profilu)” – przybliża widok od frontu felgi sfotografowanej pod kątem (bez AI; czego nie widać na zdjęciu, nie da się pokazać)"],
    },
    {
        "version": "1.2.53",
        "date": "2026-12-09",
        "changes": ["Grafika na Facebooka: przy każdym komplecie suwaki „Obrót” i „Szerokość” – do wyprostowania felgi sfotografowanej z boku; przycisk „↺ prosto” przywraca"],
    },
    {
        "version": "1.2.52",
        "date": "2026-12-09",
        "changes": ["Grafika na Facebooka: podgląd można przybliżyć kółkiem myszy (do 400%), przesunąć przeciągając i wrócić do całości dwuklikiem – np. żeby sprawdzić dopasowanie felgi w oponie"],
    },
    {
        "version": "1.2.51",
        "date": "2026-12-09",
        "changes": ["Grafika na Facebooka: felgi wyraźniejsze – białe tło usuwane tylko wokół felgi i między ramionami, jasne miejsca na ramionach zostają (koniec z „dziurami”); zdjęcia zmniejszane gładko",
                    "Grafika na Facebooka: zdjęcie opony przy trzecim kole nie wychodzi poza grafikę; po dołożeniu opon nagłówek zmienia się na „Komplet kół …”"],
    },
    {
        "version": "1.2.50",
        "date": "2026-12-09",
        "changes": ["PDF oferty na opony: dół oferty (kalkulacja, telefony) nie nachodzi już na stopkę – gdy treść się nie mieści, strona zmniejsza się proporcjonalnie (jak w PDF felg); to samo w porównaniu opon",
                    "PDF oferty na opony ze zdjęciem: etykieta UE pod ceną, mniejsza",
                    "PDF oferty na opony: gdy w ofercie są same opony, w ramce ceny jest „Razem” zamiast „Komplet z usługami”",
                    "Aplikacja na telefon: te same poprawki PDF"],
    },
    {
        "version": "1.2.49",
        "date": "2026-12-09",
        "changes": ["Grafika na Facebooka: po dołożeniu felgi (albo innej zmianie oferty) grafika pokazuje aktualne komplety i ceny; teksty zmienione ręcznie zostają"],
    },
    {
        "version": "1.2.48",
        "date": "2026-12-09",
        "changes": ["Zdjęcia opon: program sam zapisuje w bazie zdjęcia opon z xPartner (bieżnik) – dla opon, które pojawiają się w ofertach",
                    "PDF oferty na opony: przy oponie jest jej zdjęcie (gdy jest w bazie); bez zdjęcia PDF wygląda jak dotąd",
                    "Grafika na Facebooka: przy każdym kole małe zdjęcie opony; można je wyłączyć albo wybrać inne zdjęcie",
                    "Aplikacja na telefon: zdjęcie opony także w PDF oferty"],
    },
    {
        "version": "1.2.47",
        "date": "2026-12-09",
        "changes": ["Grafika na Facebooka: ładniejsza opona – ciemna guma ze światłem, bieżnik na obwodzie, białe tło zdjęcia felgi usuwane (między ramionami widać wnętrze koła); można to wyłączyć",
                    "Grafika: na ciemnych tłach logo „LATEX AUTO SERWIS” w bieli (ten sam styl, bez napisu „Opony Felgi Serwis”)"],
    },
    {
        "version": "1.2.46",
        "date": "2026-12-09",
        "changes": ["Grafika na Facebooka: koła z oponą – wokół zdjęcia felgi rysowana jest opona (można wyłączyć); suwaki powiększenia i położenia zdjęcia w każdym komplecie",
                    "Grafika: nowe logo Latex bez tła – białe na ciemnych tłach, kolorowe na jasnych (do wyboru też dawne logo w białej ramce)"],
    },
    {
        "version": "1.2.45",
        "date": "2026-12-09",
        "changes": ["Grafika na Facebooka: długie teksty nie wychodzą poza grafikę (mniejsza czcionka, potem „…”), stopka i cena „od” nie nachodzą na inne elementy",
                    "Grafika: tytuł do 3 linii, zalety można dodawać i usuwać, w każdym komplecie można wyłączyć albo zmienić zdjęcie felgi",
                    "Grafika: zmiana tła zmienia też teksty sezonu (jeśli nie były zmieniane ręcznie); zmiany zostają po zamknięciu okna, „Przywróć z oferty” pyta przed skasowaniem",
                    "Grafika: zapis czeka na wczytanie zdjęć, czytelny komunikat zamiast błędu po angielsku; plik z datą w nazwie"],
    },
    {
        "version": "1.2.44",
        "date": "2026-12-09",
        "changes": ["Felgi: nowy przycisk „🖼 Grafika na Facebooka” – z oferty felg program składa gotowy post pionowy 1080×1350 (zdjęcia felg, rozmiary, ceny kompletów, zalety, dane oddziału)",
                    "W edytorze grafiki można zmienić wszystko: tło (zima, lato, całoroczne, jasne), tytuł, pasek, auto, cenę „od”, każdy komplet (nagłówek, rozmiar, opisy, cena, opona), ikony zalet i stopkę; zapis do PNG albo od razu do WhatsApp"],
    },
    {
        "version": "1.2.43",
        "date": "2026-12-07",
        "changes": ["Bezpieczeństwo: historia ofert – pola „ilość” i „TPMS” przyjmują tylko liczby (zabezpieczenie przed wklejeniem kodu przez zapisaną ofertę; to samo w aplikacji na telefon)",
                    "Bezpieczeństwo: eksport DEPOZYTU do Excela i historii KONTROLI do CSV zapisuje teksty zawsze jako tekst – Excel nie potraktuje ich jak formuły"],
    },
    {
        "version": "1.2.42",
        "date": "2026-12-03",
        "changes": ["PDF ofert na felgi: za ofertą każda felga ma swoją stronę z dużymi zdjęciami, parametrami i ceną za 1 szt. (pole „Dołącz strony ze zdjęciami felg”, domyślnie zaznaczone)"],
    },
    {
        "version": "1.2.41",
        "date": "2026-12-03",
        "changes": ["DEPOZYT: usuwanie pozycji – prawy przycisk → „Usuń pozycję…”. Pozycja znika z programu, z arkusza Google i z telefonów, w historii zostaje wpis (kto i kiedy)",
                    "DEPOZYT: przycisk „Usunięte” – lista usuniętych pozycji z możliwością przywrócenia",
                    "Arkusz Google: usunięcie wiersza w arkuszu też usuwa pozycję w programie (najwyżej 10 naraz – większe usunięcie wiersze przywracają)"],
    },
    {
        "version": "1.2.40",
        "date": "2026-12-02",
        "changes": ["Uwagi dla klienta mają teraz przycisk „Zapisz uwagi” i informację „✔ zapisane” – tak samo jak uwagi do oferty (oferty opon i felg)"],
    },
    {
        "version": "1.2.39",
        "date": "2026-12-02",
        "changes": ["Oferta felg wczytana z Historii ofert: PDF i kafelki mają znowu zdjęcia felg (wcześniej „brak zdjęcia”)"],
    },
    {
        "version": "1.2.38",
        "date": "2026-12-02",
        "changes": ["Historia ofert: oferta felg w skrócie – felgi A/B/C, opony 1/2/3 i mała tabela z ceną każdego kompletu",
                    "Oferty opon i felg: przycisk „👁 Pokaż marżę” – marża netto w złotych (towar i usługi razem, przy kilku oponach dla każdego zestawu); tylko na ekranie, nigdy w PDF",
                    "Oferty opon i felg: pole „Uwagi dla klienta” – tekst drukuje się na PDF nad telefonem i zapisuje w Historii",
                    "Otwarcie oferty opon z Historii, gdy otwarty był widok Felgi, przełącza teraz na Opony"],
    },
    {
        "version": "1.2.37",
        "date": "2026-12-01",
        "changes": ["Felgi: przy wyborze opon do felg można zaznaczyć kratkami do 3 opon i dodać je naraz („➕ Dodaj zaznaczone do felg”) – bez wracania po każdą oponę osobno"],
    },
    {
        "version": "1.2.36",
        "date": "2026-12-01",
        "changes": ["PDF felgi × opony: w kafelkach widać cenę każdej usługi osobno (czujniki, wymiana, przechowalnia), np. „4 × 150,00 zł = 600,00 zł”, z przekreśloną ceną przy rabacie",
                    "PDF felgi × opony: opona opisana czytelniej – nazwa, rozmiar, sezon i etykieta UE (opory, mokra, hałas) w osobnych polach oraz cena za 1 szt.",
                    "PDF felgi × opony: każda kratka ma podpis „ZESTAW A1 – felga A + opona 1” i „cały komplet”; usunięto opis „Wybierz kratkę”",
                    "PDF ofert na felgi: długie nazwy opon w kafelkach nie wychodzą już poza ramkę"],
    },
    {
        "version": "1.2.35",
        "date": "2026-12-01",
        "changes": ["Felgi: do oferty można dodać do 3 opon – PDF „Wybierz felgę i oponę”: felgi w kolumnach, opony w wierszach, w każdej kratce cena całego kompletu (klient podaje numer kratki, np. B2)",
                    "PDF ofert na felgi: na górze czytelne kafelki „W cenie kompletu” (opony, czujniki, montaż, przechowalnia) zamiast długiego zdania",
                    "PDF ofert na felgi: w środku tylko Felgi / Opony / Usługi z ceną kompletu; opona opisana krótko (producent, model, rozmiar)"],
    },
    {
        "version": "1.2.34",
        "date": "2026-11-28",
        "changes": ["Oferty opon: „*” w nazwie bieżnika (np. Hankook WINTER I*CEPT, Gislaved EURO*FROST) nie jest już traktowane jako homologacja BMW – BMW (*) tylko, gdy gwiazdka stoi osobno („XL *”, „*MO”) albo xPartner podaje homologację BMW",
                    "Oferty opon: gwiazdka w oponach motocyklowych, przemysłowych i ciężarowych (oznaczenie nośności) nie jest homologacją BMW"],
    },
    {
        "version": "1.2.33",
        "date": "2026-11-27",
        "changes": ["PDF oferty na felgi: dół oferty (warunki, telefon) nie nachodzi już na stopkę – przy długiej kalkulacji układ jest ciaśniejszy, a w razie potrzeby strona zmniejsza się, żeby wszystko zmieściło się na jednej stronie",
                    "PDF porównania felg: ta sama poprawka stopki"],
    },
    {
        "version": "1.2.32",
        "date": "2026-11-27",
        "changes": ["PDF oferty na felgi: w kalkulacji bez opisu technicznego felgi i bez indeksów / kodów xPartner",
                    "PDF oferty na felgi: rabaty widoczne – kolumna „Rabat”, cena przed i po rabacie, „W tym oszczędzasz”; w porównaniu felg „(rabat …%)”",
                    "PDF oferty na felgi: opona bez słowa „DEMO” w nazwie",
                    "Oferta na felgi zmieniona po zrobieniu PDF (np. inna opona) zapisuje się jako NOWA oferta – poprzednia zostaje w Historii ofert"],
    },
    {
        "version": "1.2.31",
        "date": "2026-11-27",
        "changes": [
            "DEPOZYT: lista z raportu nie podstawia już innego numeru – numer różniący się literą/cyfrą (np. DW6JT408 i DW6JT48) to „brak opon w depozycie” z podpowiedzią „w spisie podobny numer…”; łączy tylko numery zgodne albo z pomylonymi O/0, I/1, B/8",
            "DEPOZYT: przewijanie w poziomie w spisie i na liście z raportu; klik w nagłówek kolumny zwija ją (▸) i zostawia więcej miejsca, drugi klik – przywraca",
        ],
    },
    {
        "version": "1.2.30",
        "date": "2026-11-27",
        "changes": ["Felgi: zdjęcia z bazy dla wszystkich – pracownicy nie logują się do xPartner (wersja sprawdzona na becie 1.2.29)",
                    "Felgi: to samo zdjęcie nie jest pobierane dwa razy, gdy administrator ogląda felgi w trakcie pobierania w tle"],
    },
    {
        "version": "1.2.29",
        "date": "2026-11-27",
        "changes": ["Felgi: zdjęcia z bazy – pracownicy nie muszą logować się do xPartner (bez okienka logowania)",
                    "Felgi: nowe zdjęcia pobiera w tle administrator przy wejściu w Oferty; felga jeszcze bez zdjęcia ma napis „zdjęcie wkrótce”",
                    "Ustawienia → Felgi (administrator): ile felg ma zdjęcie w bazie i postęp pobierania",
                    "Zdjęcia felg w PDF ofert także u pracowników (wbudowane z bazy)"],
    },
    {
        "version": "1.2.28",
        "date": "2026-11-27",
        "changes": ["Felgi: po wybraniu auta pasek pokazuje „Dla mechanika” – mocowanie (śruby/nakrętki, gwint), moment dokręcenia i ciśnienie (przy kilku rozmiarach – od–do)"],
    },
    {
        "version": "1.2.27",
        "date": "2026-11-27",
        "changes": ["Felgi – szybkie polecenie z autem: numer generacji jest brany pod uwagę („vw golf 7 2013” = Golf Mk7, a nie Mk6), a gdy rok obejmuje dwie generacje bez numeru, widać obie w nazwie auta"],
    },
    {
        "version": "1.2.26",
        "date": "2026-11-27",
        "changes": ["Oferty: przyciski Opony / Czujniki TPMS / Felgi nie ściskają się w wąskim oknie (nagłówek przechodzi do drugiej linii)",
                    "Oferty: ikona opony widoczna także na Windows 10",
                    "Felgi: wyszukiwanie po rozmiarze nie kończy się już błędem „statement timeout” (poprawka w bazie, działa od razu)"],
    },
    {
        "version": "1.2.25",
        "date": "2026-11-27",
        "changes": ["Uprawnienia: Oferty włączane osobno – opony, felgi, czujniki TPMS, własne ceny i rabaty, dobór po aucie; nowa grupa „Oferty i xPartner” w oknie konta",
                    "Uprawnienia: najwyższy rabat w ofertach dla każdej osoby (ustawia administrator; niższy z dwóch wygrywa) i „Kopiuj uprawnienia z konta”",
                    "Oferty: bez uprawnienia do cen – w ofercie tylko ceny wyliczone (pola cen i rabatów ukryte)",
                    "Dobór po aucie: licznik zapytań liczony tylko przez serwer, szybkie polecenie felg pyta wheel-size tylko, gdy wpiszesz markę auta",
                    "Zakładka „Oferty opon” nazywa się teraz „Oferty” (opony, felgi, czujniki TPMS)",
                    "Pomoc: opis felg i doboru po aucie"],
    },
    {
        "version": "1.2.24",
        "date": "2026-11-27",
        "changes": ["Dobór po aucie: licznik zapytań API dla całej firmy – administrator widzi w Ustawieniach → Felgi zużycie dziś (kto ile) i z 7 dni oraz ustawia dzienny limit",
                    "Dobór po aucie: przy 80% dziennego limitu ostrzeżenie dla pracownika, po limicie jasny komunikat zamiast błędu"],
    },
    {
        "version": "1.2.23",
        "date": "2026-11-27",
        "changes": ["Felgi: szybkie polecenie z autem – np. „audi a4 b9 2021 alu” albo „vw golf mk8” dobiera felgi do auta (rozmiary z wheel-size, ocena dopasowania)",
                    "Felgi: przycisk „Wyczyść wszystko” jak w oponach",
                    "Felgi: usunięcie felgi z oferty nie kasuje wybranych opon i czujników (znikają dopiero po „usuń”, wyczyszczeniu albo nowym wyszukiwaniu)",
                    "Felgi: pole „Ilość czujników” przy wybranym czujniku TPMS (i ilość opon przy oponach)",
                    "Oferty: okno zawsze otwiera się na oponach"],
    },
    {
        "version": "1.2.22",
        "date": "2026-11-27",
        "changes": ["🚗 Dobierz po aucie (felgi i opony): marka, model, rok, wersja → rozstaw śrub, otwór, mocowanie, moment dokręcenia, ciśnienie, rozmiary fabryczne i zamienniki",
                    "Felgi: wyszukiwanie dla wybranego auta – przy każdej felgi ocena: pasuje fabrycznie / pasuje (z pierścieniem) / sprawdź ET / nie pasuje; niepasujące ukryte",
                    "Oferta felg: „Dobrane do: …” na PDF z przełącznikiem, dane dla mechanika na karcie oferty",
                    "Oferta opon: rozmiar z auta od razu do szybkiego polecenia, auto do oferty (Pojazd na PDF)"],
    },
    {
        "version": "1.2.21",
        "date": "2026-11-26",
        "changes": ["Ustawienia ofert w zakładkach: Ogólne, Oferty opon, Felgi, Koszyk i zamówienia, PDF i oddziały – więcej rzeczy ustawisz sam w programie",
                    "Felgi: własne ustawienia cen (we Wrocławiu ustawia administrator) – marża % albo stała kwota wg progów, osobna marża na czujniki TPMS, zaokrąglanie, najwyższy rabat; montaż, TPMS i przechowalnia z cennika ofert opon",
                    "Felgi: w ustawieniach – ile felg w ofercie, co robić przy złej średnicy opon (blokada albo ostrzeżenie), domyślny montaż i rodzaj auta, ukrywanie felg DEMO, kafelków na stronę",
                    "Opony: zaokrąglanie ceny do 1, 5 albo 10 zł, najwyższe rabaty, liczba wyników na stronę, edycja wszystkich klas marek (premium, średnia, budżetowa)",
                    "PDF: własne teksty dla każdego oddziału (warunki oferty, napisy w ramce kontaktu i w porównaniach)",
                    "Koszyk: bezpiecznik – najwięcej sztuk jednej pozycji w koszyku (we Wrocławiu ustawia administrator)",
                    "Felgi: oferta trafia do Historii dopiero po PDF, WhatsApp albo uwagach (nie po samym kliknięciu felgi); ceny opon i czujników zawsze prosto z xPartner"],
    },
    {
        "version": "1.2.20",
        "date": "2026-11-26",
        "changes": ["Felgi: oferta wygląda i działa jak oferta opon – rabaty (felgi, opony, montaż), własne ceny, ilości i usługi, uwagi, Zamów w xPartner, WhatsApp, zapis w Historii ofert (znaczek „felgi”)",
                    "Felgi: do 3 felg w jednej ofercie – każda to osobna propozycja z własnym PDF, plus PDF „porównanie” (wszystkie felgi na jednej stronie, klient wybiera)",
                    "Felgi: gdy opony mają inną średnicę niż felga – czerwony komunikat i blokada PDF tej propozycji"],
    },
    {
        "version": "1.2.19",
        "date": "2026-11-26",
        "changes": ["Felgi: zdjęcie felgi pojawia się w ofercie PDF (wcześniej puste pole)"],
    },
    {
        "version": "1.2.18",
        "date": "2026-11-26",
        "changes": ["Felgi: nowa oferta PDF w układzie jak oferta opon – duże zdjęcie felgi (i miniatury pozostałych zdjęć), parametry (rozmiar, rozstaw, ET, otwór, indeks, kod producenta), cena za sztukę i za komplet, kalkulacja z netto i VAT, numer oferty i termin ważności"],
    },
    {
        "version": "1.2.17",
        "date": "2026-11-26",
        "changes": ["Felgi: informacja diagnostyczna o pobieraniu zdjęć z kart produktów xPartner (pod wynikami)"],
    },
    {
        "version": "1.2.16",
        "date": "2026-11-26",
        "changes": [
            "Felgi: indeks xPartner i kod producenta w wynikach, w ofercie i w PDF (także przy oponach i czujnikach w komplecie)",
            "Felgi – komplet: opony i czujniki TPMS wybiera się w pełnych zakładkach Opony / Czujniki TPMS (przycisk „➕ do felg”), jak przy zwykłym szukaniu",
            "Felgi: poprawiony wygląd pola „Montaż i depozyt”; wyniki pokazują się po 20; lista producentów obejmuje wszystkie znalezione felgi (np. GMP przy 5x112)",
            "Felgi: „stal”, „stalówki”, „alu”, „alufelgi” działają w szybkim poleceniu; marka auta szukana też w modelu felgi",
            "Felgi – zdjęcia: gdy strona xPartner wymaga zalogowania, program pokazuje okienko logowania zamiast cicho pomijać zdjęcia",
        ],
    },
    {
        "version": "1.2.15",
        "date": "2026-11-26",
        "changes": [
            "Felgi: zdjęcia pobierają się dla wszystkich felg na liście (wcześniej tylko dla pierwszych 80)",
        ],
    },
    {
        "version": "1.2.14",
        "date": "2026-11-26",
        "changes": [
            "Felgi: więcej zdjęć – gdy konfigurator xPartner nie ma zdjęcia, program bierze je z karty produktu w xPartner; ikona zostaje tylko przy felgach bez żadnego zdjęcia w xPartner",
        ],
    },
    {
        "version": "1.2.13",
        "date": "2026-11-26",
        "changes": [
            "Felgi: naprawione pobieranie zdjęć z xPartner (zdjęcia się nie pokazywały, a program niepotrzebnie otwierał okienko logowania)",
        ],
    },
    {
        "version": "1.2.12",
        "date": "2026-11-26",
        "changes": [
            "Felgi: zdjęcia z konfiguratora xPartner w wynikach, w ofercie i w PDF dla klienta; za pierwszym razem program może poprosić o zalogowanie do xPartner w osobnym okienku (raz – potem pamięta)",
        ],
    },
    {
        "version": "1.2.11",
        "date": "2026-11-26",
        "changes": [
            "Felgi: wpisana marka auta (np. „vw”) jest na początku wyników, felgi marek pokrewnych (Audi, Skoda, Seat) dopiero po nich",
        ],
    },
    {
        "version": "1.2.10",
        "date": "2026-11-26",
        "changes": [
            "Oferty: nowa zakładka „⚙️ Felgi” – szukanie felg z oferty xPartner po rozstawie, średnicy, ET, otworze, marce auta albo felgi; wyniki jako kafelki",
            "Oferta na same felgi albo komplet: felgi + opony z oferty opon + czujniki TPMS + montaż + depozyt, z ofertą PDF i dodaniem do koszyka xPartner",
            "Ustawienia: marża na felgi (domyślnie 13%), we Wrocławiu ustala administrator",
        ],
    },
    {
        "version": "1.2.9",
        "date": "2026-11-26",
        "changes": [
            "Oferty: rozmiar wpisany bez „C” (np. 2057516) pokazuje też opony dostawcze tego rozmiaru (205/75 R16C) – oznaczone niebieskim znaczkiem „C” przy nośności; wpisanie „C” (2057516c) dalej pokazuje tylko dostawcze",
        ],
    },
    {
        "version": "1.2.8",
        "date": "2026-11-25",
        "changes": [
            "DEPOZYT: wczytana lista z raportu Integry zapisuje się też w bazie – magazynier otworzy ją w aplikacji na telefonie (bez nazw klientów)",
        ],
    },
    {
        "version": "1.2.7",
        "date": "2026-11-25",
        "changes": [
            "DEPOZYT – „⚙ Ustawienia” dla administratora: sezon otwierany na start, ukrywanie starych sezonów (archiwum), kolejność regałów na liście i wydruku dla magazyniera, kto może cofać „przywiezione” i zmieniać numer/lokalizację",
            "DEPOZYT: koniec oznaczenia pomarańczowego „do wyjaśnienia” – dawne pozycje mają tę informację w komentarzu („przywiezione bez wymiany – nowa lokalizacja”)",
        ],
    },
    {
        "version": "1.2.6",
        "date": "2026-11-25",
        "changes": [
            "DEPOZYT: wydruk listy z harmonogramu wizyt bez kolumn auta i klienta – za to z godziną wizyty; zostają lokalizacja, numer, ilość/sezon i uwagi",
        ],
    },
    {
        "version": "1.2.5",
        "date": "2026-11-25",
        "changes": [
            "DEPOZYT: odświeżanie co 10 s działa także wtedy, gdy pracujesz w innym oknie (np. w arkuszu Google) – wcześniej tylko przy aktywnym oknie Panelu",
        ],
    },
    {
        "version": "1.2.4",
        "date": "2026-11-25",
        "changes": [
            "DEPOZYT: zmiany innych osób i z arkusza Google pojawiają się same w ciągu ok. 10 sekund – bez klikania „Odśwież” i bez skakania listy",
        ],
    },
    {
        "version": "1.2.3",
        "date": "2026-11-25",
        "changes": [
            "DEPOZYT – lista z raportu: nowe kolumny „Ilość (spis)” (puste w spisie = komplet; 1, 2, 3 szt. albo np. „1 + 3 = 4 szt.”, gdy opony leżą w dwóch miejscach) i „Sezon (spis)” (ZIMA / LATO); ostrzeżenia „NIEPEŁNY KOMPLET” i „w spisie opony LETNIE”; to samo na wydruku",
        ],
    },
    {
        "version": "1.2.2",
        "date": "2026-11-25",
        "changes": [
            "DEPOZYT: przycisk „↺ Ostatnia lista” – po zamknięciu okna listy (albo programu) wracasz do ostatnio wczytanego raportu z Integry bez ponownego wczytywania pliku; stan „przygotowane” i „przywiezione” jest zawsze aktualny",
        ],
    },
    {
        "version": "1.2.1",
        "date": "2026-11-25",
        "changes": [
            "DEPOZYT: „Wczytaj raport z Integry” przyjmuje też Excel z harmonogramem wizyt (.xls / .xlsx) – pokazuje, które auta umówione na dany dzień mają opony w depozycie, z lokalizacją, ułożone po regałach (do druku)",
        ],
    },
    {
        "version": "1.2.0",
        "date": "2026-11-25",
        "changes": [
            "Nowa zakładka DEPOZYT: spis opon w przechowalni z lokalizacjami – wspólny dla całego oddziału, na żywo",
            "„Przywiezione” jednym kliknięciem (dwuklik, spacja albo Enter) – zapisuje datę, godzinę i kto zaznaczył; cofnięcie z potwierdzeniem",
            "Szukanie numeru także z literówką (O/0, I/1, B/8, jedna-dwie złe litery) i wśród numerów w uwagach; komentarze, „do wyjaśnienia”, historia zmian, duplikaty, eksport do Excela",
            "„Wczytaj raport z Integry”: raport przechowalni na jutro → lista dla magazyniera ułożona po regałach do druku; raport z minionych dni → co nie jest odhaczone, czego nie ma w spisie, inna marka, niski bieżnik",
        ],
    },
    {
        "version": "1.1.27",
        "date": "2026-11-24",
        "changes": [
            "Porządki w Marży i rdzeniu programu – usunięte nieużywane fragmenty; działanie bez zmian",
        ],
    },
    {
        "version": "1.1.26",
        "date": "2026-11-24",
        "changes": [
            "Kontrola CRM: porządki – usunięte pozostałości po porównywaniu zrzutów ekranu z CRM (od dawna nieużywane); sprawdzanie działa bez zmian",
        ],
    },
    {
        "version": "1.1.25",
        "date": "2026-11-24",
        "changes": [
            "Oferty: porządki w programie – usunięte nieużywane fragmenty (otwieranie starych arkuszy Excel, linki do ulotek xPartner); działanie bez zmian",
        ],
    },
    {
        "version": "1.1.24",
        "date": "2026-11-24",
        "changes": [
            "Historia ofert: usunięty przycisk „XLSX” przy starych ofertach – program nie tworzy arkuszy Excel z ofertą",
        ],
    },
    {
        "version": "1.1.23",
        "date": "2026-11-24",
        "changes": [
            "Oferta PDF: pozycja „Czujnik ciśnienia TPMS (z montażem)” nazywa się teraz „Obsługa czujnika ciśnienia TPMS przy wymianie opony” – to dopłata za wymianę opony na feldze z czujnikiem, nie sprzedaż czujnika",
            "W programie: „Koła z TPMS” (ile kół ma czujniki) i „Obsługa TPMS”; w Ustawieniach „Obsługa czujnika TPMS przy wymianie – za 1 koło”",
        ],
    },
    {
        "version": "1.1.22",
        "date": "2026-11-24",
        "changes": [
            "Oferty – Latex Wrocław: ceny usług (wymiana kół, czujnik TPMS, przechowalnia) są wspólne dla oddziału i zmienia je tylko administrator, tak jak marżę; pracownik widzi je w Ustawieniach bez możliwości zmiany",
        ],
    },
    {
        "version": "1.1.21",
        "date": "2026-11-23",
        "changes": [
            "Wyniki wyszukiwania: opony run flat mają czerwony znaczek „RFT” przy nazwie modelu",
            "Oferta PDF (także porównanie): przy oponie run flat dopisane „RUN FLAT” – klient od razu widzi, co jest wyceniane",
        ],
    },
    {
        "version": "1.1.20",
        "date": "2026-11-23",
        "changes": [
            "Homologacja opon brana z danych xPartner – np. Pirelli z oznaczeniem NC0 jest teraz widoczna jako Porsche (wcześniej bez homologacji); w kolumnie „Homol.” widać dokładny kod (NC0, MO1, AO…), a filtr zna też inne marki (Maserati, Alfa Romeo, Ferrari…)",
        ],
    },
    {
        "version": "1.1.19",
        "date": "2026-11-23",
        "changes": [
            "Szybkie polecenie szuka też po indeksie xPartner (np. 258797), kodzie producenta (np. 3940900) i kodzie EAN – pokazuje oferty w rozmiarze tej opony, a samą oponę podświetla na niebiesko",
        ],
    },
    {
        "version": "1.1.18",
        "date": "2026-11-23",
        "changes": [
            "Koszyk: gdy xPartner pokazuje „50+”, można zamówić więcej niż 50 szt. – program nie blokuje już pozycji komunikatem „W xPartner jest tylko 50 szt.”; ile faktycznie przyjęto, widać w odpowiedzi xPartner po zamówieniu",
        ],
    },
    {
        "version": "1.1.17",
        "date": "2026-11-21",
        "changes": [
            "Koszyk: przy zamówieniu powyżej 50 sztuk program nie pisze już błędnie „na pewno z Bydgoszczy”, gdy bliższy magazyn pokazuje „50+” – wtedy jest „może Bydgoszcz”",
            "Dokładniejszy opis: „pojedzie co najmniej częściowo z Bydgoszczy” (xPartner może podzielić zamówienie między magazyny)",
            "Ustawienia ofert: nowe pole „Dostawa z magazynu Bydgoszcz” – czas dostawy (domyślnie „ok. 48 h”) można zmienić",
        ],
    },
    {
        "version": "1.1.16",
        "date": "2026-11-21",
        "changes": [
            "Koszyk: opony z magazynu Bydgoszcz (dostawa ok. 48 h) są wyróżnione – „⏱ ok. 48 h”, gdy tylko tam jest wystarczająca ilość, albo „może Bydgoszcz”, gdy są też w bliższych magazynach; ostrzeżenie także w podsumowaniu przed wysłaniem",
            "Po zamówieniu i w „Zamówienia → Otwarte” widać, które zamówienie idzie z Bydgoszczy",
        ],
    },
    {
        "version": "1.1.15",
        "date": "2026-11-20",
        "changes": [
            "Zrealizowane: pod wybranym subkontem/oddziałem pokazują się tylko zamówienia potwierdzone przez xPartner dla tego oddziału; faktury bez przypisanego oddziału (xPartner nie oddaje jeszcze zamówienia – „tylko z faktury”/„bez zamówienia”) nie zaśmiecają już listy innego oddziału. Widać je pod „wszystkie subkonta”, a gdy xPartner udostępni zamówienie (zwykle po dobie), same trafiają do właściwego oddziału",
        ],
    },
    {
        "version": "1.1.14",
        "date": "2026-11-20",
        "changes": [
            "Zrealizowane – filtr subkonta: „tylko z faktury” (realne zamówienie, którego xPartner chwilowo nie oddaje) jest widoczne przy wybranym oddziale, ale „faktura bez zamówienia” (zakup telefoniczny/w hurtowni/korekta – bez rozpoznanego oddziału) już nie zaśmieca listy innego oddziału; widać ją pod „wszystkie subkonta”",
        ],
    },
    {
        "version": "1.1.13",
        "date": "2026-11-20",
        "changes": [
            "Zrealizowane: zamówienia znane tylko z faktury (xPartner nie zwraca ich przez API, więc bez rozpoznanego oddziału) nie znikają już przy wybranym subkoncie – pokazują się zawsze, oznaczone „tylko z faktury”, żeby żadna faktura nie zgubiła się przez filtr",
        ],
    },
    {
        "version": "1.1.12",
        "date": "2026-11-20",
        "changes": [
            "Program nie da się już otworzyć kilka razy naraz – druga próba uruchomienia nie tworzy kolejnego okna, tylko przywraca to już otwarte (Windows). Aktualizacja restartuje program normalnie",
        ],
    },
    {
        "version": "1.1.11",
        "date": "2026-11-20",
        "changes": [
            "Koszyk: pola „Numer własny”, „Na fakturze/WZ (nr rej., VIN)” i „Uwagi” podpowiadają teraz wcześniej wpisane wartości, jak w przeglądarce – wybór strzałkami/Enter albo myszką, krzyżyk usuwa wpis z pamięci. Zapis po udanym zamówieniu, do 20 wartości na pole, tylko na tym komputerze",
        ],
    },
    {
        "version": "1.1.10",
        "date": "2026-11-19",
        "changes": [
            "Oferty opon (bezpieczeństwo): przy wyszukiwaniu niepełnego rozmiaru do filtra marki trafiają już tylko znaki liter/cyfr – domknięcie teoretycznej możliwości zaburzenia zapytania dziwnymi znakami w nazwie marki (bez wpływu na wyniki)",
        ],
    },
    {
        "version": "1.1.9",
        "date": "2026-11-18",
        "changes": [
            "Zamówienia: wyszukiwarka znajduje zamówienie także po numerze faktury (np. CH0461690/26), numerze obcym (np. „zamowienie jakubczyk”), magazynie i statusie",
        ],
    },
    {
        "version": "1.1.8",
        "date": "2026-11-18",
        "changes": [
            "Zamówienia zrealizowane i faktury: przy zakresie dat dłuższym niż 40 dni program pobiera faktury z xPartner w kilku częściach – wcześniej xPartner po cichu ucinał starsze faktury i część zamówień nie była widoczna",
            "Aktualizacja: gdy kanał testowy (beta) zostanie w tyle za wymaganą wersją, program pobiera wersję oficjalną zamiast blokować start",
        ],
    },
    {
        "version": "1.1.7",
        "date": "2026-11-18",
        "changes": [
            "Oferty opon: każde nowe szybkie polecenie zaczyna nową ofertę – czyści poprzednie wyniki, zaznaczenia, ofertę, PDF do WhatsApp i komunikaty (poprzednia oferta zostaje w Historii ofert)",
        ],
    },
    {
        "version": "1.1.6",
        "date": "2026-11-18",
        "changes": [
            "WhatsApp: program sam szuka WhatsApp na komputerze (aplikacja ze Sklepu, wersja .exe, skrót w menu Start, np. WhatsApp z Edge) zamiast okna „Pobierz aplikację”; gdy go nie ma – otwiera WhatsApp Web w przeglądarce",
        ],
    },
    {
        "version": "1.1.5",
        "date": "2026-11-18",
        "changes": [
            "Koszyk i wyszukiwanie: stan liczony jako suma magazynów – xPartner podaje najwyżej 50 szt. (np. 50 w Bydgoszczy + 50 w Czechowicach to co najmniej 100, a nie „tylko 50”); w koszyku pełny magazyn widać jako „50+”",
        ],
    },
    {
        "version": "1.1.4",
        "date": "2026-11-18",
        "changes": [
            "Zamówienia zrealizowane: na liście są też faktury bez numeru zamówienia z xPartner (zakup telefoniczny, w hurtowni, korekta) – oznaczone „faktura bez zamówienia”, z pozycjami i magazynem; lista zgadza się z fakturami z e-maili",
        ],
    },
    {
        "version": "1.1.3",
        "date": "2026-11-18",
        "changes": [
            "Oferty opon: przycisk „📱 Wyślij przez WhatsApp” – kopiuje PDF oferty do schowka i otwiera WhatsApp; wybierz klienta i wklej Ctrl+V (bez wcześniejszego PDF program sam robi „Wszystkie w jednym”); oferta dostaje status „wysłana”",
        ],
    },
    {
        "version": "1.1.2",
        "date": "2026-11-18",
        "changes": [
            "Zamówienia zrealizowane ładują się szybciej: program pamięta już pobrane faktury i zamówienia (także po ponownym uruchomieniu) i pyta xPartner tylko o nowe",
            "Zamówienia, których xPartner nie oddaje (komunikat „Brak zamówienia o podanym numerze”), nie znikają – są pokazane z danymi z faktury i oznaczone „tylko z faktury”",
        ],
    },
    {
        "version": "1.1.1",
        "date": "2026-11-18",
        "changes": [
            "Zamówienia xPartner: przy każdym zamówieniu widać, kto je złożył przez Panel (albo „strona xPartner”, gdy zamówiono bezpośrednio na stronie); filtr „Pokaż: wszyscy / moje / osoba” i podsumowanie „Kto ile zamówił” – tylko osoby z Twojego oddziału",
        ],
    },
    {
        "version": "1.1.0",
        "date": "2026-11-17",
        "changes": [
            "Oferty opon: nowy przełącznik „📡 Czujniki TPMS” w nagłówku – wyszukiwanie czujników z xPartner szybkim poleceniem (marka i model auta, numer OE ze starego czujnika, „uniwersalny”, „bez demo”, kolor zaworu, akcesoria) i filtrami; bez ofert",
            "Koszyk jest wspólny dla opon i czujników – całość zamówisz jednym zamówieniem w xPartner",
        ],
    },
    {
        "version": "1.0.11",
        "date": "2026-11-17",
        "changes": [
            "Koszyk xPartner: można zamówić więcej niż 50 sztuk jednej opony (do 200) – program sam wysyła zamówienie w częściach po 50 szt. (tak jak przyjmuje strona xPartner); w potwierdzeniu widać podział, a na koniec numery wszystkich części",
        ],
    },
    {
        "version": "1.0.10",
        "date": "2026-11-17",
        "changes": [
            "Koszyk xPartner: najwyżej 50 sztuk jednej opony w zamówieniu (tak jak na stronie xPartner) – większą ilość zamów w dwóch zamówieniach",
        ],
    },
    {
        "version": "1.0.9",
        "date": "2026-11-17",
        "changes": [
            "Oferty opon: opony w koszyku są od razu widoczne w wynikach – zielony przycisk „✓ 4 szt.” i zielony wiersz (klik otwiera koszyk); po dodaniu krótki komunikat na dole, a przy przewijaniu w rogu przycisk koszyka z liczbą pozycji i sztuk",
        ],
    },
    {
        "version": "1.0.8",
        "date": "2026-11-17",
        "changes": [
            "Oferty opon: szukanie po niepełnym rozmiarze, marce lub sezonie działa także wtedy, gdy kopia oferty xPartner jest sprzed kilku godzin (pod wynikami widać, z kiedy jest kopia; ceny i stany w ofercie odświeżają się na żywo)",
        ],
    },
    {
        "version": "1.0.7",
        "date": "2026-11-17",
        "changes": [
            "Oferty opon: w szybkim poleceniu można wpisać niepełny rozmiar („20555”, „R20”, „205 R16”) albo samą markę i sezon („zima pirelli”, „firestone”) – wyniki mają kolumnę Rozmiar, a nad tabelą pasek rozmiarów do filtrowania (najwyżej 1000 opon, od największego stanu)",
        ],
    },
    {
        "version": "1.0.6",
        "date": "2026-11-17",
        "changes": [
            "Historia ofert: widać oferty kolegów z Twojego oddziału (przełącznik „moje” / „cały oddział”); można zmieniać ich status i uwagi, a „Otwórz i odśwież” aktualizuje tę samą ofertę",
        ],
    },
    {
        "version": "1.0.5",
        "date": "2026-11-17",
        "changes": [
            "Oferty opon: przy „Tylko modele we wszystkich rozmiarach” w obrębie modelu najpierw opony z dużym stanem, potem cena – jak w zwykłym widoku",
        ],
    },
    {
        "version": "1.0.4",
        "date": "2026-11-17",
        "changes": [
            "Historia ofert: „Otwórz i odśwież” aktualizuje tę samą ofertę zamiast dodawać jej kopię (cudza oferta – kopia na Twoim koncie)",
        ],
    },
    {
        "version": "1.0.3",
        "date": "2026-11-16",
        "changes": [
            "Oferty opon: „🔗 Tylko modele we wszystkich rozmiarach” – zwykłe tabele, ale tylko modele dostępne w każdym rozmiarze w potrzebnej ilości, ułożone wg modelu (zamiast widoku kompletów)",
        ],
    },
    {
        "version": "1.0.2",
        "date": "2026-11-16",
        "changes": [
            "Oferty opon: „🔗 Ten sam model na wszystkich rozmiarach” – przy 2+ rozmiarach pokazuje tylko modele dostępne we wszystkich rozmiarach (cena kompletu, wybór rocznika, ostrzeżenie o różnych rocznikach); w szybkim poleceniu dopisz „ten sam model”",
        ],
    },
    {
        "version": "1.0.1",
        "date": "2026-11-16",
        "changes": [
            "Oferty opon: po wyszukaniu żadna opona nie jest zaznaczana automatycznie – wybierasz sam; przycisk oferty aktywny po zaznaczeniu",
            "Oferty opon: przycisk „🧹 Wyczyść wszystko” obok „Zrób ofertę”",
        ],
    },
    {
        "version": "1.0.0",
        "date": "2026-11-16",
        "changes": [
            "Wersja 1.0 – Panel Latex Serwis jest gotowy do codziennej pracy: KONTROLA, HISTORIA, MARŻA, WYNIKI i OFERTY OPON z koszykiem i zamówieniami xPartner",
            "Uporządkowane opisy i pomoc; pomoc pokazuje instrukcje do zakładek, które masz na swoim koncie",
            "Usunięte nieużywane rzeczy (statystyki, link dla klienta, treść e-maila); SERWIS QR wygaszony – strona dla klientów z naklejek QR działa",
        ],
    },
    {
        "version": "0.27.11",
        "date": "2026-11-16",
        "changes": [
            "Porządki: usunięta strona oferty dla klienta (link) i treść e-maila w ofercie; zawiera zmiany z 0.27.9–0.27.10 (bez STATYSTYK, SERWIS QR wygaszony, Oferty bez „beta”, nowa pomoc)",
        ],
    },
    {
        "version": "0.27.10",
        "date": "2026-11-16",
        "changes": [
            "Oferty opon bez oznaczenia „beta”; nowa pomoc do Ofert (szybkie polecenie, uwagi, historia, koszyk, zamówienia)",
            "Zawiera zmiany z 0.27.9: usunięte STATYSTYKI, wygaszony SERWIS QR",
        ],
    },
    {
        "version": "0.27.9",
        "date": "2026-11-16",
        "changes": [
            "Usunięta zakładka STATYSTYKI – KONTROLA nie zapisuje już liczników do statystyk",
            "SERWIS QR wygaszony w programie (zakładka, kafel na ekranie DZIŚ i pomoc ukryte); strona dla klientów z kodów QR działa dalej",
        ],
    },
    {
        "version": "0.27.8",
        "date": "2026-11-16",
        "changes": [
            "Oferty opon: „📝 Uwagi do oferty” – wewnętrzne notatki (np. dla kogo zamówienie), widoczne w historii ofert i po otwarciu oferty; nie trafiają do PDF ani do klienta",
            "Oferty opon: usunięta treść e-maila i przycisk „Kopiuj treść e-maila”",
            "Oferty opon: „Zapytanie klienta” domyślnie zwinięte – rozwijasz kliknięciem w nagłówek",
        ],
    },
    {
        "version": "0.27.7",
        "date": "2026-11-12",
        "changes": [
            "Aktualizacje: gdy GitHub odpowiada błędem serwera (500), program pobiera aktualizację z zapasowego źródła",
            "Zamówienia xPartner – Zrealizowane: mniej zapytań naraz i ponowna próba przy odmowie xPartner; przy błędzie widać jego treść",
        ],
    },
    {
        "version": "0.27.6",
        "date": "2026-11-12",
        "changes": [
            "Zamówienia xPartner: „Zrealizowane” domyślnie z ostatnich 2 dni (szybciej się ładują); dłuższy okres – wybierz daty i „Pokaż”",
        ],
    },
    {
        "version": "0.27.5",
        "date": "2026-11-12",
        "changes": [
            "Oferty opon: po nowym wyszukiwaniu nie pokazuje się już fałszywe ostrzeżenie „zmieniło się w xPartner” z poprzednio otwartej oferty z historii",
        ],
    },
    {
        "version": "0.27.4",
        "date": "2026-11-12",
        "changes": [
            "Oferty opon: zamawianie z historii – przycisk „🛒 Zamów” przy ofercie i pasek „Zamów w xPartner” w otwartej ofercie (opona do koszyka z ilością z oferty)",
        ],
    },
    {
        "version": "0.27.3",
        "date": "2026-11-12",
        "changes": [
            "Oferty opon: marżę (narzut) dla oddziału Latex Wrocław ustala administrator – wspólna dla wszystkich; pracownicy widzą ją w ustawieniach bez możliwości zmiany. Rabat w ofercie bez zmian",
        ],
    },
    {
        "version": "0.27.2",
        "date": "2026-11-12",
        "changes": [
            "Oferty opon: widać wszystkie opony w rozmiarze, także gdy stan jest mniejszy niż potrzeba – z ostrzeżeniem „⚠ tylko 2 szt.” (na końcu listy)",
            "Opony dostawcze (R17C) pokazują się tylko, gdy wpiszesz rozmiar z „C”, np. 215/60 R17C albo 2156017c",
        ],
    },
    {
        "version": "0.27.1",
        "date": "2026-11-11",
        "changes": [
            "Kontrola CRM: okno „Powiększ” pyta o zapis zmian w treści e-maila przed zamknięciem (Esc, krzyżyk, Anuluj); lista podpowiedzi odbiorców odświeża się po wczytaniu ustawień firmowych",
            "Wyniki i Statystyki: przy procencie celu znak ✔ albo ✖ (czytelne także bez rozróżniania kolorów i na wydruku); tabele z płaskimi, czytelniejszymi nagłówkami",
            "MARŻA: „Wyczyść kolejkę” jest nieaktywne, gdy kolejka jest pusta",
            "Zamówienia xPartner zapisują się w Dzienniku zmian jednym wpisem z serwera (numery zamówień i pozycje)",
            "Porządki: koniec komunikatów błędów przy zamykaniu programu, stałe wersje narzędzi przy budowie paczki",
        ],
    },
    {
        "version": "0.27.0",
        "date": "2026-11-10",
        "changes": [
            "Nowa zakładka DZIŚ (gdy masz kilka modułów): ostatnie sprawdzenie w Kontroli, wynik marży z planem na dziś, kiedy była ostatnia aktualizacja marży, szybkie przejście do Ofert i Serwisu QR",
            "Kontrola CRM jako kreator: pasek kroków Pliki → Wynik → E-mail; po wczytaniu PDF z Integry i raportu z CRM sprawdzenie rusza samo",
            "Wysyłka e-maili z serwera ma limit 60 wiadomości na konto w ciągu doby (ochrona firmowej skrzynki)",
        ],
    },
    {
        "version": "0.26.1",
        "date": "2026-11-10",
        "changes": [
            "Klawiatura: przyciski działają z klawiatury (Tab – przejście, Enter albo Spacja – naciśnięcie, czerwona obwódka pokazuje wybrany), Esc zamyka okna dialogowe",
            "Czytelność: ciemniejsze szare opisy, wyraźniejszy wyłączony przycisk; „Usuń konto” i „Wyczyść kolejkę” oznaczone jako akcje nieodwracalne",
            "Użytkownicy: okno konta mieści się na mniejszym ekranie (moduły w trzech kolumnach), w tytule adres konta",
            "Oferty opon: szybkie polecenie zapamiętuje rejestrację i model auta (np. „skoda octavia 2055516 dw5444lw”); sezon „całoroczne” zamiast „wielosezonowe”",
            "Komunikaty błędów mówią po polsku, co się stało i co zrobić (np. plik otwarty w Excelu, brak internetu)",
            "MARŻA: karta „MARŻA DZISIAJ” liczy przyrost poprawnie także po pierwszym raporcie w miesiącu; jeden wspólny kod podglądu dla handlowców obu oddziałów (pliki bez zmian)",
            "WYNIKI: aktualizacja po północy trafia na wykresie na właściwy dzień",
            "Porządki: usunięte nieużywane okna i funkcje; program sam zgłasza trwały błąd sprawdzania sesji",
        ],
    },
    {
        "version": "0.26.0",
        "date": "2026-11-10",
        "changes": [
            "Bezpieczeństwo: Oferty opon, zamówienia i koszyk łączą się z xPartner przez serwer firmy – hasło B2B nie trafia już do komputerów; zamówienie wymaga uprawnienia „Zamawianie” i zapisuje się w Dzienniku zmian także po stronie serwera",
            "MARŻA: rok nie jest już przypięty do 2026 – od stycznia 2027 podgląd i e-mail pokażą właściwy miesiąc (raport za grudzień wgrany w styczniu – grudzień); gdy w kalkulatorze brak miesięcy nowego roku, pojawi się uwaga „dopisz miesiące”",
            "Kontrola CRM: na laptopie (ekran 1366×768) po sprawdzeniu karty plików zwijają się do jednej linii z przyciskiem „Zmień pliki”, żeby treść e-maila była widoczna",
            "Oferty opon: rozmiary ciężarowe (np. 265/70 R17.5) i dostawcze „C” (np. 205/65 R16C) nie są już mylone z R17 i oponami osobowymi – dla busa wpisz rozmiar z literą C",
            "Aktualizacje: po „Przywróć poprzednią wersję” program nie blokuje się, gdy wymagana jest nowsza wersja – zainstaluje ją",
        ],
    },
    {
        "version": "0.25.10",
        "date": "2026-11-09",
        "changes": [
            "Koszyk xPartner: adresy dostawy według oddziałów zaznaczonych przy koncie – także u administratora",
        ],
    },
    {
        "version": "0.25.9",
        "date": "2026-11-09",
        "changes": [
            "Koszyk xPartner: adres dostawy według oddziału (Wrocław – LATEX SERWIS WROCLAW, Opole – Krapkowicka 18a); adresy pobierane przy każdym otwarciu koszyka dla zalogowanego konta",
        ],
    },
    {
        "version": "0.25.8",
        "date": "2026-11-09",
        "changes": [
            "Koszyk xPartner: dostawa tylko na LATEX SERWIS WROCŁAW (inne adresy – jako adres jednorazowy); numer własny zamówienia tylko wpisany ręcznie (bez automatycznego PNL-…)",
        ],
    },
    {
        "version": "0.25.7",
        "date": "2026-11-09",
        "changes": [
            "Oferty opon: koszyk xPartner – przycisk 🛒 przy oponie, ilości, ceny zakupu i stany sprawdzane na żywo, dostawa na LATEX SERWIS WROCŁAW albo adres jednorazowy (zapamiętywany), numer własny i opis na fakturę, potwierdzenie z kwotą; zawsze faktura VAT i przelew",
            "Nowe uprawnienie „Zamawianie w xPartner (koszyk)” – nadaje administrator w UŻYTKOWNICY",
        ],
    },
    {
        "version": "0.25.6",
        "date": "2026-11-09",
        "changes": [
            "Oferty opon: indeks z szybkiego polecenia (np. „91w”) szuka dokładnie takiego indeksu; w filtrach „Nośność” i „Prędkość” do wyboru dokładna wartość albo „i wyżej”",
        ],
    },
    {
        "version": "0.25.5",
        "date": "2026-11-09",
        "changes": [
            "Oferty opon – szybkie polecenie rozumie indeks nośności i prędkości (np. „91w”, „94 V”) i od razu ustawia filtry „Nośność min.” i „Prędkość min.”",
            "Oferty opon: program nie tworzy już arkusza Excel z ofertą – oferta to PDF i wpis w historii",
            "Aplikacja: filtry „Prędkość min.” i „Nośność min.”",
        ],
    },
    {
        "version": "0.25.4",
        "date": "2026-11-09",
        "changes": [
            "Oferty opon: wyniki nie pokazują opon, których w xPartner jest mniej niż potrzeba (np. 1 szt. przy zapytaniu o 2 szt.)",
        ],
    },
    {
        "version": "0.25.3",
        "date": "2026-11-09",
        "changes": [
            "PDF oferty: rabat widoczny w każdym wierszu kalkulacji – cena za sztukę przed rabatem, % rabatu, cena po rabacie i wartość (opony i wymiana); w ramce przekreślona cena przed rabatem; „W tym oszczędzasz dzięki rabatowi”",
            "PDF „⚖ Porównanie” 2–3 opon na jednej stronie (ekonomiczna / polecana / premium) z tym, co daje lepsza etykieta UE",
            "Historia ofert: status oferty (nowa / wysłana / przyjęta / odrzucona / zamówiona), „📞 oddzwoń” 2 dni po wysłaniu, licznik przy przycisku Historia, % przyjętych ofert",
            "Oferta otwarta z historii pokazuje, co się zmieniło w xPartner od jej zapisania (cena, stan, brak opony)",
            "Wybrany „Oddział na PDF” zostaje zapamiętany do kolejnej zmiany",
        ],
    },
    {
        "version": "0.24.10",
        "date": "2026-11-07",
        "changes": [
            "Oferty opon: nowe pole „Rabat na wymianę %” (0–100%, 100% = wymiana gratis) obok rabatu na opony",
            "Oferty opon: cenę wymiany za koło można wpisać ręcznie (jak cenę opony) – wpisana cena jest ostateczna, bez rabatu",
            "PDF oferty: osobna linia „Rabat X% na wymianę”; wymiana w kalkulacji w cenie z cennika",
        ],
    },
    {
        "version": "0.24.9",
        "date": "2026-11-06",
        "changes": [
            "MARŻA (Wrocław i Opole): wykres w e-mailu i podgląd dla handlowców liczą dzień wgrania raportu jako miniony – "
            "tempo, prognoza i średnia dzienna do celu są takie same jak w zakładce WYNIKI",
        ],
    },
    {
        "version": "0.24.8",
        "date": "2026-11-06",
        "changes": [
            "Oferty opon – Wybór opon: nowe filtry „Prędkość min.”, „Nośność min.” i „rant ochronny”",
            "Oferty opon – Kryteria: po pierwszym wyszukaniu zmiana sezonu, klasy, producentów, stanu czy run-flat od razu wyszukuje ponownie (bez klikania „Szukaj”)",
        ],
    },
    {
        "version": "0.24.7",
        "date": "2026-11-06",
        "changes": [
            "Zamówienia: nietypowa faktura z xPartner nie blokuje już karty „Zrealizowane” (liczona jako „nie udało się pobrać”)",
            "Zamówienia: pracownik widzi, że lista jest zawężona do jego oddziału (i ile zamówień innych oddziałów pominięto)",
            "Zamówienia: zapamiętany filtr osoby nie gubi się przy przełączaniu kart",
            "UŻYTKOWNICY: moduł opisany jako „Zamówienia xPartner (z Ofertami opon)” – w Panelu zamówienia są w zakładce OFERTY OPON",
        ],
    },
    {
        "version": "0.24.6",
        "date": "2026-11-06",
        "changes": [
            "PDF oferty: kwota netto także przy „Komplet z usługami”, indeks opony z xPartner, numery komórkowe oddziału w „Zarezerwuj termin”",
            "Ustawienia → dane oddziałów: nowe pole „Komórki (po przecinku)”",
            "Zamówienia xPartner: poprawione dopasowanie oddziału („Latex Wrocław” = „Detal Wrocław” w xPartner)",
        ],
    },
    {
        "version": "0.24.5",
        "date": "2026-11-06",
        "changes": [
            "BETA – Zamówienia: pracownik widzi tylko zamówienia swojego oddziału („Detal Wrocław” = Wrocław, „Detal Opole” = Opole); administrator widzi wszystkie",
        ],
    },
    {
        "version": "0.24.4",
        "date": "2026-11-06",
        "changes": [
            "BETA – Zamówienia zrealizowane: pokazują opony z faktury (xPartner nie podaje pozycji zamówień zamkniętych)",
        ],
    },
    {
        "version": "0.24.3",
        "date": "2026-11-06",
        "changes": [
            "BETA – Zamówienia: nowa karta „✅ Zrealizowane” – zamówienia zamknięte z wybranego okresu (xPartner nie ma ich listy, więc program znajduje je po fakturach), z numerami faktur",
            "Zamówienia: program pamięta wybraną osobę/oddział w filtrze",
        ],
    },
    {
        "version": "0.24.2",
        "date": "2026-11-06",
        "changes": [
            "BETA – OFERTY OPON: nowy przycisk „📦 Zamówienia” – zamówione opony z xPartner (status, ilość do wydania, dostępność, wartość netto), wyszukiwanie i filtr osoby",
            "BETA – Faktury xPartner (lista i szczegóły z pozycjami i kwotami) – widzi administrator",
            "UŻYTKOWNICY: nowy moduł „Zamówienia xPartner” – zaznacz pracownikom, którzy mają widzieć zamówienia",
        ],
    },
    {
        "version": "0.24.1",
        "date": "2026-11-06",
        "changes": [
            "PDF oferty: szybsze tworzenie (stały profil Edge, etykieta UE pobierana raz i zapamiętywana)",
            "PDF oferty: jasny wygląd bez czarnych pól – mniej tuszu przy wydruku",
            "Usunięto odnośniki do ulotek xPartner – zastępuje je nasz PDF",
            "PDF oferty: przycisk „Wszystkie w jednym PDF” – wszystkie opony z oferty w jednym pliku, strona na oponę",
        ],
    },
    {
        "version": "0.24.0",
        "date": "2026-11-06",
        "changes": [
            "OFERTY OPON: wyszukiwanie w ofercie xPartner pobieranej co 30 min (tak zaleca xPartner) – szybciej i bez "
            "obciążania ich API; ceny i stany w ofercie dla klienta nadal sprawdzane na żywo z Twojego konta",
            "PDF oferty: oficjalna etykieta UE z rejestru EPREL (z kodem QR) oraz znaczki 3PMSF (śnieg) i lód",
            "Pod wyszukiwaniem widać, skąd są wyniki i z której godziny jest oferta",
        ],
    },
    {
        "version": "0.23.9",
        "date": "2026-11-06",
        "changes": [
            "OFERTY OPON: hasła API xPartner są przechowywane zaszyfrowane – każdy program odczytuje tylko hasło "
            "zalogowanej osoby; administrator wpisuje hasła pracowników, ale ich już nie widzi",
        ],
    },
    {
        "version": "0.23.8",
        "date": "2026-11-05",
        "changes": [
            "OFERTY OPON: własny PDF oferty Latex dla klienta – bez logowania do xPartner. Jeden model opony, każda usługa "
            "osobno (wymiana, czujniki TPMS, depozyt), rabat, netto/VAT/brutto i numer do rezerwacji terminu",
            "Na PDF zawsze dane Twojego oddziału (z konta) – administrator wpisuje je w Ustawieniach ofert",
            "Test połączenia z xPartner pokazuje, jakie dane podaje API (zdjęcie, EAN, etykieta UE)",
        ],
    },
    {
        "version": "0.23.7",
        "date": "2026-11-05",
        "changes": [
            "OFERTY OPON: szybkie polecenie rozpoznaje sezon także z „w lecie”, „4 pory roku”, „całorok”, „summer”, „winter”; "
            "słowa tylko podobne (np. „platon”) nie włączają już sezonu",
            "Nowość: aplikacja Android „Oferty opon” – ten sam moduł ofert na telefonie (to samo konto, ustawienia i historia); "
            "pobierz: github.com/djjuniord-boop/IntegraCRM/releases/download/aplikacja-android/LatexOferty.apk",
        ],
    },
    {
        "version": "0.23.6",
        "date": "2026-11-05",
        "changes": [
            "OFERTY OPON (bezpieczeństwo): tekst wpisany w ofertę (klient, rejestracja, pojazd) nie może już zamienić się "
            "w formułę w pliku Excel; dodatkowe zabezpieczenie nazw producentów w oknie wyboru",
        ],
    },
    {
        "version": "0.23.5",
        "date": "2026-11-05",
        "changes": [
            "OFERTY OPON: nowy sposób liczenia ceny (Ustawienia modułu) – zamiast marży % stała kwota doliczana do ceny "
            "zakupu brutto wg progów, np. do 400 zł +50 zł, do 899 zł +70 zł, powyżej +90 zł; progi można dodawać i zmieniać, "
            "każdy użytkownik ustawia swoje",
            "OFERTY OPON: rabat dla klienta liczony od ceny w ofercie (po narzucie), nadal w górę do pełnych złotych",
        ],
    },
    {
        "version": "0.23.4",
        "date": "2026-11-05",
        "changes": [
            "OFERTY OPON: szybkie polecenie rozpoznaje wszystkie marki opon (także Sailun, Roadx, Triangle, Windforce… "
            "i każdą markę, która pojawi się w wynikach) oraz skróty, np. „conti” = Continental – wyniki pokazują tylko "
            "wybraną markę",
            "OFERTY OPON: wszystkie marki z wyszukiwarki xPartner (ok. 100) – także w oknie wyboru producentów; "
            "szybkie polecenie poprawia literówki (np. „silun” = Sailun, „rodx” = Roadx, „hankuk” = Hankook) "
            "i rozumie marki dwuczłonowe („ling long”, „gt radial”, „vk tyre”)",
        ],
    },
    {
        "version": "0.23.3",
        "date": "2026-11-05",
        "changes": [
            "OFERTY OPON: nowa kolumna „Indeks” – indeks produktu z xPartner (można po nim sortować i szukać); dawna "
            "kolumna z nośnością i prędkością nazywa się teraz „Nośn./prędk.”",
            "OFERTY OPON: opony DEMO (z demontażu) oznaczone pomarańczowym znaczkiem „DEMO”, filtr „Demo: bez / tylko”, "
            "w szybkim poleceniu „demo” albo „bez demo”; w e-mailu i w pliku XLSX dopisek „DEMO (opona z demontażu)”",
            "OFERTY OPON: w pliku XLSX kolumna „Indeks xPartner”",
            "OFERTY OPON: szablon Excel – Typ auta (osobowy / SUV / dostawczy) oraz Wymiana, Czujniki TPMS i Przechowalnia "
            "wybierane z listy TAK / NIE",
        ],
    },
    {
        "version": "0.23.2",
        "date": "2026-11-05",
        "changes": [
            "OFERTY OPON: przycisk „📥 Szablon Excel” – gotowy arkusz do wypełnienia (rejestracja, marka, model, rozmiar, "
            "ilość, typ auta, wymiana, czujniki TPMS, przechowalnia) z listami wyboru i instrukcją",
            "OFERTY OPON: „📤 Wczytaj z Excela” albo przeciągnięcie pliku na pole zapytania – pojazdy wpisują się do tabeli; "
            "działa też z inną tabelą, jeśli ma kolumnę z rozmiarem",
        ],
    },
    {
        "version": "0.23.1",
        "date": "2026-11-05",
        "changes": [
            "OFERTY OPON (administrator): historia ofert wszystkich osób – kolumna „Kto”, filtr po osobie i podsumowanie: "
            "ile ofert, dla ilu klientów, na jaką kwotę i jakie opony proponowano najczęściej",
            "OFERTY OPON: wyszukiwanie w historii także po osobie; pracownik nadal widzi tylko swoje oferty",
        ],
    },
    {
        "version": "0.23.0",
        "date": "2026-11-05",
        "changes": [
            "BETA: nowa zakładka OFERTY OPON – ceny i stany opon na żywo z hurtowni xPartner, szybkie polecenie "
            "(np. „skoda octavia 2055516 dw5444lw zimowe premium z wymianą”), filtry etykiety, sortowanie, oferta "
            "z wymianą, czujnikami TPMS i przechowalnią, rabat i ręczne ceny, e-mail, plik XLSX i ulotki PDF",
            "OFERTY OPON: historia ofert zapisana na koncie – każdy widzi tylko swoje; „Otwórz i odśwież” przelicza "
            "starą ofertę po aktualnych cenach",
            "UŻYTKOWNICY: w oknie konta administrator wpisuje login i hasło API xPartner danej osoby; "
            "nowy moduł uprawnień „Oferty opon”",
        ],
    },
    {
        "version": "0.22.4",
        "date": "2026-11-03",
        "changes": [
            "WYNIKI: poprawione „Średnio dziennie”, „Prognoza”, „Plan na dziś” i „Tempo” – dzień, w którym wgrano raport, "
            "liczy się jako miniony (wcześniej kwota z kilku dni była dzielona o jeden dzień mniej)",
        ],
    },
    {
        "version": "0.22.3",
        "date": "2026-11-01",
        "changes": [
            "WYNIKI (administrator): zmiana celu miesiąca – nowy cel widać od razu, a przy najbliższej aktualizacji MARŻY "
            "trafia też do kalkulatora Excel",
            "WYNIKI (administrator): dopisywanie brakujących starych miesięcy z celem i wynikiem; tabela pokazuje wszystkie "
            "zamknięte miesiące",
        ],
    },
    {
        "version": "0.22.2",
        "date": "2026-10-31",
        "changes": [
            "MARŻA i KONTROLA: kręcąca się opona z felgą i czerwonym pierścieniem pokazuje postęp (0–100%) i bieżący krok",
            "MARŻA: dodawanie raportu w tle i szybciej (każdy raport czytany raz); kilka raportów upuszczonych pod rząd "
            "dodaje się po kolei",
            "MARŻA: usunięte przyciski „Wyniki online” i „Kopie w chmurze”",
        ],
    },
    {
        "version": "0.22.1",
        "date": "2026-10-30",
        "changes": [
            "MARŻA: czytelny wynik – karta dla każdego serwisu (było → jest, cel, % wykonania, e-maile, kroki), "
            "pełny dziennik pod przyciskiem „Szczegóły przebiegu”",
            "MARŻA: kwoty w formacie „154 186,54 zł” i poprawiona polszczyzna komunikatów",
            "MARŻA: raporty PDF nie są przechowywane – przy dodaniu przenoszone do kolejki, po zapisie w kalkulatorze "
            "usuwane, do chmury trafia tylko kalkulator; raport niezapisany zostaje do ponownej próby",
        ],
    },
    {
        "version": "0.22.0",
        "date": "2026-10-17",
        "changes": [
            "UŻYTKOWNICY: widać, kto pracuje teraz – zielony wiersz i „● pracuje teraz” (program wysyła sygnał "
            "co 5 minut; lista odświeża się sama co minutę)",
        ],
    },
    {
        "version": "0.21.9",
        "date": "2026-10-17",
        "changes": [
            "UŻYTKOWNICY: administrator może wylogować wybraną osobę (przycisk „Wyloguj” w oknie użytkownika) – "
            "jej otwarty program zamyka się w ciągu kilkunastu sekund i przy uruchomieniu prosi o hasło",
        ],
    },
    {
        "version": "0.21.8",
        "date": "2026-10-17",
        "changes": [
            "Aktualizacje działają także na komputerach, z których GitHub jest niedostępny – program sam "
            "pobiera je zapasową drogą przez serwer firmy",
            "UŻYTKOWNICY: kolumny „Aktywność” i „Wersja” pokazują stan z ostatniego logowania, gdy jest "
            "nowszy (np. starsza wersja programu na innym komputerze)",
        ],
    },
    {
        "version": "0.21.7",
        "date": "2026-10-16",
        "changes": [
            "KONTROLA: nowe pole „Odbiorca” w e-mailu do handlowców – wypełnia się adresem ustawionym przez "
            "administratora dla serwisu; można go zmienić, wybrać z listy albo wpisać inny adres firmowy",
        ],
    },
    {
        "version": "0.21.6",
        "date": "2026-10-16",
        "changes": [
            "KONTROLA: kliknięty (skopiowany) numer zmienia kolor na zielony – widać, które numery są już sprawdzone",
            "KONTROLA: przy wielu brakach lista numerów się przewija – wszystkie numery są dostępne",
            "KONTROLA: pojedynczy brak nie wywołuje już ostrzeżenia o złym serwisie; program odczytuje serwis "
            "z nagłówka raportu z Integry i podpowiada, który zaznaczyć",
        ],
    },
    {
        "version": "0.21.5",
        "date": "2026-10-15",
        "changes": [
            "UŻYTKOWNICY: nowa kolumna „Aktywność” – kiedy program danej osoby był ostatnio otwarty (co 30 minut); "
            "daty w czasie polskim",
            "Nowa wersja w trakcie pracy: program sam proponuje ponowne uruchomienie (gdy wersja jest już "
            "nieobsługiwana – uruchamia się ponownie po 15 minutach)",
            "Program zamyka się po 8 godzinach pracy; 10 minut wcześniej pokazuje odliczanie z możliwością "
            "odłożenia o godzinę. Nie zamyka się w trakcie MARŻY, wysyłki e-maila ani aktualizacji; "
            "otwarte okna (np. Ustawienia) zamykają się razem z programem",
        ],
    },
    {
        "version": "0.21.4",
        "date": "2026-10-15",
        "changes": [
            "Bezpieczeństwo: panel SERWIS QR i strona dla klientów nie pobierają już biblioteki z zewnętrznego serwera",
            "Bezpieczeństwo: zdjęcia z wizyt są sprawdzane przed wyświetleniem (panel i strona dla klientów)",
            "Bezpieczeństwo: biblioteki programu w stałych, sprawdzonych wersjach",
        ],
    },
    {
        "version": "0.21.3",
        "date": "2026-10-14",
        "changes": [
            "Nowa nazwa u góry okna: „Panel Latex Serwis”, a pod nią nazwa otwartej zakładki",
            "Poprawna pisownia w całym programie: „e-mail” zamiast „mail” (np. przycisk „Wyślij e-mail”)",
            "Poprawiona polszczyzna: odmiana liczebników („1 numer”, „5 numerów”), polskie znaki w dzienniku MARŻY "
            "i w temacie e-maila z wynikami, jaśniejsze opisy w Ustawieniach i Dzienniku zmian",
        ],
    },
    {
        "version": "0.21.2",
        "date": "2026-10-14",
        "changes": [
            "UŻYTKOWNICY: widać, z jakiego komputera (nazwa komputera i konto Windows) i z jakiego IP "
            "ktoś się ostatnio zalogował; w Dzienniku zmian – przy każdym logowaniu",
            "„Wyślij test” w Ustawieniach wysyła e-mail na adres zalogowanego administratora",
        ],
    },
    {
        "version": "0.21.1",
        "date": "2026-10-14",
        "changes": [
            "Ustawienia uproszczone: pracownik widzi tylko, do kogo idą e-maile jego oddziału, kopię do siebie "
            "i statystyki użycia",
            "Usunięte pola Gmail i hasło aplikacji – e-maile wysyła wyłącznie serwer firmy",
            "Nadawcę, odbiorców (także osobno dla każdego oddziału), test wysyłki i ustawienia zaawansowane "
            "widzi tylko administrator",
        ],
    },
    {
        "version": "0.21.0",
        "date": "2026-10-14",
        "changes": [
            "Nowa zakładka STATYSTYKI: ile list kontrolnych przypada na 10 zleceń (90 dni i każdy miesiąc), "
            "ile zleceń bez listy oraz prognoza – np. „przy 1000 zleceń spodziewaj się ok. 870 list”",
            "Liczby do statystyk zbierają się same przy każdym sprawdzeniu w KONTROLI (raport .xlsx z CRM, "
            "jeden zaznaczony oddział)",
            "Każda zakładka (Kontrola, Historia, Statystyki, Marża, Wyniki, Serwis QR) włączana osobno "
            "w uprawnieniach konta",
            "KONTROLA przyjmuje już tylko raport .xlsx z CRM – wycinek ekranu (zdjęcie) nie jest obsługiwany",
        ],
    },
    {
        "version": "0.20.0",
        "date": "2026-10-14",
        "changes": [
            "Naprawione: zakładka HISTORIA mogła po starcie programu zostać pusta (do kliknięcia „Odśwież”)",
            "Nowa zakładka WYNIKI: aktualny wynik marży oddziału – zrobione, cel, % realizacji celu, plan na dziś, "
            "tempo, prognoza, ile trzeba dziennie, wykres narastająco i poprzednie miesiące",
            "Handlowiec z modułem „Wyniki” widzi tylko swój oddział (Wrocław albo Opole), administrator – oba",
            "MARŻA po każdej aktualizacji zapisuje tabelę miesięcy z kalkulatora (dla zakładki WYNIKI); "
            "e-mail z wykresem i arkusz na Dysku Google działają jak dotąd",
            "Nagłówek i Pomoc dopasowane do uprawnień konta (instrukcja tylko dostępnych modułów)",
        ],
    },
    {
        "version": "0.19.0",
        "date": "2026-10-14",
        "changes": [
            "Porządki wewnętrzne: program podzielony na moduły (Kontrola, MARŻA, SERWIS QR, Użytkownicy) – "
            "zmiany w jednym module nie ruszają pozostałych; wygląd i działanie bez zmian",
            "Każde wydanie przechodzi automatyczne testy wszystkich modułów",
            "MARŻA: adresy odbiorców e-maili tylko w ustawieniach programu („Odbiorcy e-maili”), usunięte z kodu",
            "SERWIS QR: strona dla klientów aktualizuje się automatycznie razem z programem",
            "Wysyłka e-maili z serwera: lepiej zabezpieczona przed osobami spoza programu",
        ],
    },
    {
        "version": "0.18.0",
        "date": "2026-10-13",
        "changes": [
            "MARŻA: e-maile do handlowców wysyła serwer firmy (bez email_config.txt); odbiorców zaznacza się "
            "lub dopisuje w programie – przycisk „Odbiorcy e-maili”",
            "MARŻA: wyniki każdej aktualizacji zapisywane w bazie – przycisk „Wyniki online” (cel, zrobione, % celu) "
            "na każdym komputerze",
            "MARŻA: kopia kalkulatora i raportów PDF w chmurze po każdej aktualizacji – „Kopie w chmurze” (pobieranie)",
            "Naprawiony błąd dziennika zmian, który mógł blokować zapis w SERWIS QR i ustawień firmowych",
        ],
    },
    {
        "version": "0.17.0",
        "date": "2026-10-13",
        "changes": [
            "E-mail z brakami wysyła serwer firmy – na komputerach nie trzeba już hasła Gmail "
            "(odbiorcy tylko z listy firmowej, odpowiedzi trafiają do osoby, która wysłała)",
            "Stara historia sprawdzeń z tego komputera przenosi się do wspólnej historii w bazie",
            "Błędy programu trafiają do Dziennika zmian zamiast do arkusza Google",
        ],
    },
    {"version": "0.16.1", "date": "2026-10-13",
     "changes": ["SERWIS QR: panel naprawdę korzysta z logowania programu (wcześniej prosił o ponowne logowanie)"]},
    {
        "version": "0.16.0",
        "date": "2026-10-13",
        "changes": [
            "SERWIS QR: panel nie wymaga osobnego logowania – korzysta z logowania programu",
            "Logowanie odświeżane automatycznie co 30 minut (program może być otwarty cały dzień)",
            "Dziennik zmian (Użytkownicy → Dziennik zmian): kto i kiedy dodał/zmienił/usunął auto lub wpis, "
            "zrobił sprawdzenie, wysłał e-mail, zalogował się, zmienił uprawnienia lub ustawienia; wyszukiwanie",
        ],
    },
    {"version": "0.15.2", "date": "2026-10-13",
     "changes": ["SERWIS QR: nowe auto zapisuje się w oddziale zalogowanego pracownika (wcześniej zawsze Wrocław)"]},
    {"version": "0.15.1", "date": "2026-10-13",
     "changes": ["Naprawiony zapis ustawień firmowych (odbiorcy, nadawca) przez administratora"]},
    {
        "version": "0.15.0",
        "date": "2026-10-13",
        "changes": [
            "Historia sprawdzeń wspólna dla wszystkich komputerów (w bazie) – z informacją kto i dla którego oddziału",
            "Rejestr „zgłaszany już” wspólny dla oddziałów – ten sam numer nie jest zgłaszany dwa razy; "
            "dotychczasowy rejestr z tego komputera przenosi się automatycznie",
            "Ustawienia firmowe (administrator): nadawca, odbiorcy domyślni i osobni odbiorcy dla każdego oddziału",
            "E-mail z brakami trafia do odbiorców oddziałów zaznaczonych przy sprawdzaniu",
        ],
    },
    {
        "version": "0.14.0",
        "date": "2026-10-13",
        "changes": [
            "Logowanie przy starcie (konto zakłada administrator), opcja „Zapamiętaj mnie na tym komputerze”",
            "Zakładki według uprawnień konta: Kontrola CRM, MARŻA, SERWIS QR",
            "Oddziały w kontroli CRM ograniczone do przydzielonych użytkownikowi",
            "Zakładka UŻYTKOWNICY dla administratora: dodawanie kont, moduły, oddziały, blokowanie, zmiana hasła, "
            "ostatnie logowanie i wersja programu",
            "SERWIS QR: auta przypisane do oddziałów – pracownik widzi tylko swoje",
            "Program wymaga internetu; zbyt stara wersja sama się aktualizuje",
        ],
    },
    {
        "version": "0.13.9",
        "date": "2026-10-13",
        "changes": [
            "Raport .xlsx z CRM: porównanie dokładne – podobny numer innego auta nie ukrywa już prawdziwego braku",
            "Ostrzeżenie, gdy dane z CRM prawie nie pasują do Integry (zły oddział lub okres) – e-mail nie jest wtedy przygotowywany",
            "Wysyłka e-maila w tle, z limitem czasu – okno nie zamarza przy słabym internecie",
            "Statystyki nie blokują już okna, gdy brak internetu",
            "Rejestr „zgłaszany już”: tylko pewne braki, wpisy wygasają po 60 dniach",
            "Bezpieczny zapis ustawień i historii (przerwanie nie psuje plików), poprawki raportów CSV i tematu e-maila",
            "SERWIS QR: zdjęcia ostatniej wizyty widoczne od razu na stronie klienta",
        ],
    },
    {
        "version": "0.13.8",
        "date": "2026-10-13",
        "changes": [
            "Krok 2: można wczytać raport .xlsx z „Listy kontrolne” w CRM (przycisk albo przeciągnięcie) – "
            "bez OCR, bez błędów odczytu",
            "Wybór serwisów do sprawdzenia: Latex Wrocław, Latex Opole, Stangum Opole (zapamiętywany)",
            "Ostrzeżenie, gdy raport z CRM nie obejmuje wszystkich dni z raportu Integry",
            "Wklejanie wycinka ekranu (Ctrl+V) działa jak dotąd",
        ],
    },
    {
        "version": "0.13.7",
        "date": "2026-10-13",
        "changes": [
            "SERWIS QR: po „Uruchom ponownie” panel nie zostaje już porzucony poza ekranem "
            "(znikają „martwe” pozycje na pasku zadań i fałszywy komunikat „Panel został zamknięty”).",
            "SERWIS QR: okno panelu czekające na osadzenie nie pokazuje się na pasku zadań; zamykanie panelu "
            "kończy też procesy Edge WebView2.",
            "SERWIS QR: pewniejsze wyszukiwanie okna panelu i dziennik kroków osadzania w data\\serwis.log.",
        ],
    },
    {
        "version": "0.13.6",
        "date": "2026-10-13",
        "changes": [
            "SERWIS QR: panel działa wewnątrz zakładki programu (jedno okno) – uruchamia się sam przy wejściu "
            "w zakładkę, chowa przy przejściu na inną i zamyka razem z programem.",
            "SERWIS QR: ustawienia panelu pod przyciskiem „Ustawienia panelu”, przycisk „Uruchom ponownie”.",
        ],
    },
    {
        "version": "0.13.5",
        "date": "2026-10-13",
        "changes": [
            "SERWIS QR: naprawiony błąd „Failed to resolve Python.Runtime.Loader.Initialize” – program sam zdejmuje "
            "z bibliotek okna znacznik Windows „pobrano z internetu”.",
        ],
    },
    {
        "version": "0.13.4",
        "date": "2026-10-13",
        "changes": [
            "SERWIS QR: naprawione otwieranie okna panelu (błąd biblioteki okna przy funkcjach programu "
            "i blokada przy wysuwaniu okna na wierzch). Panel działa wyłącznie w oknie programu.",
        ],
    },
    {
        "version": "0.13.3",
        "date": "2026-10-13",
        "changes": [
            "SERWIS QR: program śledzi uruchamianie okna panelu (etapy, czas) zamiast od razu pisać „otwarty”; "
            "przy problemie pokazuje przyczynę z dziennika data\\serwis.log i proponuje przeglądarkę.",
            "SERWIS QR: okno panelu wysuwa się na wierzch po otwarciu.",
        ],
    },
    {
        "version": "0.13.2",
        "date": "2026-10-13",
        "changes": [
            "SERWIS QR: poprawny opis trybu lokalnego w oknie programu; ikona Latex w oknie panelu i na pasku zadań.",
        ],
    },
    {
        "version": "0.13.1",
        "date": "2026-10-13",
        "changes": [
            "BETA SERWIS QR: panel otwiera się jako okno programu (bez przeglądarki). Wymaga nowej paczki .exe.",
            "SERWIS QR: dane panelu zapisywane w folderze programu (data\\serwis_webview), kopia zapasowa przez okno „Zapisz jako”.",
        ],
    },
    {
        "version": "0.13.0",
        "date": "2026-10-13",
        "changes": [
            "BETA (kanał testowy): zakładka SERWIS QR – historia wymian oleju i innych prac, naklejka z kodem QR "
            "pod maskę, strona historii dla klienta. Włączana w Ustawieniach.",
            "SERWIS QR: tryb lokalny (dane w przeglądarce) z kopią zapasową albo baza Supabase.",
        ],
    },
    {
        "version": "0.12.3",
        "date": "2026-10-09",
        "changes": [
            "MARŻA: po „Wyczyść kolejkę” lub „✕ Usuń” komunikat pokazuje aktualny stan kolejki (zamiast starego „Dodano…”).",
        ],
    },
    {
        "version": "0.12.2",
        "date": "2026-10-09",
        "changes": [
            "MARŻA: kolejka raportów z przyciskiem „✕ Usuń” przy każdym pliku i „Wyczyść kolejkę”",
            "MARŻA: najwyżej 1 raport na oddział – przy drugim pytanie o podmianę",
            "MARŻA: raport sprawdzany już przy dodawaniu – inne pliki (np. faktura, raport serwisu) są odrzucane z powodem",
        ],
    },
    {
        "version": "0.12.1",
        "date": "2026-10-09",
        "changes": ["MARŻA: program sam szuka folderu „LATEX Wyniki” (Pulpit, Dokumenty, Dysk Google); "
                    "przyciski bez wskazanego folderu proponują jego wybór"],
    },
    {
        "version": "0.12.0",
        "date": "2026-10-09",
        "changes": [
            "Nowa zakładka MARŻA (do włączenia w Ustawieniach): kalkulator marży Wrocław + Opole – te same "
            "reguły co „AKTUALIZUJ WSZYSTKO”, przeciąganie raportów, podgląd dla handlowców i e-maile",
        ],
    },
    {
        "version": "0.11.2",
        "date": "2026-10-09",
        "changes": [
            "Automatyczne zgłaszanie błędów do autora: rodzaj błędu, miejsce w programie i miejsce w kodzie "
            "(bez treści komunikatów, numerów, adresów i ścieżek)",
            "Nieoczekiwane błędy w oknie są zapisywane do data/error.log i pokazywane, zamiast cichej awarii",
        ],
    },
    {
        "version": "0.11.1",
        "date": "2026-10-09",
        "changes": ["Włączone wysyłanie anonimowych statystyk do arkusza właściciela programu"],
    },
    {
        "version": "0.11.0",
        "date": "2026-10-09",
        "changes": [
            "Anonimowe statystyki użycia (tylko liczby: uruchomienia, sprawdzenia, e-maile, błędy) – "
            "bez numerów, adresów e-mail i haseł; do wyłączenia w Ustawieniach",
        ],
    },
    {
        "version": "0.10.3",
        "date": "2026-10-09",
        "changes": [
            "Nazwa nadawcy e-maila (domyślnie „Kontrola eksportu – Latex Serwis”) – do zmiany w Ustawieniach",
        ],
    },
    {
        "version": "0.10.2",
        "date": "2026-10-09",
        "changes": [
            "Mniej pozycji „do weryfikacji”: numery różniące się tylko znakami typowo mylonymi przez OCR "
            "(9/S, 0/O, 1/I, 5/S, 8/B…) są uznawane za ten sam numer – informacja pod wynikiem",
        ],
    },
    {
        "version": "0.10.1",
        "date": "2026-10-09",
        "changes": [
            "Kliknięcie brakującego numeru kopiuje go do schowka, przycisk „Kopiuj wszystkie”",
            "Szczegóły odczytu w osobnym, dużym oknie",
            "Treść e-maila: przycisk „Powiększ” – edycja w dużym oknie",
            "Okno programu otwiera się na pełnym ekranie",
        ],
    },
    {
        "version": "0.10.0",
        "date": "2026-10-09",
        "changes": [
            "Odczyt raportu Integry z kolumny „Pojazd” – numer brany dokładnie z pozycji przed „ - marka”",
            "Rozpoznawane tablice indywidualne (np. D4DDY), pomijane wiersze bez pojazdu",
            "Koniec fałszywych numerów z PDF (np. daty „od 2026”, „eDrive40”)",
            "Ostrzeżenie, gdy wycinek z CRM nie obejmuje wszystkich dni z raportu Integry",
            "Dokładniejsza lista „do weryfikacji” (bez przekłamań z dodatkowych przebiegów OCR)",
        ],
    },
    {
        "version": "0.9.0",
        "date": "2026-10-09",
        "changes": [
            "Przeciąganie plików: PDF z Integry i zrzut z CRM można upuścić na okno (przycisk wyboru zostaje)",
            "Nowa zakładka Historia – każde sprawdzenie zapisywane, plik otwiera się w Excelu",
            "Numery zgłoszone wcześniej są oznaczane („zgłoszony …”) na ekranie i w e-mailu",
            "Kopia (DW) wysyłanego e-maila do nadawcy – do wyłączenia w Ustawieniach",
            "Hasło aplikacji Google zapisywane w postaci zaszyfrowanej (Windows DPAPI)",
        ],
    },
    {
        "version": "0.8.5",
        "date": "2026-10-09",
        "changes": [
            "Naprawa: odczyt wycinka (OCR) nie działał, gdy nazwa użytkownika Windows ma polskie znaki "
            "(np. C:\\Users\\Użytkownik)",
            "Naprawa: Ctrl+V w temacie i treści e-maila wkleja tekst (wcześniej próbował wkleić obraz)",
            "Uszkodzony plik ustawień nie blokuje już uruchomienia programu",
            "Każda wersja jest automatycznie testowana na Windows przed publikacją",
        ],
    },
    {
        "version": "0.8.4",
        "date": "2026-10-08",
        "changes": [
            "Stary adres aktualizacji (Dysk Google) usuwany z ustawień – pole puste oznacza GitHub",
        ],
    },
    {
        "version": "0.8.3",
        "date": "2026-10-08",
        "changes": [
            "Aktualizacje pobierane automatycznie z GitHuba (bez ręcznego podmieniania plików na Dysku)",
        ],
    },
    {
        "version": "0.8.2",
        "date": "2026-10-08",
        "changes": [
            "Naprawa: program nie uruchamiał się w pierwszej kompilacji IntegraCRM.exe 0.8.0 (brak modułu tkinter.font)",
        ],
    },
    {
        "version": "0.8.1",
        "date": "2026-10-08",
        "changes": [
            "Szybsze sprawdzanie – odczyt wycinka z CRM wykonywany równolegle (kilka razy krócej)",
        ],
    },
    {
        "version": "0.8.0",
        "date": "2026-10-08",
        "changes": [
            "Wersja IntegraCRM.exe – nie wymaga instalowania Pythona ani uprawnień administratora",
            "Tesseract OCR dołączony do paczki .exe (folder tesseract)",
            "Przygotuj.bat najpierw sprawdza, co jest już zainstalowane",
            "Paczka startowa bez danych autora – każdy wpisuje własny e-mail i odbiorców",
            "Nowy wygląd w barwach Latex Serwis: logo, czerwono-czarne przyciski, karty kroków, "
            "wyraźny wynik i lista brakujących numerów",
        ],
    },
    {
        "version": "0.7.0",
        "date": "2026-10-08",
        "changes": [
            "Numer wersji w tytule okna i nowa zakładka Pomoc z listą zmian",
            "Automatyczna aktualizacja przy starcie (z jednego wspólnego źródła)",
            "Przycisk „Przywróć poprzednią wersję” oraz plik Przywroc-poprzednia.bat",
            "Układ przenośny: program, ustawienia i środowisko w jednym folderze",
            "Przygotuj.bat – jednorazowe przygotowanie środowiska (Python i Tesseract w folderze)",
            "Błędy zapisywane do data/error.log",
        ],
    },
    {
        "version": "0.6.0",
        "date": "2026-10-08",
        "changes": [
            "Ostrzeżenie, gdy w PDF z Integry albo na wycinku nie znaleziono numerów "
            "(wcześniej program pisał „jest dobrze”)",
            "Kilka przebiegów OCR wycinka – mniej błędnie odczytanych numerów",
            "Porównanie toleruje jeden błędny znak (trafia do „do weryfikacji”)",
        ],
    },
    {
        "version": "0.5.0",
        "date": "2026-10-08",
        "changes": [
            "uruchom.bat samo wyszukuje Pythona, dodany instaluj.bat",
            "OCR po angielsku – nie wymaga polskiego pakietu Tesseracta",
        ],
    },
    {
        "version": "0.4.0",
        "date": "2026-10-08",
        "changes": [
            "Odczyt numerów z tabeli „Historia importów” w CRM (także tablice indywidualne, np. D4DDY)",
            "Pomijanie statusu i pozostałych kolumn – liczy się tylko numer rejestracyjny",
        ],
    },
    {
        "version": "0.3.0",
        "date": "2026-10-08",
        "changes": [
            "Okno Ustawienia: konto Gmail, hasło aplikacji, odbiorcy, ścieżka do Tesseracta",
            "Przycisk „Wyślij test”",
        ],
    },
    {
        "version": "0.2.0",
        "date": "2026-10-08",
        "changes": [
            "Wklejanie wycinka ekranu z CRM ze schowka (Ctrl+V)",
            "Dwa przyciski: „Sprawdź” i „Wyślij e-mail”, edytowalna treść e-maila",
        ],
    },
    {
        "version": "0.1.0",
        "date": "2026-10-08",
        "changes": [
            "Pierwsza wersja: porównanie numerów rejestracyjnych z PDF z Integry 7 "
            "z raportem CRM i e-mail do handlowców z brakującymi numerami",
        ],
    },
]
