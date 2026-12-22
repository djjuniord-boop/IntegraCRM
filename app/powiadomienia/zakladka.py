"""POWIADOMIENIA: przycisk w górnym pasku, sprawdzanie w tle co 30 s, dymek Windows i okno z listą („Przyjąłem”)."""
import threading
import tkinter as tk

import powiadomienia as P
from ui import BG, BLACK, FlatButton, INK, LINE, MUTED, RED, SURFACE, esc_zamyka, set_icon

ZIELONY = "#0F6E56"


class PowiadomieniaMixin:
    def powiadomienia_przycisk(self, head):
        """Wywołuje _build: przycisk tylko dla kont z Ofertami (powiadomienia dotyczą ofert)."""
        self.pow_lista, self._pow_max, self._pow_start, self._pow_okno = [], 0, True, None
        if not self.session or not self.session.can("oferty"):
            self.pow_btn = None
            return
        self.pow_btn = FlatButton(head, "🔔  Powiadomienia", self.powiadomienia_okno, "pasek", self.fonts.body, 14, 7)
        self.pow_btn.pack(side="right", padx=(0, 4))

    def powiadomienia_start(self):
        if getattr(self, "pow_btn", None) is None:
            return
        self._pow_sprawdz()

    def _pow_sprawdz(self):
        sess, odd = self.session, self.session.branches()

        def praca():
            try:
                lista = P.pobierz(sess, odd)
            except Exception:
                lista = None   # bez sieci – spróbujemy za chwilę, bez komunikatu
            self.after(0, self._pow_po, lista)
        threading.Thread(target=praca, daemon=True).start()
        self.after(P.CO_ILE_MS, self._pow_sprawdz)

    def _pow_sprawdz_teraz(self):
        """Jednorazowe odświeżenie (po „Przyjąłem”) – bez dokładania kolejnego cyklu co 30 s."""
        sess, odd = self.session, self.session.branches()

        def praca():
            try:
                lista = P.pobierz(sess, odd)
            except Exception:
                lista = None
            self.after(0, self._pow_po, lista)
        threading.Thread(target=praca, daemon=True).start()

    def _pow_po(self, lista):
        if lista is None:
            return
        self.pow_lista = lista
        ja = self.session.email
        do_przyjecia = P.nowe(lista, ja)
        n = len(do_przyjecia)
        self.pow_btn.config(text=f"🔔  Powiadomienia ({n})" if n else "🔔  Powiadomienia")
        self.pow_btn.kolory("primary" if n else "pasek")   # czerwony, gdy coś czeka na przyjęcie
        if hasattr(self, "dzis_pow_rysuj"):
            self.dzis_pow_rysuj()
        maks = max([p["id"] for p in lista] or [0])
        if self._pow_start:
            if n:
                self._pow_dymek("Panel Latex Serwis", f"Masz {P.ile(n)} – kliknij „🔔 Powiadomienia”.")
        else:
            swieze = [p for p in do_przyjecia if p["id"] > self._pow_max]
            for p in sorted(swieze, key=lambda x: x["id"])[-3:]:
                self._pow_dymek(f"{p.get('nadawca_nazwa') or p.get('nadawca')}: {P.RODZAJE.get(p['rodzaj'], ('', ''))[1]}",
                                P.tekst(p).split("\n", 1)[0])
            if swieze:
                try:
                    self.bell()
                except tk.TclError:
                    pass
        self._pow_start, self._pow_max = False, max(self._pow_max, maks)
        if self._pow_okno is not None and self._pow_okno.winfo_exists():
            self._pow_okno.rysuj()

    def _pow_dymek(self, t1, t2):
        """Dymek Windows w tle; gdy się nie da (inny system, zablokowane) – małe okienko w rogu ekranu."""
        def praca():
            if not P.dymek_windows(t1, t2):
                self.after(0, self._pow_okienko, t1, t2)
        threading.Thread(target=praca, daemon=True).start()

    def _pow_okienko(self, t1, t2):
        w = tk.Toplevel(self)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        w.configure(bg=SURFACE, highlightthickness=1, highlightbackground=ZIELONY)
        tk.Label(w, text=t1, bg=SURFACE, fg=INK, font=self.fonts.label, anchor="w").pack(fill="x", padx=12, pady=(8, 0))
        tk.Label(w, text=t2, bg=SURFACE, fg=MUTED, font=self.fonts.small, anchor="w", wraplength=340,
                 justify="left").pack(fill="x", padx=12, pady=(0, 8))
        w.update_idletasks()
        self._pow_okienka = [o for o in getattr(self, "_pow_okienka", []) if o.winfo_exists()] + [w]
        x = w.winfo_screenwidth() - w.winfo_reqwidth() - 24
        y = w.winfo_screenheight() - w.winfo_reqheight() - 70 - (len(self._pow_okienka) - 1) * (w.winfo_reqheight() + 8)
        w.geometry(f"+{x}+{y}")
        w.bind("<Button-1>", lambda e: (w.destroy(), self.powiadomienia_okno()))
        w.after(10000, lambda: w.winfo_exists() and w.destroy())

    def pow_przyjmij(self, pid, okno=None):
        """„Przyjąłem” – z okna Powiadomień i z ekranu Dziś."""
        sess = self.session

        def praca():
            try:
                P.przyjmij(sess, pid)
                err = None
            except Exception as e:
                err = str(e)
            self.after(0, po, err)

        def po(err):
            if err:
                from tkinter import messagebox
                messagebox.showerror("Powiadomienia", f"Nie udało się zapisać: {err}",
                                     parent=okno if okno is not None and okno.winfo_exists() else self)
            self._pow_sprawdz_teraz()
        threading.Thread(target=praca, daemon=True).start()

    def powiadomienia_okno(self):
        if self._pow_okno is not None and self._pow_okno.winfo_exists():
            self._pow_okno.lift()
            return
        self._pow_okno = PowiadomieniaOkno(self)


class PowiadomieniaOkno(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Powiadomienia z ofert")
        set_icon(self)
        esc_zamyka(self)
        self.configure(bg=BG)
        self.geometry("820x560")
        f = app.fonts
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x", padx=16, pady=(12, 4))
        tk.Label(top, text="Powiadomienia z ofert", bg=BG, fg=BLACK, font=f.h2).pack(side="left")
        self.v_wszystkie = tk.BooleanVar(value=False)
        tk.Checkbutton(top, text="pokaż też przyjęte", variable=self.v_wszystkie, command=self.rysuj, bg=BG,
                       activebackground=BG, font=f.small).pack(side="right")
        tk.Label(self, text=f"Oddziały: {', '.join(app.session.branches())} · ostatnie {P.DNI} dni · nowe sprawdzane co 30 s",
                 bg=BG, fg=MUTED, font=f.small, anchor="w").pack(fill="x", padx=16)
        ramka = tk.Frame(self, bg=BG)
        ramka.pack(fill="both", expand=True, padx=16, pady=8)
        self.cv = tk.Canvas(ramka, bg=BG, highlightthickness=0)
        sb = tk.Scrollbar(ramka, orient="vertical", command=self.cv.yview)
        self.cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.cv.pack(side="left", fill="both", expand=True)
        self.body = tk.Frame(self.cv, bg=BG)
        self._win = self.cv.create_window(0, 0, window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda e: self.cv.configure(scrollregion=self.cv.bbox("all")))
        self.cv.bind("<Configure>", lambda e: self.cv.itemconfigure(self._win, width=e.width))
        self.bind("<MouseWheel>", lambda e: self.cv.yview_scroll(int(-e.delta / 120), "units"))   # tylko w tym oknie
        self.rysuj()

    def rysuj(self):
        for w in self.body.winfo_children():
            w.destroy()
        f, ja = self.app.fonts, self.app.session.email
        lista = self.app.pow_lista if self.v_wszystkie.get() else P.nowe(self.app.pow_lista, ja) + [
            p for p in self.app.pow_lista if not p.get("przyjal") and (p.get("nadawca") or "").lower() == (ja or "").lower()]
        if not lista:
            tk.Label(self.body, text="Brak nowych powiadomień. 👍", bg=BG, fg=MUTED, font=f.body).pack(anchor="w", pady=20)
            return
        for p in sorted(lista, key=lambda x: -x["id"]):
            moje = (p.get("nadawca") or "").lower() == (ja or "").lower()
            k = tk.Frame(self.body, bg=SURFACE, highlightthickness=1,
                         highlightbackground=LINE if p.get("przyjal") else ZIELONY)
            k.pack(fill="x", pady=4)
            lewa = tk.Frame(k, bg=SURFACE)
            lewa.pack(side="left", fill="both", expand=True, padx=12, pady=8)
            wiersze = P.tekst(p).split("\n")
            tk.Label(lewa, text=wiersze[0], bg=SURFACE, fg=INK, font=f.label, anchor="w", justify="left",
                     wraplength=520).pack(fill="x")
            if len(wiersze) > 1:
                tk.Label(lewa, text="\n".join(wiersze[1:]), bg=SURFACE, fg=INK, font=f.small, anchor="w",
                         justify="left", wraplength=520).pack(fill="x")
            stan = (f"przyjął: {p.get('przyjal_nazwa') or p.get('przyjal')} ({P.kiedy(p.get('przyjete_at'))})"
                    if p.get("przyjal") else ("czeka na serwis" if moje else "do przyjęcia"))
            tk.Label(lewa, text=f"{p.get('nadawca_nazwa') or p.get('nadawca')} · {P.kiedy(p.get('created_at'))} · {stan}",
                     bg=SURFACE, fg=ZIELONY if p.get("przyjal") else MUTED, font=f.small, anchor="w").pack(fill="x", pady=(2, 0))
            prawa = tk.Frame(k, bg=SURFACE)
            prawa.pack(side="right", padx=10, pady=8)
            if not p.get("przyjal") and not moje:
                FlatButton(prawa, "Przyjąłem", lambda i=p["id"]: self.przyjmij(i), "primary", f.small, 12, 5).pack(fill="x")
            if (p.get("rej") or p.get("klient") or p.get("oid")) and self.app.session.can("oferty"):
                FlatButton(prawa, "Otwórz w Ofertach", lambda q=p: self.otworz(q), "ghost", f.small, 12, 5).pack(fill="x", pady=(4, 0))
            FlatButton(prawa, "Kopiuj tekst", lambda q=p: self.kopiuj(q), "ghost", f.small, 12, 5).pack(fill="x", pady=(4, 0))

    def przyjmij(self, pid):
        self.app.pow_przyjmij(pid, self)

    def otworz(self, p):
        try:
            P.prosba_zapisz(p)
        except OSError:
            pass
        if "oferty" in self.app.pages:
            self.app.show_tab("oferty")

    def kopiuj(self, p):
        self.clipboard_clear()
        self.clipboard_append(P.tekst(p))

