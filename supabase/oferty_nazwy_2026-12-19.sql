-- Historia ofert: imię i nazwisko autora oferty zamiast e-maila (2026-12-19).
-- app_users widzi tylko własny wiersz (poza administratorem), więc pracownik widział u kolegów sam e-mail.
-- Funkcja zwraca tylko e-mail i imię osób, które mają wspólny oddział z pytającym (administrator – wszystkich).
create or replace function public.oferty_nazwy()
returns table(email text, name text)
language sql stable security definer set search_path = '' as $$
  select u.email, coalesce(u.name, '')
  from public.app_users u, public.me() m
  where m.email is not null
    and (m.role = 'admin' or lower(u.email) = lower(m.email) or u.branches && m.branches);
$$;
revoke all on function public.oferty_nazwy() from public, anon;
grant execute on function public.oferty_nazwy() to authenticated;
