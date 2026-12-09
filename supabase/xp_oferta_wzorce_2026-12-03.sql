-- Wyszukiwanie opon po niepełnym rozmiarze („R19”, „*/* R19”, „205/55 R*”) z kopii pliku xPartner:
-- zapytanie filtruje OPONY + jedna kolumna rozmiaru i sortuje po stanie (ilosc desc, limit 5000).
-- Bez pasującego indeksu po starcie (zimna pamięć) przekraczało 8 s → „statement timeout” (2026-12-03 13:23 UTC).
-- Indeksy częściowe (tylko opony) w kolejności stanu: baza czyta od razu właściwe wiersze, bez sortowania na dysku.
create index if not exists xp_oferta_op_sred_ilosc   on public.xp_oferta (sred, ilosc desc)   where ((dane -> 'attrs') ->> 'Asortyment') = 'OPONY';
create index if not exists xp_oferta_op_szer_ilosc   on public.xp_oferta (szer, ilosc desc)   where ((dane -> 'attrs') ->> 'Asortyment') = 'OPONY';
create index if not exists xp_oferta_op_profil_ilosc on public.xp_oferta (profil, ilosc desc) where ((dane -> 'attrs') ->> 'Asortyment') = 'OPONY';
