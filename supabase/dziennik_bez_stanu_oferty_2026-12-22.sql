-- Dziennik zmian bez wpisów o samoczynnym odświeżaniu kopii xPartner (app_config, klucz „xp_oferta_stan”) – to większość
-- wpisów i zasłaniały błędy oraz prawdziwe zmiany (2026-12-22). Nic nie usuwa; dotychczasowe wpisy zostają.
-- Uruchomić razem z wydaniem 1.2.65. Zmienia bieżącą definicję wyzwalacza o jeden warunek (reszta bez zmian).
do $migr$
declare d text; n text;
begin
  select pg_get_functiondef('public.audit_trg()'::regprocedure) into d;
  if d like '%xp_oferta_stan%' then return; end if;
  n := regexp_replace(d, E'\nbegin(\r?)\n', E'\nbegin\\1\n  if tg_table_name = ''app_config'' and rec ->> ''key'' = ''xp_oferta_stan'' then return null; end if;\\1\n');
  if n = d then raise exception 'Nie znaleziono miejsca do zmiany w audit_trg'; end if;
  execute n;
end $migr$;
