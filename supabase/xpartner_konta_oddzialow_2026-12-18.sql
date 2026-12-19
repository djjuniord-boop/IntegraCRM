-- 2026-12-18 (wydanie 3): konto API xPartner osobno dla każdego oddziału osoby (decyzja właściciela:
-- „każdy serwis ma osobne konto, które admin wpisuje w ustawieniach danego użytkownika”).
-- Stare konto osoby (oferty_konta) zostaje jako konto podstawowe: odczyty (oferta, ceny) używają go, gdy oddział
-- nie ma swojego konta; ZAMÓWIENIE i adresy dostawy – tylko z konta oddziału (wyjątek: osoba z jednym oddziałem).
-- Hasła wyłącznie w sejfie (Vault); login i hasło czyta tylko funkcja serwera „xpartner” (service_role).
-- Bez drop/delete.

create table if not exists public.oferty_konta_oddz (
  email       text not null,
  oddzial     text not null check (oddzial in ('Latex Wrocław', 'Latex Opole', 'Stangum Opole')),
  xp_login    text not null default '',
  xp_haslo_id uuid,
  updated_at  timestamptz not null default now(),
  updated_by  text,
  primary key (email, oddzial)
);
alter table public.oferty_konta_oddz enable row level security;
revoke all on public.oferty_konta_oddz from anon, authenticated;
grant select on public.oferty_konta_oddz to authenticated;
create policy oferty_konta_oddz_read on public.oferty_konta_oddz for select to authenticated
  using (lower(email) = lower((select u.email from public.me() u)) or (select public.is_admin()));

-- administrator: zapis loginu i (opcjonalnie) hasła konta oddziału; puste hasło = bez zmiany
create or replace function public.oferty_admin_set_konto_oddz(p_email text, p_oddzial text, p_login text, p_haslo text)
returns void language plpgsql security definer set search_path to '' as $$
declare e text := lower(trim(p_email)); sid uuid;
begin
  if not public.is_admin() then raise exception 'Tylko administrator' using errcode = '42501'; end if;
  if p_oddzial not in ('Latex Wrocław', 'Latex Opole', 'Stangum Opole') then raise exception 'Nieznany oddział'; end if;
  insert into public.oferty_konta_oddz(email, oddzial, xp_login, updated_by)
  values (e, p_oddzial, coalesce(trim(p_login), ''), (select u.email from public.me() u))
  on conflict (email, oddzial) do update set xp_login = excluded.xp_login, updated_at = now(), updated_by = excluded.updated_by;
  if coalesce(p_haslo, '') <> '' then
    select k.xp_haslo_id into sid from public.oferty_konta_oddz k where k.email = e and k.oddzial = p_oddzial;
    if sid is not null and exists (select 1 from vault.secrets s where s.id = sid) then
      perform vault.update_secret(sid, p_haslo);
    else
      sid := vault.create_secret(p_haslo, 'oferty_xp_' || e || '_' || p_oddzial || '_' || gen_random_uuid(), 'Hasło API xPartner – ' || e || ' – ' || p_oddzial);
    end if;
    update public.oferty_konta_oddz set xp_haslo_id = sid where email = e and oddzial = p_oddzial;
  end if;
end $$;
revoke all on function public.oferty_admin_set_konto_oddz(text, text, text, text) from public, anon;
grant execute on function public.oferty_admin_set_konto_oddz(text, text, text, text) to authenticated;

-- administrator: które oddziały osoby mają login i hasło (bez ujawniania hasła)
create or replace function public.oferty_konta_oddz_stan(p_email text)
returns table(oddzial text, login text, ma_haslo boolean) language sql stable security definer set search_path to '' as $$
  select k.oddzial, k.xp_login, k.xp_haslo_id is not null
    from public.oferty_konta_oddz k
   where public.is_admin() and lower(k.email) = lower(trim(p_email));
$$;
revoke all on function public.oferty_konta_oddz_stan(text) from public, anon;
grant execute on function public.oferty_konta_oddz_stan(text) to authenticated;

-- serwer (funkcja „xpartner”, service_role): login i hasło konta oddziału; pusto = oddział nie ma konta
create or replace function public.xpartner_dane_oddz(p_email text, p_oddzial text)
returns table(login text, haslo text) language sql stable security definer set search_path to '' as $$
  select k.xp_login, coalesce((select d.decrypted_secret from vault.decrypted_secrets d where d.id = k.xp_haslo_id), '')
    from public.oferty_konta_oddz k
   where lower(k.email) = lower(trim(p_email)) and k.oddzial = p_oddzial and k.xp_login <> '';
$$;
revoke all on function public.xpartner_dane_oddz(text, text) from public, anon, authenticated;
grant execute on function public.xpartner_dane_oddz(text, text) to service_role;
