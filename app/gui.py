"""IntegraCRM – okno główne programu (rdzeń).

Moduły (każdy ma README.md): kontrola/ (Kontrola CRM + Historia), marza/ (MARŻA), serwis/ (SERWIS QR),
uzytkownicy/ (Użytkownicy i dziennik). Wspólne: ui.py (wygląd), konfig.py (ustawienia), cloud.py (baza),
logowanie.py, ustawienia.py, updater.py. Mapa całości: CLAUDE.md w głównym folderze repozytorium.
"""
import os
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
import bledy
import cloud
import czuwanie
import updater
from version import CHANGELOG, RELEASED, VERSION
from ui import ASSETS, BG, BLACK, FlatButton, Fonts, INK, LINE, MUTED, RED, SURFACE, card, esc_zamyka, set_icon, step_badge, opis_bledu
from konfig import COMPANY, KONTROLA_WYGASZONA, SERWIS_WYGASZONY, load_config, migrate_config, save_config, update_source
from ustawienia import SettingsDialog
from logowanie import login_flow
try:
    from kontrola import history
except Exception:   # pragma: no cover – stare .exe bez bibliotek historii
    history = None
try:
    import stats
except Exception:   # pragma: no cover
    stats = None
try:
    import dnd
except Exception:   # pragma: no cover
    dnd = None
from kontrola.historia_zakladka import HistoriaMixin
from kontrola.zakladka import KontrolaMixin
from marza.zakladka import MarzaMixin
from serwis.zakladka import SerwisMixin
from oferty.zakladka import OfertyMixin
from uzytkownicy.zakladka import UzytkownicyMixin
from wyniki.zakladka import WynikiMixin
from dzis.zakladka import DzisMixin, kafle_konta, pokaz_dzis
from depozyt.zakladka import DepozytMixin
from powiadomienia.zakladka import PowiadomieniaMixin


STATS_INFO = ("Program wysyła anonimowe statystyki użycia: losowy identyfikator instalacji, wersję, "
              "rodzaj zdarzenia (uruchomienie, sprawdzenie, wysłany e-mail, błąd) i same liczby "
              "(ile numerów, ile braków, czas sprawdzenia). Nie wysyła numerów rejestracyjnych, adresów e-mail, "
              "haseł, nazw plików ani treści e-maili. Można to wyłączyć w Ustawieniach.")

# po zalogowaniu statystyki nie idą do arkusza – zdarzenia i błędy zapisuje dziennik firmy (stats.SESSION)
DZIENNIK_INFO = ("Program zapisuje w dzienniku firmy: logowania (z wersją programu), sprawdzenia, wysłane e-maile, "
                 "aktualizacje MARŻY, zamówienia w xPartner, zmiany uprawnień i ustawień oraz błędy programu. "
                 "Dziennik widzi tylko administrator.")

HELP_STEPS = [
    ("Raport z Integry 7", "Przeciągnij plik PDF na okno programu albo kliknij „Wybierz PDF”."),
    ("Dane z CRM", "Najlepiej: w CRM w „Listy kontrolne” pobierz raport .xlsx i przeciągnij go na okno "
                   "(albo „Raport z CRM (.xlsx)…”). Zaznacz serwisy do sprawdzenia (widzisz tylko "
                   "swoje oddziały) – wybór jest zapamiętywany."),
    ("Sprawdź", "Gdy oba pliki są wczytane, program sam porówna numery rejestracyjne (przycisk SPRAWDŹ – ponownie). "
                "Status i inne kolumny są pomijane. Karty plików zwijają się do jednej linii – „Zmień pliki” je przywraca."),
    ("Wyślij e-mail", "Jeśli czegoś brakuje, e-mail jest gotowy – możesz go poprawić i wysłać."),
]

# Pomoc: instrukcje tylko modułów, do których konto ma dostęp
HELP_MODULES = [
    ("crm", "Kontrola CRM", HELP_STEPS),
    ("historia", "Historia", [
        ("Zakładka HISTORIA", "Lista wszystkich sprawdzeń Twoich oddziałów: kto i kiedy sprawdzał, ile zleceń, "
                              "czego brakowało i do kogo poszedł e-mail. „Otwórz w Excelu” zapisuje całość do pliku."),
    ]),
    ("wyniki", "Wyniki marży", [
        ("Zakładka WYNIKI", "Pokazuje wynik marży Twojego oddziału w bieżącym miesiącu: zrobione, cel, % realizacji "
                            "celu i ile trzeba robić dziennie do końca miesiąca."),
        ("Plan na dziś i tempo", "Biały znacznik na pasku to miejsce, w którym powinniśmy być dziś według dni "
                                 "roboczych (bez niedziel i świąt). Tempo powyżej 100% – jesteśmy przed planem."),
        ("Aktualność", "Wyniki zmieniają się po każdej aktualizacji MARŻY w biurze – data jest w prawym górnym "
                       "rogu. Gdy zakładka jest otwarta, odświeża się sama co 5 minut (albo kliknij „Odśwież”)."),
    ]),
    ("marza", "MARŻA", [
        ("Raporty sprzedaży", "Przeciągnij „Raport sprzedaży towarów i usług” z Integry (Wrocław, Opole) na "
                              "zakładkę MARŻA i kliknij „AKTUALIZUJ WSZYSTKO”."),
        ("Po aktualizacji", "Kalkulatory, podgląd na Dysku Google i e-maile do zaznaczonych odbiorców aktualizują się "
                            "same; wyniki trafiają też do zakładki WYNIKI."),
    ]),
    ("oferty", "OFERTY", [
        ("Szybkie polecenie", "Wpisz np. „2055516 zimowe premium 4 szt” albo „2156017c” (dostawcze) i kliknij "
                              "„Zrób ofertę”. Opony z mniejszym stanem niż potrzeba są na końcu listy z dopiskiem "
                              "„⚠ tylko N szt.”. Można też wpisać niepełny rozmiar („20555”, „R20”) albo samą markę "
                              "i sezon („zima pirelli”) – nad wynikami pojawi się pasek rozmiarów do filtrowania "
                              "(najwyżej 1000 opon). Listę kilku aut wkleisz w „Kilka pojazdów, lista z maila albo Excel”."),
        ("Czujniki TPMS", "Przełącznik „Czujniki TPMS” w nagłówku Ofert: szybkie polecenie (np. „kia sportage 4 szt”, numer OE "
                          "ze starego czujnika, „uniwersalny srebrny”), filtry i dodawanie do koszyka. Koszyk jest wspólny z oponami – "
                          "opony i czujniki zamówisz jednym zamówieniem. Bez tworzenia ofert."),
        ("Felgi", "Przełącznik „Felgi”: szybkie polecenie (np. „5x112 R18 alu”, „audi a4 b9 2021”), kafelki ze zdjęciami "
                  "z xPartner. Kliknij do 3 felg – każda to osobna propozycja; do kompletu dodasz opony, czujniki TPMS, montaż "
                  "i przechowalnię. PDF każdej propozycji albo „Porównanie” wszystkich na jednej stronie."),
        ("Dobierz po aucie", "Przycisk „Dobierz po aucie” (felgi i opony): marka, model, rok, wersja → rozstaw śrub, otwór, "
                             "moment dokręcenia, ciśnienie i rozmiary fabryczne. „Szukaj felg” ocenia każdą felgę "
                             "(pasuje / z pierścieniem / sprawdź ET / nie pasuje), „Szukaj opon” wpisuje rozmiar do oferty."),
        ("Oferta i PDF", "Zaznacz opony i kliknij „Zrób ofertę z zaznaczonych” – ceny i stany odświeżą się na żywo. PDF dla klienta "
                         "z danymi Twojego oddziału; rabat wpisujesz w „Warunkach tej oferty”. W „Uwagi do oferty i dla klienta” "
                         "zapisz informacje tylko dla nas albo na PDF. Po prawej „Co dalej z tą ofertą” prowadzi po kolei: "
                         "wyślij klientowi, zaznacz odpowiedź, zamów, przekaż do serwisu."),
        ("Historia ofert", "Wszystkie oferty z uwagami i statusami. „Otwórz i odśwież” wczytuje ofertę z aktualnymi "
                           "cenami, „Zamów” prowadzi od razu do zamawiania."),
        ("Koszyk xPartner", "Opony dodasz przyciskiem koszyka w wynikach albo w ofercie. W koszyku: ilości, ceny zakupu, "
                            "adres dostawy oddziału albo jednorazowy. Faktura VAT i przelew są stałe; przed wysłaniem "
                            "pokazuje się kwota do potwierdzenia, a po – numer zamówienia z xPartner."),
        ("Zamówienia xPartner", "Otwarte zamówienia, zrealizowane (domyślnie 2 dni – dłuższy okres wybierz datami) "
                                "i faktury."),
    ]),
    ("depozyt", "DEPOZYT OPON", [
        ("Spis przechowalni", "Zakładka DEPOZYT to wspólny spis opon klientów z lokalizacją na regale – widzą go na żywo "
                              "wszyscy w oddziale. Dwuklik albo spacja odhacza „przywiezione” (zapisuje datę, godzinę "
                              "i kto), drugi raz – cofa. Prawy przycisk: komentarz, do wyjaśnienia, zmiana lokalizacji, historia."),
        ("Szukanie", "Wpisz numer – znajdzie go też z literówką (O/0, I/1, B/8, jedna-dwie złe litery; wynik z „≈”) "
                     "i wśród numerów w uwagach. Można szukać po lokalizacji, marce i komentarzu. Enter odhacza, "
                     "gdy jest jeden wynik."),
        ("Raport z Integry", "„Wczytaj raport z Integry” przyjmuje PDF przechowalni na dowolny dzień albo okres oraz Excel z harmonogramem wizyt (które umówione auta mają opony w depozycie). Na jutro – "
                             "lista do przygotowania ułożona trasą po regałach (kolejność regałów ustawia administrator) do druku; z dni, które "
                             "minęły – kontrola: co nie jest odhaczone, czego nie ma w spisie, inna marka, niski bieżnik."),
    ]),
    ("serwis", "SERWIS QR", [
        ("Wpis serwisowy", "W zakładce SERWIS QR dodaj wpis (numer, przebieg, olej, filtry) i wydrukuj naklejkę "
                           "z kodem QR – klient zeskanuje ją telefonem i zobaczy historię auta."),
    ]),
]


# ---------- okno główne: rdzeń + zakładki modułów ----------
class App(DzisMixin, KontrolaMixin, DepozytMixin, HistoriaMixin, MarzaMixin, WynikiMixin, SerwisMixin, OfertyMixin, UzytkownicyMixin,
          PowiadomieniaMixin, tk.Tk):
    """Okno programu. Zakładki są w modułach (kontrola/, marza/, serwis/, uzytkownicy/) jako klasy *Mixin;
    tutaj: start, układ okna, zakładki wg uprawnień, aktualizacje, obsługa błędów."""
    def __init__(self, session=None):
        super().__init__()
        self.session = session   # zalogowany użytkownik (rola, moduły, oddziały)
        migrate_config()
        if session and history is not None:   # historia i rejestr zgłoszeń – wspólne, w bazie
            history.SESSION = session
            try:
                from marza import runner as _mr
                _mr.SESSION = session
            except Exception:
                pass
            if stats is not None:
                stats.SESSION = session
            # wszystkie błędy → data/error.log i Dziennik zmian (2026-12-22)
            bledy.WYSLIJ = lambda obiekt, etykieta, szcz: session.rpc(
                "log_event", p_action="błąd", p_entity=obiekt, p_label=etykieta, p_detail=szcz)
            bledy.podlacz_okno()
            threading.Thread(target=bledy.wyslij_kolejke, daemon=True).start()   # błędy zapisane bez internetu
            try:
                COMPANY.update(session.company())
            except Exception:   # chwilowy błąd sieci: ponawiamy w tle, żeby KONTROLA nie wzięła lokalnych odbiorców
                def _firmowe():
                    for _ in range(5):
                        time.sleep(20)
                        try:
                            dane = session.company()
                        except Exception:
                            continue
                        self.after(0, lambda d=dane: (COMPANY.update(d), self.kontrola_odswiez_odbiorcow()))
                        return
                threading.Thread(target=_firmowe, daemon=True).start()

            def _sync():
                try:
                    n = history.migrate_local()
                    history.reported(refresh=True)
                    if n:
                        self.after(0, lambda: self.say(f"Przeniesiono do bazy {n} pozycji (stara historia "
                                                       "i zgłoszone numery)."))
                        self.after(0, self.refresh_history)
                except Exception:
                    pass
            threading.Thread(target=_sync, daemon=True).start()
        if session:   # SERWIS QR korzysta z tej samej bazy co logowanie
            try:
                _c = load_config()
                if not _c.get("serwis_sb_url"):
                    _c.update(serwis_sb_url=cloud.URL, serwis_sb_key=cloud.ANON_KEY)
                    _c.setdefault("serwis_base", "")
                    if not _c.get("serwis_base"):
                        _c["serwis_base"] = "https://djjuniord-boop.github.io/IntegraCRM/"
                    save_config(_c)
            except Exception:
                pass
        self.fonts = Fonts(self)
        esc_zamyka(self)   # Esc zamyka okna dialogowe (jak „Anuluj”)
        self.title(f"Panel Latex Serwis  v{VERSION}")
        self.geometry("1200x820")
        try:
            self.state("zoomed")   # Windows: pełny ekran roboczy – więcej miejsca na wynik i mail
        except tk.TclError:
            pass
        self.minsize(1180, 680)
        self.configure(bg=BG)
        set_icon(self)
        self._style()
        self.pdf_path = tk.StringVar()
        self.crm_rows = None     # raport .xlsx z „Listy kontrolne”
        self.crm_file = ""
        self.branch_vars = {}
        self._thumb = None
        self._logo = None
        self.result = None
        self.hist_index = None
        self._build()
        self.dnd_ok = dnd.enable(self, self.on_drop) if dnd else False
        shot = os.environ.get("INTEGRA_SHOT")   # tryb zrzutów ekranu (kontrola wyglądu w GitHub Actions)
        if shot:
            self.after(2500, self._screenshots, shot)
            return
        _c = load_config()
        if not self.session and not (_c["gmail_user"] and _c["gmail_app_password"]):   # po zalogowaniu maile wysyła serwer
            self.after(400, lambda: SettingsDialog(self))
        self.after(900, lambda: self.check_updates(manual=False))
        if self.session:
            self.after(30 * 60 * 1000, self._keep_session)
            self.after(1500, lambda: czuwanie.start(self))   # aktywność, nowe wersje w trakcie pracy, zamknięcie po 8 h (po potwierdzeniu)
            self.after(3000, self.powiadomienia_start)       # 🔔 powiadomienia z ofert – co 30 s
        self._stat("start")

    def _screenshots(self, out_dir):
        try:
            self._screenshots_inner(out_dir)
        except Exception:
            import traceback
            with open(f"{out_dir}/error.txt", "w", encoding="utf-8") as fh:
                fh.write(traceback.format_exc())
        finally:
            os._exit(0)

    def _simulate_drop(self, path):
        """Test: wysyła do okna komunikat WM_DROPFILES, jak przy upuszczeniu pliku z Eksploratora."""
        import ctypes
        import struct
        data = path.encode("utf-16-le") + b"\0\0\0\0"
        header = struct.pack("<IiiII", 20, 0, 0, 0, 1)        # DROPFILES: pFiles=20, pt, fNC, fWide=1
        k32 = ctypes.windll.kernel32
        k32.GlobalAlloc.restype = ctypes.c_void_p
        k32.GlobalLock.restype = ctypes.c_void_p
        k32.GlobalLock.argtypes = [ctypes.c_void_p]
        k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
        h = k32.GlobalAlloc(0x0042, len(header) + len(data))   # GHND
        ptr = k32.GlobalLock(h)
        ctypes.memmove(ptr, header + data, len(header) + len(data))
        k32.GlobalUnlock(h)
        u32 = ctypes.windll.user32
        u32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
        u32.PostMessageW(self.winfo_id(), 0x0233, h, 0)

    def _screenshots_inner(self, out_dir):
        from PIL import ImageGrab

        def grab(win, name):
            win.update()
            x, y = win.winfo_rootx(), win.winfo_rooty()
            ImageGrab.grab((x, y, x + win.winfo_width(), y + win.winfo_height())).save(f"{out_dir}/{name}.png")
        self.lift()
        self.attributes("-topmost", True)
        with open(f"{out_dir}/dnd.txt", "w", encoding="utf-8") as fh:
            fh.write(f"enable={self.dnd_ok}\n")
        if "main" in self.pages:
            self.show_tab("main")
        if self.dnd_ok and "main" in self.pages:
            self._simulate_drop(r"C:\Raporty\Integra zakończone 09.10.pdf")
            import time
            t_end = time.time() + 1.5
            while time.time() < t_end:
                self.update()
                time.sleep(0.05)
        grab(self, "1-kontrola")
        with open(f"{out_dir}/dnd.txt", "a", encoding="utf-8") as fh:
            fh.write(f"pdf_after_drop={self.pdf_path.get()}\n")
        self.set_chips(["DW12345", "WE7A071"], [("DX7806F", "DX78O6F")])
        self.set_banner("bad", "✖  W CRM brakuje 2 i 1 do weryfikacji z 12 zleceń. E-mail jest gotowy.")
        self.subject.set("Brak zleceń w CRM – prośba o eksport")
        self.mail_body.insert("1.0", "Dzień dobry,\n\nw CRM brakuje zleceń o numerach: DW12345, WE7A071.\n")
        self.btn_send.set_enabled(True)
        self._kontrola_zwin_jesli_nisko()
        grab(self, "2-wynik")
        mw = self.edit_mail_big()
        mw.attributes("-topmost", True)
        grab(mw, "6-mail-duzy")
        mw.destroy()
        self.show_tab("help")
        grab(self, "3-pomoc")
        if "hist" in self.pages:
            self.show_tab("hist")
            grab(self, "5-historia")
        if "marza" in self.pages:
            self.show_tab("marza")
            grab(self, "7-marza")
        if "serwis" in self.pages:
            import time
            self.show_tab("serwis")
            t_end = time.time() + 60
            while time.time() < t_end and not self._serwis_hwnd:
                self.update()
                time.sleep(0.1)
            for _ in range(20):
                self.update()
                time.sleep(0.1)
            with open(f"{out_dir}/serwis_embed.txt", "w", encoding="utf-8") as fh:
                fh.write(f"embedded={bool(self._serwis_hwnd)}\nmsg={self.serwis_msg.cget('text')}\n")
            grab(self, "8-serwis")
            self.show_tab("help")
            self.update()
            time.sleep(0.5)
            grab(self, "8b-serwis-ukryty")
            self.serwis_stop()
        d = SettingsDialog(self)
        d.attributes("-topmost", True)
        grab(d, "4-ustawienia")

    def _style(self):
        s = ttk.Style(self)
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        f = self.fonts
        s.configure("TEntry", fieldbackground=SURFACE, bordercolor=LINE, lightcolor=LINE,
                    darkcolor=LINE, padding=4)
        s.map("TEntry", bordercolor=[("focus", RED)], lightcolor=[("focus", RED)])
        s.configure("TCheckbutton", background=SURFACE, foreground=INK, font=f.body)
        s.map("TCheckbutton", background=[("active", SURFACE)], indicatorcolor=[("selected", RED)])
        s.configure("Vertical.TScrollbar", background="#DDDDDD", troughcolor=BG, bordercolor=BG,
                    arrowcolor=MUTED, lightcolor="#DDDDDD", darkcolor="#DDDDDD")
        # tabele: płaskie nagłówki bez wypukłych ramek, wyższe wiersze, zaznaczenie w kolorze firmy
        s.configure("Treeview", font=f.body, rowheight=26, background=SURFACE, fieldbackground=SURFACE,
                    bordercolor=LINE, lightcolor=LINE, darkcolor=LINE)
        s.configure("Treeview.Heading", font=f.label, background=BG, foreground=INK, relief="flat",
                    bordercolor=LINE, lightcolor=BG, darkcolor=BG, padding=(6, 5))
        s.map("Treeview.Heading", background=[("active", "#EBEBEB")])
        s.map("Treeview", background=[("selected", RED)], foreground=[("selected", "white")])

    # ---------- układ ----------
    def _build(self):
        f = self.fonts
        # jeden pasek: logo, zakładki, powiadomienia i konto (2026-12-22) – więcej miejsca na pracę
        head = tk.Frame(self, bg=BLACK)
        head.pack(fill="x")
        try:
            self._logo = tk.PhotoImage(file=str(ASSETS / "logo_pasek.png"))
            tk.Label(head, image=self._logo, bg=SURFACE, padx=0, pady=0).pack(side="left", ipadx=12, ipady=5, fill="y")
        except tk.TclError:
            tk.Label(head, text="LATEX", bg=SURFACE, fg=RED, font=(f.family, 16, "bold")).pack(side="left", ipadx=12, fill="y")
        kto = (self.session.profile.get("name") or self.session.email) if self.session else "Ustawienia"
        FlatButton(head, f"{kto}  ▾", self.menu_konta, "pasek", f.body, 14, 7).pack(side="right", padx=(0, 8))
        self.powiadomienia_przycisk(head)   # 🔔 powiadomienia z ofert (2026-12-19)
        tabs = tk.Frame(head, bg=BLACK)
        tabs.pack(side="left", fill="y", padx=(8, 0))
        tk.Frame(self, bg=RED, height=3).pack(fill="x")
        self.pages, self.tab_btns, self.tab_names = {}, {}, {}
        holder = tk.Frame(self, bg=BG)
        holder.pack(fill="both", expand=True)
        shot = bool(os.environ.get("INTEGRA_SHOT"))
        can = (lambda m: shot or self.session.can(m)) if self.session else (lambda m: True)
        tab_list = []
        if self.session and pokaz_dzis(kafle_konta(can)):   # ekran startowy – konto z Ofertami albo kilkoma modułami
            tab_list.append(("dzis", "Dziś"))
        if can("oferty"):
            tab_list.append(("oferty", "Oferty"))
        # każda zakładka to osobny moduł włączany w uprawnieniach konta (admin ma wszystkie)
        if can("crm") and not KONTROLA_WYGASZONA:
            tab_list.append(("main", "Kontrola"))
        if can("historia") and not KONTROLA_WYGASZONA:
            tab_list.append(("hist", "Historia"))
        if can("marza"):
            tab_list.append(("marza", "Marża"))
        if can("wyniki") or can("marza"):   # baza też daje wyniki kontom z MARŻĄ
            tab_list.append(("wyniki", "Wyniki"))
        if can("serwis") and not SERWIS_WYGASZONY:
            tab_list.append(("serwis", "Serwis QR"))
        if can("depozyt"):
            tab_list.append(("depozyt", "Depozyt"))
        if self.session and self.session.is_admin:
            tab_list.append(("users", "Użytkownicy"))
        tab_list.append(("help", "Pomoc"))
        self.current_tab = tab_list[0][0]
        for key, label in tab_list:
            b = tk.Label(tabs, text=label, bg=BLACK, fg="#D6D6D6", font=(f.family, 11), padx=13, pady=9,
                         cursor="hand2")
            b.pack(side="left", fill="y")
            b.bind("<Button-1>", lambda e, k=key: self.show_tab(k))
            self.tab_btns[key] = b
            self.tab_names[key] = label
            self.pages[key] = tk.Frame(holder, bg=BG, padx=22, pady=10)
        # bez modułu – elementy używane przez inne funkcje okna budowane poza ekranem
        self._build_main(self.pages["main"] if "main" in self.pages else tk.Frame(self))
        self._build_history(self.pages["hist"] if "hist" in self.pages else tk.Frame(self))
        self._build_help(self.pages["help"])
        if "dzis" in self.pages:
            try:   # błąd ekranu startowego nie może zablokować programu
                self._build_dzis(self.pages["dzis"])
            except Exception as e:
                self._report(e, "zakładka DZIŚ")
                tk.Label(self.pages["dzis"], text="Nie udało się przygotować ekranu startowego – wybierz zakładkę u góry.",
                         bg=BG, fg=MUTED).pack(anchor="w")
        if "users" in self.pages:
            self._build_users(self.pages["users"])
        if "marza" in self.pages:
            self._build_marza(self.pages["marza"])
        if "wyniki" in self.pages:
            self._build_wyniki(self.pages["wyniki"])
        if "serwis" in self.pages:
            try:
                self._build_serwis(self.pages["serwis"])
            except Exception as e:   # beta nie może zablokować reszty programu
                tk.Label(self.pages["serwis"], text=f"Nie udało się wczytać zakładki SERWIS QR: {e}",
                         bg=BG, fg=RED, font=self.fonts.body).pack(anchor="w")
        if "oferty" in self.pages:
            try:
                self._build_oferty(self.pages["oferty"])
            except Exception as e:   # beta nie może zablokować reszty programu
                tk.Label(self.pages["oferty"], text=f"Nie udało się wczytać zakładki OFERTY: {e}",
                         bg=BG, fg=RED, font=self.fonts.body).pack(anchor="w")
        if "depozyt" in self.pages:
            try:
                self._build_depozyt(self.pages["depozyt"])
            except Exception as e:   # nowy moduł nie może zablokować reszty programu
                self._report(e, "zakładka DEPOZYT")
                tk.Label(self.pages["depozyt"], text=f"Nie udało się wczytać zakładki DEPOZYT: {e}",
                         bg=BG, fg=RED, font=self.fonts.body).pack(anchor="w")
        self.show_tab(self.current_tab)

    def menu_konta(self):
        """Menu pod nazwiskiem: ustawienia, ponowne uruchomienie Ofert, wylogowanie."""
        m = tk.Menu(self, tearoff=0, font=self.fonts.body)
        if self.session:
            m.add_command(label=f"{self.session.email} – {'administrator' if self.session.is_admin else 'użytkownik'}", state="disabled")
        if not self.session or self.session.is_admin or not KONTROLA_WYGASZONA:   # pracownik nie ma tam teraz nic do ustawienia
            m.add_command(label="Ustawienia", command=lambda: SettingsDialog(self))
        if "oferty" in self.pages:
            m.add_command(label="Uruchom Oferty ponownie", command=self.oferty_restart)
        if self.session:
            m.add_separator()
            m.add_command(label="Wyloguj", command=self.logout)
        try:
            m.tk_popup(self.winfo_pointerx(), self.winfo_pointery() + 12)
        finally:
            m.grab_release()

    def logout(self):
        if not messagebox.askyesno("Wyloguj", "Wylogować się? Program zostanie zamknięty."):
            return
        try:
            self.session.logout()
        except Exception:
            pass
        self._on_close() if hasattr(self, "_on_close") else self.destroy()

    def _session_ended(self):
        if getattr(self, "_ended", False):
            return
        if czuwanie._zajety(self):   # nie przerywamy wysyłki e-maila, MARŻY ani aktualizacji (kilka sekund)
            self.after(5 * 1000, self._session_ended)
            return
        self._ended = True
        cloud.forget()
        messagebox.showinfo("Wylogowano", "Administrator wylogował Twoje konto albo sesja wygasła.\n"
                            "Program zostanie zamknięty – uruchom go ponownie i zaloguj się.")
        self._on_close()

    def destroy(self):
        """Przed zamknięciem okna anulujemy zaplanowane odświeżenia (WYNIKI, STATYSTYKI, UŻYTKOWNICY, DZIŚ…) –
        inaczej Tcl wypisuje błędy „invalid command name” po zamknięciu."""
        try:
            for job in self.tk.splitlist(self.tk.call("after", "info")):
                try:
                    self.after_cancel(job)
                except tk.TclError:
                    pass
        except tk.TclError:
            pass
        super().destroy()

    def _on_close(self):
        self.serwis_stop()
        try:
            self.oferty_stop()
        except Exception:
            pass
        try:
            from serwis import serwis_qr
            serwis_qr.clear_token()
        except Exception:
            pass
        self.destroy()

    def _keep_session(self):
        """Co 30 min odświeża logowanie (token ważny ok. 1 godz.) i przekazuje go panelowi SERWIS QR."""
        def work():
            try:
                self.session.refresh()
                if cloud.SESSION_FILE.exists():
                    cloud.remember(self.session)
                from serwis import serwis_qr
                if serwis_qr.TOKEN_FILE.exists():
                    serwis_qr.write_token(self.session.access)
            except cloud.SessionEnded:   # odrzucony token – zamykamy tylko, gdy baza potwierdzi brak sesji
                try:
                    if self.session.rpc("session_ok") is False:
                        self.after(0, self._session_ended)
                except Exception:
                    pass
            except Exception:
                pass
        threading.Thread(target=work, daemon=True).start()
        czuwanie.co_30_min(self)
        self.after(30 * 60 * 1000, self._keep_session)

    def show_tab(self, key):
        for k, p in self.pages.items():
            p.pack_forget()
            self.tab_btns[k].config(fg="#D6D6D6", bg=BLACK)
        self.current_tab = key
        self.pages[key].pack(fill="both", expand=True)
        self.tab_btns[key].config(fg="white", bg=RED)
        self.title(f"Panel Latex Serwis  v{VERSION} – {self.tab_names.get(key, '')}")
        if key == "dzis" and hasattr(self, "dzis_wiersze"):
            self.dzis_odswiez()
        if "serwis" in self.pages and hasattr(self, "serwis_host"):
            try:
                if key == "serwis":
                    self.after(50, self.serwis_on_show)
                else:
                    self.serwis_on_hide()
            except Exception:
                pass
        if "oferty" in self.pages and hasattr(self, "of_host"):
            try:
                if key == "oferty":
                    self.after(50, self.oferty_on_show)
                else:
                    self.oferty_on_hide()
            except Exception:
                pass

    def _build_help(self, page):
        f = self.fonts
        top = card(page, padx=18, pady=14)
        top.pack(fill="x")
        tk.Label(top, text=f"Wersja {VERSION}", bg=SURFACE, fg=BLACK, font=f.h1).pack(anchor="w")
        tk.Label(top, text=f"wydana {RELEASED}", bg=SURFACE, fg=MUTED, font=f.small).pack(anchor="w")
        self.upd_status = tk.Label(top, text="", bg=SURFACE, fg=INK, font=f.body, anchor="w", justify="left")
        self.upd_status.pack(fill="x", pady=(8, 8))
        r = tk.Frame(top, bg=SURFACE)
        r.pack(anchor="w")
        self.btn_update = FlatButton(r, "Sprawdź aktualizacje", lambda: self.check_updates(manual=True),
                                     "primary", f.body, 14, 6)
        self.btn_update.pack(side="left")
        if self.session is None or self.session.is_admin:   # cofnięcie wersji tylko administrator
            FlatButton(r, "Przywróć poprzednią wersję", self.rollback, "ghost", f.body, 14, 6).pack(side="left", padx=8)

        tk.Label(top, text="Prywatność: " + (DZIENNIK_INFO if self.session else STATS_INFO)[:1].lower() + (DZIENNIK_INFO if self.session else STATS_INFO)[1:], bg=SURFACE, fg=MUTED,
                 font=f.small,
                 wraplength=880, justify="left").pack(anchor="w", pady=(10, 0))
        how = card(page, padx=18, pady=14)
        how.pack(fill="x", pady=12)
        tk.Label(how, text="Jak używać", bg=SURFACE, fg=BLACK, font=f.h2).pack(anchor="w", pady=(0, 4))
        strona = {"crm": "main", "historia": "hist"}   # pomoc tylko do zakładek, które konto naprawdę ma
        mods = [(k, n, st) for k, n, st in HELP_MODULES if strona.get(k, k) in self.pages]
        steps_box = tk.Frame(how, bg=SURFACE)
        btns = {}

        def show(key):   # instrukcja jednego modułu naraz – przy kilku modułach strona się nie przepełnia
            for w in steps_box.winfo_children():
                w.destroy()
            for k, b in btns.items():
                b.config(bg=RED if k == key else SURFACE, fg="white" if k == key else INK)
            steps = next(st for k, _, st in mods if k == key)
            for i, (t, d) in enumerate(steps, 1):
                row = tk.Frame(steps_box, bg=SURFACE)
                row.pack(fill="x", pady=3)
                step_badge(row, i, f).pack(side="left", anchor="n")
                tx = tk.Frame(row, bg=SURFACE)
                tx.pack(side="left", padx=10, fill="x")
                tk.Label(tx, text=t, bg=SURFACE, fg=BLACK, font=f.label).pack(anchor="w")
                tk.Label(tx, text=d, bg=SURFACE, fg=INK, font=f.body, wraplength=780, justify="left").pack(anchor="w")
        if len(mods) > 1:
            sel = tk.Frame(how, bg=SURFACE)
            sel.pack(anchor="w", pady=(0, 8))
            for k, name, _ in mods:
                b = tk.Label(sel, text=name, font=f.small, padx=12, pady=4, cursor="hand2",
                             highlightthickness=1, highlightbackground=LINE)
                b.pack(side="left", padx=(0, 6))
                b.bind("<Button-1>", lambda e, k=k: show(k))
                btns[k] = b
        steps_box.pack(fill="x")
        if mods:
            show(mods[0][0])
        else:
            tk.Label(how, text="To konto nie ma teraz żadnej zakładki. O dostęp poproś administratora.", bg=SURFACE, fg=INK,
                     font=f.body).pack(anchor="w")

        log = card(page, padx=18, pady=14)
        log.pack(fill="both", expand=True)
        tk.Label(log, text="Historia zmian", bg=SURFACE, fg=BLACK, font=f.h2).pack(anchor="w", pady=(0, 6))
        box = tk.Text(log, font=f.body, wrap="word", relief="flat", bg=SURFACE, fg=INK, padx=2)
        sb = ttk.Scrollbar(log, command=box.yview)
        box.config(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        box.pack(fill="both", expand=True)
        box.tag_config("ver", font=f.label, foreground=RED, spacing1=8)
        box.tag_config("date", foreground=MUTED, font=f.small)
        for e in CHANGELOG:
            box.insert("end", f"Wersja {e['version']}", "ver")
            box.insert("end", f"   {e['date']}\n", "date")
            for ch in e["changes"]:
                box.insert("end", f"  •  {ch}\n")
        box.config(state="disabled")

    def copy_text(self, text, info=None):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.copy_info.config(text=info or f"✔ Skopiowano: {text}")
        self.after(3000, lambda: self.copy_info.config(text=""))

    def _text_window(self, title, content, editable=False, on_save=None):
        f = self.fonts
        w = tk.Toplevel(self)
        w.title(title)
        w.geometry("900x620")
        w.configure(bg=SURFACE)
        w.transient(self)
        set_icon(w)
        tk.Frame(w, bg=RED, height=4).pack(fill="x")
        bar = tk.Frame(w, bg=SURFACE, padx=14, pady=10)
        bar.pack(side="bottom", fill="x")
        box = tk.Frame(w, bg=SURFACE, padx=14, pady=10)
        box.pack(fill="both", expand=True)
        t = tk.Text(box, font=f.mono if not editable else (f.family, 11), wrap="word", bg=SURFACE, fg=INK,
                    relief="flat", highlightthickness=1, highlightbackground=LINE, padx=10, pady=8)
        sb = ttk.Scrollbar(box, command=t.yview)
        t.config(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        t.pack(fill="both", expand=True)
        t.insert("1.0", content)
        if not editable:
            t.config(state="disabled")
        FlatButton(bar, "Kopiuj całość", lambda: self.copy_text(t.get("1.0", "end").strip(), "✔ Skopiowano tekst"),
                   "ghost", f.body, 12, 5).pack(side="left")
        if editable:
            def save():
                on_save(t.get("1.0", "end").strip())
                w.destroy()

            def zamknij():   # krzyżyk, Esc, „Anuluj” – przy zmienionej treści pytamy, żeby nie zgubić poprawek
                if t.get("1.0", "end").strip() != content.strip():
                    odp = messagebox.askyesnocancel("Treść zmieniona", "Zapisać zmiany w treści e-maila?", parent=w)
                    if odp is None:
                        return
                    if odp:
                        save()
                        return
                w.destroy()
            w.protocol("WM_DELETE_WINDOW", zamknij)
            FlatButton(bar, "Zapisz zmiany", save, "primary", f.label, 16, 5).pack(side="right")
            FlatButton(bar, "Anuluj", zamknij, "ghost", f.body, 12, 5).pack(side="right", padx=8)
        else:
            FlatButton(bar, "Zamknij", w.destroy, "dark", f.body, 14, 5).pack(side="right")
        t.focus_set()
        return w

    # ---------- aktualizacje ----------
    def set_update_status(self, text):
        self.upd_status.config(text=text)

    def check_updates(self, manual: bool):
        src = update_source(load_config())
        if not src:
            self.set_update_status("Aktualizacje wyłączone – nie ustawiono źródła (Ustawienia).")
            if manual:
                messagebox.showinfo("Aktualizacje", "Nie ustawiono źródła aktualizacji.\nWpisz je w Ustawieniach.")
            return
        self.set_update_status("Sprawdzam aktualizacje…")
        threading.Thread(target=self._update_worker, args=(src, manual), daemon=True).start()

    def _update_worker(self, src, manual):
        try:
            m, newer = updater.check(src)
            self.after(0, self._update_checked, m, newer, manual, None)
        except Exception as e:
            if manual:
                self._report(e, "sprawdzanie aktualizacji")
            self.after(0, self._update_checked, None, False, manual, e)

    def _update_checked(self, m, newer, manual, err, ask=True):
        if err:
            import urllib.error
            if isinstance(err, urllib.error.HTTPError):
                why = (f"serwer aktualizacji odpowiedział błędem {err.code} – spróbuj później; jeśli to się "
                       "powtarza, zgłoś administratorowi")
            elif isinstance(err, OSError):
                why = "brak połączenia ze źródłem aktualizacji – sprawdź połączenie z internetem i spróbuj później."
            elif isinstance(err, ValueError):
                why = "nieprawidłowy opis aktualizacji na serwerze – zgłoś administratorowi"
            else:
                why = str(err)
            self.set_update_status(f"Nie udało się sprawdzić aktualizacji: {why}")
            if manual:
                messagebox.showerror("Aktualizacje", f"Nie udało się sprawdzić aktualizacji:\n{why}")
            return
        if not newer:
            self.set_update_status(f"✔ Masz najnowszą wersję ({VERSION}).")
            if manual:
                messagebox.showinfo("Aktualizacje", f"Masz najnowszą wersję ({VERSION}).")
            return
        if ask:   # czuwanie (w trakcie pracy) pyta wcześniej swoim oknem
            notes = "\n".join("• " + n for n in m.get("notes", []))
            messagebox.showinfo("Aktualizacja", f"Dostępna nowa wersja {m['version']}.\n"
                                "Program zaktualizuje się teraz i uruchomi ponownie.\n\n" + notes)
        self.updating = True   # czuwanie nie zamknie programu w trakcie kopiowania plików
        self.set_update_status(f"Aktualizuję do wersji {m['version']}…")
        self.btn_update.set_enabled(False)
        threading.Thread(target=self._apply_worker, args=(m,), daemon=True).start()

    def _apply_worker(self, m):
        try:
            updater.apply(m)
            self.after(0, self._restart)
        except Exception as e:
            self._report(e, "instalacja aktualizacji")
            self.after(0, self._apply_failed, e)

    def _restart(self):
        self.destroy()
        updater.restart()

    def _apply_failed(self, e):
        self.updating = False
        self.btn_update.set_enabled(True)
        self.set_update_status(f"Aktualizacja nie powiodła się: {e}")
        messagebox.showerror("Aktualizacja", f"Aktualizacja nie powiodła się:\n{opis_bledu(e)}\n\n"
                             f"Program działa dalej w wersji {VERSION}.")

    def rollback(self):
        if not updater.has_backup():
            messagebox.showinfo("Przywracanie", "Brak zapisanej poprzedniej wersji.")
            return
        if not messagebox.askyesno("Przywracanie", "Przywrócić poprzednią wersję programu?\n"
                                   "Program uruchomi się ponownie."):
            return
        try:
            updater.rollback(pin=True)
        except Exception as e:
            self._report(e, "przywracanie wersji")
            messagebox.showerror("Przywracanie", f"Nie udało się przywrócić:\n{opis_bledu(e)}")
            return
        self._restart()

    def _report(self, exc, where):
        if stats is not None:
            try:
                stats.report_exception(exc, where, load_config())
            except Exception:
                pass

    def report_callback_exception(self, exc, val, tb):
        """Nieobsłużony błąd w oknie: zapis do data/error.log, zgłoszenie i komunikat zamiast cichej awarii."""
        self._report(val, "okno programu")
        try:
            messagebox.showerror("Błąd", f"Wystąpił nieoczekiwany błąd:\n{val}\n\nZostał zapisany i zgłoszony autorowi.")
        except Exception:
            pass

    def _stat(self, name, **values):
        if stats is not None:
            try:
                stats.event(name, load_config(), **values)
            except Exception:
                pass

    def on_drop(self, files):
        """Upuszczone pliki: PDF z Integry i raport .xlsx z CRM → KONTROLA (na zakładce MARŻA – raporty marży)."""
        if getattr(self, "current_tab", "") == "marza":
            self.marza_add(files)
            return
        if any(f.lower().endswith((".pdf", ".xlsx", ".csv")) for f in files) and getattr(self, "current_tab", "") != "main":
            if "main" not in self.pages:
                messagebox.showinfo("Przeciągnij plik", "Raporty sprzedaży przeciągnij na zakładkę Marża."
                                    if "marza" in self.pages else "Na tej zakładce nie wczytuje się plików.")
                return
            self.show_tab("main")   # np. upuszczenie na ekranie DZIŚ – wynik musi być widoczny
        used = False
        for fp in files:
            low = fp.lower()
            if low.endswith(".pdf"):
                self.set_pdf(fp)
                used = True
            elif low.endswith((".xlsx", ".csv")):
                self.set_report(fp)
                used = True
            elif low.endswith((".png", ".jpg", ".jpeg", ".bmp")):
                messagebox.showinfo("Zrzut ekranu", "Zrzuty ekranu z CRM nie są już obsługiwane – pobierz w CRM "
                                    "raport .xlsx z „Listy kontrolne” i przeciągnij go na okno.")
                used = True
        if not used:
            messagebox.showinfo("Przeciągnij plik", "Przeciągnij raport PDF z Integry albo raport .xlsx z CRM.")

    # ---------- logika ----------
    def say(self, text):
        """Bezpieczne z wątku roboczego – dopisuje linię do „Szczegółów”."""
        def _do():
            self.log.insert("end", text + "\n")
            self.log.see("end")
        self.after(0, _do)

    def ui(self, fn, *a):
        self.after(0, fn, *a)




def main():
    if os.environ.get("INTEGRA_SELFTEST"):   # test bez okna (GitHub Actions)
        import selftest
        os._exit(selftest.run(os.environ["INTEGRA_SELFTEST"]))
    try:  # ostrzejszy tekst na ekranach z powiększeniem
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    if os.environ.get("INTEGRA_SHOT"):   # zrzuty ekranu w GitHub Actions – bez logowania
        App(None).mainloop()
        return
    sess = login_flow()
    if sess is None:
        return
    App(sess).mainloop()

# Nazwy używane przez testy i starsze odwołania (gui.SettingsDialog, gui.UserDialog …)
from marza.okna import MarzaRecipientsDialog  # noqa: E402
from uzytkownicy.okna import AuditWindow, UserDialog  # noqa: E402

__all__ = ["App", "main", "login_flow", "SettingsDialog", "UserDialog", "AuditWindow",
           "MarzaRecipientsDialog"]
