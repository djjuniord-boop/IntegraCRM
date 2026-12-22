"""Dziś: ekran startowy – co jest do zrobienia (nowy układ 2026-12-22). Części tylko dla modułów konta; dane wczytywane w tle (zasada z CLAUDE.md: wątek nie
dotyka okna – wynik przez self.after). Zakładka jest pierwsza, gdy konto ma Oferty albo co najmniej dwa moduły."""
import datetime
import threading
import tkinter as tk
import urllib.parse

import bledy
from ui import BG, BLACK, FlatButton, INK, LINE, MUTED, RED, RED_DARK, SURFACE, card, odmiana, opis_bledu

DNI = ["poniedziałek", "wtorek", "środa", "czwartek", "piątek", "sobota", "niedziela"]
MIESIACE = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "października",
            "listopada", "grudnia"]
LICZNIKI = {"oddzwon": ("klient do oddzwonienia", "klientów do oddzwonienia", "klientów do oddzwonienia"),
            "powiadomienia": ("powiadomienie do przyjęcia", "powiadomienia do przyjęcia", "powiadomień do przyjęcia"),
            "niewyslane": ("oferta niewysłana (7 dni)", "oferty niewysłane (7 dni)", "ofert niewysłanych (7 dni)"),
            "przyjete": ("przyjęta – do zamówienia", "przyjęte – do zamówienia", "przyjętych – do zamówienia")}
ODSWIEZ_MS = 5 * 60 * 1000


def skroc(t, n) -> str:
    t = " ".join(str(t or "").split())
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def kafle_konta(can) -> list:
    """Klucze kafli dla konta (can = funkcja uprawnień)."""
    out = []
    if can("crm") and not _wygaszone("KONTROLA_WYGASZONA"):
        out.append("kontrola")
    if can("marza"):
        out.append("marza")
    if can("wyniki") or can("marza"):
        out.append("wyniki")
    if can("oferty"):
        out.append("oferty")
    if can("serwis") and not _wygaszone("SERWIS_WYGASZONY"):
        out.append("serwis")
    return out


def pokaz_dzis(kafle) -> bool:
    """Ekran startowy: konto z Ofertami (oddzwonienia, powiadomienia) albo z co najmniej dwoma modułami."""
    return "oferty" in kafle or len(kafle) >= 2


def _wygaszone(nazwa):
    try:
        import konfig
        return bool(getattr(konfig, nazwa, False))
    except Exception:
        return False


def _czas(iso):
    try:
        return datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone()
    except (TypeError, ValueError):
        return None


def kiedy(t, teraz=None) -> str:
    """„dziś 06:40”, „wczoraj 15:20”, „3.11 15:20”."""
    if t is None:
        return "—"
    teraz = teraz or datetime.datetime.now().astimezone()
    if t.tzinfo and teraz.tzinfo:
        t = t.astimezone(teraz.tzinfo)
    d = (teraz.date() - t.date()).days
    dzien = "dziś" if d == 0 else "wczoraj" if d == 1 else f"{t.day}.{t.month:02d}"
    return f"{dzien} {t:%H:%M}"


def tekst_kontroli(row, teraz=None):
    """Kafel KONTROLA z ostatniego sprawdzenia (wiersz tabeli checks) → (opis, stan)."""
    if not row:
        return "Nie ma jeszcze sprawdzeń.", "brak"
    brak = len(row.get("missing") or [])
    t = kiedy(_czas(row.get("created_at")), teraz)
    if row.get("branches"):
        t += f" ({', '.join(row['branches'])})"
    if not brak:
        return f"Ostatnie sprawdzenie: {t} – wszystko było w CRM.", "ok"
    mail = "e-mail wysłany" if row.get("mail_to") else "e-mail NIE wysłany"
    return f"Ostatnie sprawdzenie: {t} – brakowało {brak} {odmiana(brak, 'numeru', 'numerów', 'numerów')}, {mail}.", \
        "ok" if row.get("mail_to") else "uwaga"


def tekst_marzy(rows, teraz=None):
    """Kafel MARŻA: ostatnia aktualizacja każdego oddziału → (opis, stan). Starsza niż 1 dzień = uwaga."""
    teraz = teraz or datetime.datetime.now().astimezone()
    ost = {}
    for r in rows or []:
        t = _czas(r.get("updated_at"))
        if t and (r.get("branch") not in ost or t > ost[r["branch"]]):
            ost[r["branch"]] = t
    if not ost:
        return "Brak aktualizacji w bazie.", "uwaga"
    nazwy = {"wroclaw": "Wrocław", "opole": "Opole"}
    linie, stan = [], "ok"
    for b, t in sorted(ost.items()):
        if t.tzinfo and teraz.tzinfo:
            t = t.astimezone(teraz.tzinfo)
        dni = (teraz.date() - t.date()).days
        if dni > 1 and teraz.weekday() != 6:
            stan = "uwaga"
        linie.append(f"{nazwy.get(b, b)}: {kiedy(t, teraz)}" + (f" (od {dni} dni bez aktualizacji)" if dni > 1 else ""))
    return "Ostatnia aktualizacja – " + ";  ".join(linie), stan


def nazwa_oferty(r) -> str:
    """Klient, a gdy go nie wpisano – auto albo rozmiar."""
    poj = [v for v in (r.get("pojazdy") or []) if isinstance(v, dict)]
    auta = ", ".join(" ".join(x for x in (v.get("rej"), v.get("pojazd")) if x) or v.get("rozmiar") or "" for v in poj[:2]).strip(", ")
    return " · ".join(x for x in ((r.get("klient") or "").strip(), auta) if x) or \
        ("Oferta felg" if r.get("typ") == "felgi" else "Oferta bez nazwy")


def ile_dni(iso, teraz=None) -> int:
    t = _czas(iso)
    return max(0, int(((teraz or datetime.datetime.now().astimezone()) - t).total_seconds() // 86400)) if t else 0


def podziel_oferty(rows, teraz=None) -> dict:
    """Oferty zalogowanej osoby → do oddzwonienia (wysłane 2 dni temu lub dawniej, najdłużej czekające pierwsze),
    niewysłane z ostatnich 7 dni, przyjęte – do zamówienia."""
    from oferty.silnik import do_oddzwonienia
    teraz = teraz or datetime.datetime.now().astimezone()
    oddzwon = sorted((r for r in rows or [] if do_oddzwonienia(r.get("status"), r.get("status_at"), teraz)),
                     key=lambda r: str(r.get("status_at")))
    nowe = [r for r in rows or [] if (r.get("status") or "nowa") == "nowa" and _czas(r.get("created_at"))
            and ile_dni(r.get("created_at"), teraz) < 7]
    return {"oddzwon": oddzwon, "niewyslane": nowe, "przyjete": [r for r in rows or [] if r.get("status") == "przyjeta"]}


LISTA_MAX = 5
POLA_OFERT = ("oid,klient,status,status_at,created_at,typ:dane->>typ_oferty,pojazdy:dane->pojazdy,oddzial:dane->>oddzial")


class DzisMixin:
    """Zakładka Dziś (część klasy okna App): co jest do zrobienia – oddzwonienia, powiadomienia, marża."""

    def _build_dzis(self, page):
        f = self.fonts
        s = self.session
        imie = ((s.profile.get("name") if s else "") or "").split(" ")[0]
        dzis = datetime.date.today()
        can = (lambda m: s.can(m)) if s else (lambda m: True)
        kafle = kafle_konta(can)
        self.dzis_oferty = "oferty" in kafle and "oferty" in self.pages
        self.dzis_wiersze, self.dzis_liczniki, self.dzis_dane = {}, {}, None

        top = tk.Frame(page, bg=BG)
        top.pack(fill="x", pady=(8, 12))
        lewa = tk.Frame(top, bg=BG)
        lewa.pack(side="left")
        tk.Label(lewa, text=f"Dzień dobry{', ' + imie if imie else ''}", bg=BG, fg=BLACK, font=f.h1).pack(anchor="w")
        tk.Label(lewa, text=f"{DNI[dzis.weekday()]}, {dzis.day} {MIESIACE[dzis.month - 1]}"
                            + (f"  ·  {', '.join(s.branches())}" if s and s.branches() else ""),
                 bg=BG, fg=MUTED, font=f.body).pack(anchor="w")
        if self.dzis_oferty:
            FlatButton(top, "Nowa oferta", self.dzis_nowa_oferta, "primary", f.btn, 22, 10).pack(side="right")
        FlatButton(top, "Odśwież", self.dzis_odswiez, "ghost", f.body, 14, 9).pack(side="right", padx=8)

        if self.dzis_oferty:
            rzad = tk.Frame(page, bg=BG)
            rzad.pack(fill="x", pady=(0, 12))
            for i, (k, akcja) in enumerate((("oddzwon", self.dzis_historia), ("powiadomienia", self.powiadomienia_okno),
                                            ("niewyslane", lambda: self.dzis_historia("nowa")),
                                            ("przyjete", lambda: self.dzis_historia("przyjeta")))):
                ramka = card(rzad, cursor="hand2")
                ramka.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0 if i == 3 else 6))
                rzad.columnconfigure(i, weight=1, uniform="l")
                n = tk.Label(ramka, text="–", bg=SURFACE, fg=BLACK, font=(f.family, 22, "bold"))
                n.pack(side="left", padx=(16, 10), pady=8)
                t = tk.Label(ramka, text=LICZNIKI[k][2], bg=SURFACE, fg=INK, font=f.body, justify="left", anchor="w")
                t.pack(side="left", fill="x", expand=True)
                for w in (ramka, n, t):
                    w.bind("<Button-1>", lambda e, a=akcja: a())
                self.dzis_liczniki[k] = (ramka, n, t)
            listy = tk.Frame(page, bg=BG)
            listy.pack(fill="x", pady=(0, 12))
            self.dzis_l_oferty = self._dzis_lista(listy, 0, "Oddzwoń dziś")
            self.dzis_l_pow = self._dzis_lista(listy, 1, "Powiadomienia z serwisów")

        # wiersze modułów: wynik marży z paskiem, data aktualizacji marży…
        opisy = {"wyniki": ("Marża w tym miesiącu", "Szczegóły", "wyniki"), "marza": ("Aktualizacja marży", "Aktualizuj", "marza"),
                 "kontrola": ("Kontrola CRM", "Sprawdź zlecenia", "main"), "serwis": ("Serwis QR", "Otwórz", "serwis")}
        for k in [k for k in ("wyniki", "marza", "kontrola", "serwis") if k in kafle and opisy[k][2] in self.pages]:
            tytul, przycisk, zakladka = opisy[k]
            ramka = card(page)
            ramka.pack(fill="x", pady=(0, 10))
            FlatButton(ramka, przycisk, lambda z=zakladka: self.show_tab(z), "ghost", f.body, 14, 6
                       ).pack(side="right", padx=14, pady=10)
            tk.Label(ramka, text=tytul, bg=SURFACE, fg=BLACK, font=f.h2, width=20, anchor="w").pack(side="left", padx=(16, 8), pady=10)
            tresc = tk.Frame(ramka, bg=SURFACE)
            tresc.pack(side="left", fill="x", expand=True)
            self.dzis_wiersze[k] = tresc
            self._dzis_tekst(k, "Wczytuję…" if k != "serwis" else "Historia serwisowa aut i naklejki QR.")
        self.dzis_admin = tk.Label(page, text="", bg=BG, fg=MUTED, font=f.small, anchor="w")
        if s and s.is_admin:
            self.dzis_admin.pack(fill="x")
        self.dzis_ladowanie = False
        self.dzis_job = None
        self.dzis_pow_rysuj()
        self.after(300, self.dzis_odswiez)

    # ---------- elementy ----------
    def _dzis_lista(self, rodzic, kolumna, tytul):
        ramka = card(rodzic)
        ramka.grid(row=0, column=kolumna, sticky="nsew", padx=(0 if kolumna == 0 else 6, 6 if kolumna == 0 else 0))
        rodzic.columnconfigure(kolumna, weight=1, uniform="p")
        tk.Label(ramka, text=tytul, bg=SURFACE, fg=BLACK, font=self.fonts.h2).pack(anchor="w", padx=16, pady=(12, 4))
        srodek = tk.Frame(ramka, bg=SURFACE)
        srodek.pack(fill="both", expand=True, padx=16, pady=(0, 10))
        self._dzis_info(srodek, "Wczytuję…")
        return srodek

    def _dzis_info(self, ramka, tekst, kolor=MUTED):
        for w in ramka.winfo_children():
            w.destroy()
        tk.Label(ramka, text=tekst, bg=SURFACE, fg=kolor, font=self.fonts.body, justify="left", anchor="w",
                 wraplength=480).pack(anchor="w", pady=6)

    def _dzis_pozycja(self, ramka, gora, dol, przycisk, akcja):
        f = self.fonts
        w = tk.Frame(ramka, bg=SURFACE)
        w.pack(fill="x")
        FlatButton(w, przycisk, akcja, "ghost", f.body, 14, 5).pack(side="right", pady=6)
        t = tk.Frame(w, bg=SURFACE)
        t.pack(side="left", fill="x", expand=True, pady=5)
        tk.Label(t, text=skroc(gora, 48), bg=SURFACE, fg=BLACK, font=f.label, anchor="w").pack(fill="x")
        tk.Label(t, text=skroc(dol, 62), bg=SURFACE, fg=MUTED, font=f.small, anchor="w").pack(fill="x")
        tk.Frame(ramka, bg=LINE, height=1).pack(fill="x")

    def _dzis_licz(self, klucz, n):
        if klucz not in self.dzis_liczniki:
            return
        ramka, liczba, opis = self.dzis_liczniki[klucz]
        liczba.config(text="–" if n is None else str(n), fg=MUTED if not n else BLACK)
        opis.config(text=odmiana(n or 0, *LICZNIKI[klucz]))
        ramka.config(highlightbackground=RED if n and klucz in ("oddzwon", "powiadomienia") else LINE)

    def _dzis_tekst(self, klucz, tekst, stan=""):
        ramka = self.dzis_wiersze.get(klucz)
        if ramka is None:
            return
        for w in ramka.winfo_children():
            w.destroy()
        tk.Label(ramka, text=tekst, bg=SURFACE, fg={"uwaga": RED_DARK, "blad": RED_DARK}.get(stan, INK), font=self.fonts.body,
                 justify="left", anchor="w", wraplength=760).pack(anchor="w", pady=8)

    # ---------- akcje ----------
    def dzis_nowa_oferta(self):
        self._dzis_prosba({}, True)

    def dzis_otworz(self, r):
        self._dzis_prosba(r)

    def dzis_historia(self, status="oddzwon"):
        """Historia ofert z filtrem: moje oferty w tym statusie."""
        self._dzis_prosba({"historia": status})

    def _dzis_prosba(self, r, nowa=False):
        import powiadomienia as P
        try:
            P.prosba_zapisz(r, nowa)
        except OSError as e:   # bez prośby i tak otwieramy zakładkę
            self._report(e, "Dziś – otwarcie oferty")
        self.show_tab("oferty")

    # ---------- dane ----------
    def dzis_pow_rysuj(self):
        """Powiadomienia czekające na przyjęcie – wołane po każdym sprawdzeniu (co 30 s) i przy budowie zakładki."""
        if not getattr(self, "dzis_oferty", False):
            return
        import powiadomienia as P
        lista = P.nowe(getattr(self, "pow_lista", None) or [], self.session.email if self.session else "")
        self._dzis_licz("powiadomienia", len(lista))
        if not lista:
            return self._dzis_info(self.dzis_l_pow, "Nic nie czeka na przyjęcie.")
        for w in self.dzis_l_pow.winfo_children():
            w.destroy()
        for p in lista[:LISTA_MAX]:
            nazwa = P.RODZAJE.get(p.get("rodzaj"), ("", ""))[1] + (f", {p['termin']}" if p.get("termin") else "")
            dol = " · ".join(x for x in (p.get("rej"), p.get("klient"), p.get("towar")) if x)
            kto = f"{p.get('nadawca_nazwa') or p.get('nadawca') or ''}, {P.kiedy(p.get('created_at'))}"
            self._dzis_pozycja(self.dzis_l_pow, nazwa, f"{dol} · {kto}" if dol else kto, "Przyjąłem",
                               lambda i=p["id"]: self.pow_przyjmij(i))
        self._dzis_reszta(self.dzis_l_pow, len(lista), self.powiadomienia_okno)

    def _dzis_reszta(self, ramka, n, akcja):
        if n > LISTA_MAX:
            w = tk.Label(ramka, text=f"Pokaż wszystkie ({n})", bg=SURFACE, fg=RED_DARK, font=self.fonts.body, cursor="hand2")
            w.pack(anchor="w", pady=(6, 0))
            w.bind("<Button-1>", lambda e: akcja())

    def dzis_odswiez(self):
        if getattr(self, "dzis_ladowanie", False) or self.session is None or not hasattr(self, "dzis_wiersze"):
            return
        if getattr(self, "current_tab", "dzis") != "dzis":   # inna zakładka – odświeży się przy wejściu
            return
        self.dzis_ladowanie = True
        s, kafle, oferty = self.session, set(self.dzis_wiersze), self.dzis_oferty
        oddzialy = self.wyniki_oddzialy() if "wyniki" in kafle else []

        def work():
            try:
                _work()
            except Exception as e:   # nieoczekiwany błąd – odświeżanie nie może stanąć na zawsze
                bledy.zglos(e, "Dziś")
                try:
                    self.after(0, self._dzis_pokaz, {}, "")
                except Exception:
                    pass

        def _work():
            wynik = {}
            if oferty:
                try:
                    od = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
                    wynik["oferty"] = podziel_oferty(s.call(
                        "GET", f"/rest/v1/oferty?select={POLA_OFERT}&owner=eq.{urllib.parse.quote(s.email.lower())}"
                               f"&or=(status.in.(wyslana,przyjeta),created_at.gte.{od})&order=updated_at.desc&limit=1000") or [])
                except Exception as e:
                    wynik["oferty_blad"] = opis_bledu(e)
            if "kontrola" in kafle:
                try:
                    r = s.call("GET", "/rest/v1/checks?select=created_at,missing,mail_to,branches&order=created_at.desc&limit=1")
                    wynik["kontrola"] = tekst_kontroli((r or [None])[0])
                except Exception as e:
                    wynik["kontrola"] = (opis_bledu(e), "blad")
            if kafle & {"wyniki", "marza"}:
                try:
                    rows = s.call("GET", "/rest/v1/marza_months?select=*&order=year.desc,month.desc") or []
                    if "wyniki" in kafle:
                        wynik["wyniki"] = self._dzis_wyniki(rows, oddzialy)
                    if "marza" in kafle:
                        wynik["marza"] = tekst_marzy(rows)
                except Exception as e:
                    for k in kafle & {"wyniki", "marza"}:
                        wynik[k] = (opis_bledu(e), "blad")
            admin = ""
            if s.is_admin:
                try:
                    from uzytkownicy.zakladka import pracuje_teraz
                    n = sum(1 for u in s.list_users() if pracuje_teraz(u.get("last_active")))
                    admin = f"Pracuje teraz w programie: {n} {odmiana(n, 'osoba', 'osoby', 'osób')}."
                except Exception:
                    admin = ""
            try:
                self.after(0, self._dzis_pokaz, wynik, admin)
            except Exception:   # okno zamknięte
                pass
        threading.Thread(target=work, daemon=True).start()

    @staticmethod
    def _dzis_wyniki(rows, oddzialy) -> list:
        """[(oddział, podsumowanie miesiąca)] – do pasków postępu."""
        from wyniki import dane
        nazwy = dict(dane.ODDZIALY)
        out = []
        for b in oddzialy:
            row = dane.wybierz_miesiac([r for r in rows if r.get("branch") == b])
            if row:
                out.append((nazwy.get(b, b), dane.podsumowanie(row)))
        return out

    def _dzis_paski(self, lista):
        ramka = self.dzis_wiersze.get("wyniki")
        if ramka is None:
            return
        if not lista:
            return self._dzis_tekst("wyniki", "Brak wyników w bazie.")
        for w in ramka.winfo_children():
            w.destroy()
        f = self.fonts
        for nazwa, p in lista:
            w = tk.Frame(ramka, bg=SURFACE)
            w.pack(fill="x", pady=4)
            opis = nazwa if p["biezacy"] else f"{nazwa} ({p['label']})"
            tk.Label(w, text=opis, bg=SURFACE, fg=INK, font=f.body, width=24, anchor="w").pack(side="left")
            pct = p["pct"]
            tk.Label(w, text=f"{pct:.0f}% celu" if pct is not None else "brak celu", bg=SURFACE, fg=BLACK, font=f.label,
                     width=12, anchor="e").pack(side="right")
            cv = tk.Canvas(w, height=10, bg="#E9E9E9", highlightthickness=0)
            cv.pack(side="left", fill="x", expand=True)

            def rysuj(e, cv=cv, pct=pct, p=p):
                cv.delete("all")
                cv.create_rectangle(0, 0, e.width * min(100, max(0, pct or 0)) / 100, e.height, fill=BLACK, outline="")
                if p["biezacy"] and p["plan_dzis"] and p["cel"]:   # kreska = gdzie powinniśmy być dziś
                    x = e.width * p["plan_dzis"] / p["cel"]
                    cv.create_rectangle(x - 1, 0, x + 2, e.height, fill=RED, outline="")
            cv.bind("<Configure>", rysuj)
        if any(p["biezacy"] and p["plan_dzis"] and p["cel"] for _, p in lista):
            tk.Label(ramka, text="Czerwona kreska – plan na dziś", bg=SURFACE, fg=MUTED, font=f.small).pack(anchor="w")

    def _dzis_pokaz(self, wynik, admin):
        self.dzis_ladowanie = False
        o = wynik.get("oferty")
        if o is not None:
            for k in ("oddzwon", "niewyslane", "przyjete"):
                self._dzis_licz(k, len(o[k]))
            if o["oddzwon"]:
                for w in self.dzis_l_oferty.winfo_children():
                    w.destroy()
                for r in o["oddzwon"][:LISTA_MAX]:
                    n = ile_dni(r.get("status_at"))
                    dol = f"wysłana {n} {odmiana(n, 'dzień', 'dni', 'dni')} temu" + (f" · {r['oddzial']}" if r.get("oddzial") else "")
                    self._dzis_pozycja(self.dzis_l_oferty, nazwa_oferty(r), dol, "Otwórz", lambda r=r: self.dzis_otworz(r))
                self._dzis_reszta(self.dzis_l_oferty, len(o["oddzwon"]), self.dzis_historia)
            else:
                self._dzis_info(self.dzis_l_oferty, "Nikt nie czeka na telefon.")
        elif wynik.get("oferty_blad"):
            self._dzis_info(self.dzis_l_oferty, wynik["oferty_blad"], RED_DARK)
        for k in ("wyniki", "marza", "kontrola"):
            if isinstance(wynik.get(k), list):
                self._dzis_paski(wynik[k])
            elif k in wynik:
                self._dzis_tekst(k, *wynik[k])
        if admin:
            self.dzis_admin.config(text=admin)
        if self.dzis_job:
            try:
                self.after_cancel(self.dzis_job)
            except tk.TclError:
                pass
        self.dzis_job = self.after(ODSWIEZ_MS, self.dzis_odswiez)
