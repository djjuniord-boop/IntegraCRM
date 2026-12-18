-- 2026-12-18: dane kontaktowe oddziału Stangum Opole do PDF ofert (ze strony stangum.pl, potwierdzone przez właściciela).
-- Tylko dopisanie klucza w app_config 'oddzialy' (bez usuwania). Dalej zmienia je administrator w Ustawienia → PDF i oddziały.
update public.app_config
   set value = value || jsonb_build_object('Stangum Opole', jsonb_build_object(
         'nazwa', 'STANGUM SERWIS OPOLE', 'adres', 'ul. Wrocławska 139, 45-837 Opole', 'tel', '77 707 06 66',
         'www', 'stangum.pl', 'email', 'opole@stangum.pl'))
 where key = 'oddzialy' and not (value ? 'Stangum Opole');
