-- DEPOZYT: usuwanie pozycji (ukrywanie, nie kasowanie) – z programu i z arkusza Google, z wpisem w historii
-- i możliwością przywrócenia. Zapis jak dotąd tylko funkcją depozyt_zmien (pole 'usunieta', wartość 1/0).
-- Program, telefon i arkusz pomijają pozycje z usunieta is not null.

alter table public.depozyt add column if not exists usunieta timestamptz;
alter table public.depozyt add column if not exists usunieta_kto text;

create or replace function public.depozyt_zmien(p_id bigint, p_pole text, p_wartosc text)
 returns public.depozyt
 language plpgsql
 security definer
 set search_path to ''
as $function$
declare
  k text;
  d public.depozyt;
  s public.depozyt_ustawienia;
  v text := left(trim(coalesce(p_wartosc, '')), 500);
  tak boolean := v in ('1', 'true', 't');
begin
  select coalesce(nullif(u.name, ''), u.email) into k from public.me() u;
  if k is null or not public.has_module('depozyt') then raise exception 'Brak dostępu' using errcode = '42501'; end if;
  select * into d from public.depozyt where id = p_id for update;
  if not found or not public.has_branch(d.branch) then
    raise exception 'Nie znaleziono pozycji' using errcode = 'P0002';
  end if;
  select * into s from public.depozyt_ustawienia where branch = d.branch;
  if p_pole = 'usunieta' then
    if tak = (d.usunieta is not null) then return d; end if;
    update public.depozyt set usunieta = case when tak then now() end,
           usunieta_kto = case when tak then k end where id = p_id returning * into d;
    insert into public.depozyt_historia(depozyt_id, kto, co)
      values (p_id, k, case when tak then 'USUNIĘTO pozycję' else 'przywrócono pozycję' end);
  elsif p_pole = 'przywiezione' then
    if tak = d.przywiezione then return d; end if;
    if not tak and coalesce(s.cofanie_tylko_admin, true) and not public.is_admin() then
      raise exception 'Cofnąć „przywiezione” może tylko administrator' using errcode = '42501';
    end if;
    update public.depozyt set przywiezione = tak, przywiezione_at = case when tak then now() end,
           przywiezione_kto = case when tak then k end where id = p_id returning * into d;
    insert into public.depozyt_historia(depozyt_id, kto, co)
      values (p_id, k, case when tak then 'PRZYWIEZIONE' else 'cofnięto „przywiezione”' end);
  elsif p_pole = 'wyjasnic' then
    if tak = d.wyjasnic then return d; end if;
    update public.depozyt set wyjasnic = tak where id = p_id returning * into d;
    insert into public.depozyt_historia(depozyt_id, kto, co)
      values (p_id, k, case when tak then 'oznaczono „do wyjaśnienia”' else 'zdjęto „do wyjaśnienia”' end);
  elsif p_pole = 'przygotowane' then
    update public.depozyt set przygotowane_at = case when tak then now() end,
           przygotowane_kto = case when tak then k end where id = p_id returning * into d;
    insert into public.depozyt_historia(depozyt_id, kto, co)
      values (p_id, k, case when tak then 'przygotowane do wydania' else 'cofnięto „przygotowane”' end);
  elsif p_pole = 'komentarz' then
    if v = d.komentarz then return d; end if;
    insert into public.depozyt_historia(depozyt_id, kto, co)
      values (p_id, k, 'komentarz: „' || d.komentarz || '” → „' || v || '”');
    update public.depozyt set komentarz = v, komentarz_at = now(), komentarz_kto = k where id = p_id returning * into d;
  elsif p_pole in ('lok', 'nr', 'marka', 'marka2', 'ilosc', 'rodzaj', 'uwagi') then
    if p_pole in ('lok', 'nr', 'marka', 'marka2') then v := upper(v); end if;
    if p_pole = 'nr' then v := regexp_replace(v, '\s', '', 'g'); end if;
    if p_pole = 'nr' and v = '' then raise exception 'Numer nie może być pusty' using errcode = '22023'; end if;
    if v = coalesce(to_jsonb(d) ->> p_pole, '') then return d; end if;
    if p_pole in ('nr', 'lok') and coalesce(s.edycja_tylko_admin, false) and not public.is_admin() then
      raise exception 'Numer i lokalizację zmienia tylko administrator' using errcode = '42501';
    end if;
    insert into public.depozyt_historia(depozyt_id, kto, co)
      select p_id, k, p_pole || ': „' || coalesce(to_jsonb(d) ->> p_pole, '') || '” → „' || v || '”';
    execute format('update public.depozyt set %I = $1 where id = $2 returning *', p_pole) into d using v, p_id;
  else
    raise exception 'Nieznane pole: %', p_pole using errcode = '22023';
  end if;
  return d;
end $function$;

-- sprawdzenie: obie kolumny są
select count(*) filter (where column_name in ('usunieta', 'usunieta_kto')) as kolumny_usuwania
from information_schema.columns where table_schema = 'public' and table_name = 'depozyt';
