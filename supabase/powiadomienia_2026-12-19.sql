-- Powiadomienia przy ofercie (2026-12-19, decyzja właściciela): „Powiadom serwis” w Ofertach.
-- Widzą: osoby z oddziałem powiadomienia i modułem „oferty” (administrator – wszystkie; program filtruje wg kratek).
-- Wysyła: każdy z modułem „oferty” do oddziału, który ma; nadawca = zalogowany (nie do podrobienia).
-- „Przyjąłem”: funkcja powiadomienie_przyjmij – jeden klik zamyka dla wszystkich. Bez usuwania z programu.
create table if not exists public.powiadomienia (
  id          bigint generated always as identity primary key,
  created_at  timestamptz not null default now(),
  oddzial     text not null check (oddzial in ('Latex Wrocław', 'Latex Opole', 'Stangum Opole')),
  rodzaj      text not null check (rodzaj in ('zamowione', 'umowiony', 'uwagi')),
  nadawca     text not null default lower(coalesce(auth.jwt() ->> 'email', '')),
  nadawca_nazwa text not null default '',
  klient      text not null default '' check (length(klient) <= 200),
  telefon     text not null default '' check (length(telefon) <= 40),
  rej         text not null default '' check (length(rej) <= 40),
  towar       text not null default '' check (length(towar) <= 400),
  zamowienie  text not null default '' check (length(zamowienie) <= 60),
  termin      text not null default '' check (length(termin) <= 60),
  zlecenie    text not null default '' check (length(zlecenie) <= 60),
  uwagi       text not null default '' check (length(uwagi) <= 500),
  oid         text not null default '' check (length(oid) <= 60),
  przyjal     text,
  przyjal_nazwa text,
  przyjete_at timestamptz
);
create index if not exists powiadomienia_oddzial_id on public.powiadomienia (oddzial, id desc);

alter table public.powiadomienia enable row level security;

create policy powiadomienia_czytaj on public.powiadomienia for select to authenticated
  using ((select public.has_module('oferty')) and (select public.has_branch(oddzial)));

create policy powiadomienia_dodaj on public.powiadomienia for insert to authenticated
  with check (
    nadawca = lower(coalesce((select auth.jwt()) ->> 'email', ''))
    and (select public.has_module('oferty')) and (select public.has_branch(oddzial))
    and przyjal is null and przyjete_at is null and przyjal_nazwa is null
  );

revoke all on public.powiadomienia from anon, authenticated;
grant select on public.powiadomienia to authenticated;
grant insert (oddzial, rodzaj, nadawca_nazwa, klient, telefon, rej, towar, zamowienie, termin, zlecenie, uwagi, oid)
  on public.powiadomienia to authenticated;

create or replace function public.powiadomienie_przyjmij(p_id bigint)
returns public.powiadomienia
language plpgsql security definer set search_path = '' as $$
declare
  m public.app_users;
  r public.powiadomienia;
begin
  select * into m from public.me();
  if m.email is null then raise exception 'Brak dostępu' using errcode = '42501'; end if;
  select * into r from public.powiadomienia where id = p_id;
  if r.id is null or not public.has_module('oferty') or not public.has_branch(r.oddzial) then
    raise exception 'Brak dostępu do tego powiadomienia' using errcode = '42501';
  end if;
  if r.przyjal is null then
    update public.powiadomienia
       set przyjal = lower(m.email), przyjal_nazwa = coalesce(nullif(m.name, ''), m.email), przyjete_at = now()
     where id = p_id
    returning * into r;
  end if;
  return r;
end $$;
revoke all on function public.powiadomienie_przyjmij(bigint) from public, anon;
grant execute on function public.powiadomienie_przyjmij(bigint) to authenticated;

-- Poprawki po recenzji (2026-12-19): imię nadawcy wpisuje baza (nie do podrobienia), „Przyjąłem” bez wyścigu.
create or replace function public.powiadomienia_nadawca()
returns trigger language plpgsql security definer set search_path = '' as $$
declare m public.app_users;
begin
  select * into m from public.me();
  new.nadawca := lower(coalesce((select auth.jwt()) ->> 'email', new.nadawca));
  new.nadawca_nazwa := left(coalesce(nullif(m.name, ''), new.nadawca), 120);
  return new;
end $$;
revoke all on function public.powiadomienia_nadawca() from public, anon, authenticated;
create trigger powiadomienia_nadawca before insert on public.powiadomienia
  for each row execute function public.powiadomienia_nadawca();
revoke insert on public.powiadomienia from authenticated;
grant insert (oddzial, rodzaj, klient, telefon, rej, towar, zamowienie, termin, zlecenie, uwagi, oid)
  on public.powiadomienia to authenticated;

create or replace function public.powiadomienie_przyjmij(p_id bigint)
returns public.powiadomienia
language plpgsql security definer set search_path = '' as $$
declare
  m public.app_users;
  r public.powiadomienia;
begin
  select * into m from public.me();
  if m.email is null then raise exception 'Brak dostępu' using errcode = '42501'; end if;
  select * into r from public.powiadomienia where id = p_id;
  if r.id is null or not public.has_module('oferty') or not public.has_branch(r.oddzial) then
    raise exception 'Brak dostępu do tego powiadomienia' using errcode = '42501';
  end if;
  update public.powiadomienia
     set przyjal = lower(m.email), przyjal_nazwa = coalesce(nullif(m.name, ''), m.email), przyjete_at = now()
   where id = p_id and przyjal is null
  returning * into r;
  if r.id is null then
    select * into r from public.powiadomienia where id = p_id;   -- ktoś przyjął wcześniej – zostaje jego nazwisko
  end if;
  return r;
end $$;
