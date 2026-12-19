# POWIADOMIENIA przy ofercie

Decyzja właściciela 2026-12-19: zamiast czatu – powiadomienie przypięte do oferty.

- **Wysyłka:** Panel ofert → „🔔 Powiadom serwis” (pod ofertą opon i felg) → okno z rodzajem (✅ zamówione + umówiony,
  📅 umówiony, ℹ️ rezygnacja / uwagi) i danymi z oferty → `okno.Api._powiadom` → tabela `powiadomienia`
  (oddział oferty, nadawca = zalogowany – pilnuje baza). „Kopiuj do WhatsApp” – ten sam tekst do schowka.
- **Odbiór:** program (`zakladka.py`, `PowiadomieniaMixin`): przycisk „🔔 Powiadomienia (n)” w górnym pasku (konta z Ofertami),
  sprawdzanie co 30 s w wątku, dymek Windows (PowerShell, bez dodatkowych bibliotek; zapas: okienko Tk w rogu),
  okno listy z „Przyjąłem” (funkcja bazy `powiadomienie_przyjmij` – jeden klik zamyka dla wszystkich), „Otwórz w Ofertach”
  (plik prośby w katalogu tymczasowym → Panel otwiera Historię ofert z klientem), „Kopiuj tekst”.
- **Kto widzi:** RLS – moduł „oferty” + oddział powiadomienia (administrator – wszystkie; program filtruje wg kratek oddziałów).
- **Baza:** `supabase/powiadomienia_2026-12-19.sql`. Testy: `tests/test_powiadomienia.py`, `tests/test_oferty_js.py` (test_powiadom_serwis).
