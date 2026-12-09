-- 2026-12-09 (1.2.48): zdjęcia opon w tej samej tabeli i schowku co felgi (klucz = indeks xPartner).
-- Czytać mogą osoby z modułem „felgi” albo „oferty” (PDF ofert opon); zapisuje dalej tylko administrator.
-- Bez drop – tylko zmiana warunku istniejących zasad.
alter policy xp_felgi_foto_czyt on public.xp_felgi_foto
  using ((select public.has_module('felgi')) or (select public.has_module('oferty')));
alter policy felgi_foto_czyt on storage.objects
  using (bucket_id = 'felgi-foto' and ((select public.has_module('felgi')) or (select public.has_module('oferty'))));
