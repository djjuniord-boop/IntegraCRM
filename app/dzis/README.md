# DZIŚ – ekran startowy

Pierwsza zakładka kont z Ofertami albo z co najmniej dwoma modułami (`pokaz_dzis`). Pokazuje, co jest do zrobienia (układ 2026-12-22):

- **liczniki i „Oddzwoń dziś”** – własne oferty osoby (`oferty`, `podziel_oferty`): wysłane co najmniej 2 dni temu (`do_oddzwonienia`
  z silnika ofert), niewysłane z ostatnich 7 dni, przyjęte – do zamówienia,
- **„Powiadomienia z serwisów”** – z listy modułu `powiadomienia` (odświeżana co 30 s, `dzis_pow_rysuj`), „Przyjąłem” na miejscu,
- **wiersze modułów** – wynik marży z paskiem (czerwona kreska = plan na dziś), data aktualizacji MARŻY.

„Nowa oferta”, „Otwórz” i liczniki przekazują prośbę do okna Ofert plikiem `powiadomienia.PROSBA` (`nowa`, `oid`, `historia`).
Dane wczytuje wątek co 5 minut; do okna wracają przez `self.after`. Testy: `tests/test_dzis.py`, `tests/ui_smoke.py`.
