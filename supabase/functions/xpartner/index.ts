// IntegraCRM – pośrednik API xPartner. Hasło B2B nie trafia do komputerów: funkcja czyta je z Vault
// (service_role) i sama wywołuje xPartner. Uprawnienia sprawdza baza tokenem użytkownika:
//   katalog (productsList, getProduct)                       – moduł „oferty”
//   zamówienia i faktury (getOpenOrders, getOrder, getInvoices, getInvoice) – „zamowienia” albo „zamawianie”
//   adresy dostawy i zamówienie (getDeliveryData, order)     – „zamawianie”
// (has_module zwraca true dla administratora). Zamówienie zapisuje się w Dzienniku zmian po stronie serwera.
// Znane ograniczenie: faktury i zamówienia innych oddziałów filtruje jeszcze program (zamowienia.py) – serwer
// sprawdza tylko moduł; przeniesienie tego filtra na serwer – w kolejnym etapie.
// Konta oddziałów (2026-12-18): z polem „oddzial” funkcja bierze konto API tego oddziału osoby (oferty_konta_oddz),
// po sprawdzeniu, że osoba ma ten oddział. Bez konta oddziału: odczyty – konto podstawowe osoby (oferty_konta);
// zamówienie i adresy dostawy – tylko konto oddziału (wyjątek: osoba z jednym oddziałem = ten oddział).
// Wejście: POST {m, params?: {klucz: wartość}, body?: "XML zamówienia", oddzial?: "Latex Wrocław"}. Wyjście: surowa odpowiedź XML xPartner
// albo JSON {error} (4xx/5xx).
import { createClient } from "npm:@supabase/supabase-js@2.45.4";

const URL = Deno.env.get("SUPABASE_URL")!;
const ANON = Deno.env.get("SUPABASE_ANON_KEY")!;
const SERVICE = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const API = "https://xpartner.net.pl/index.php";
const json = (b: unknown, s = 200) =>
  new Response(JSON.stringify(b), { status: s, headers: { "Content-Type": "application/json; charset=utf-8" } });

const METODY: Record<string, string[][]> = {   // każda grupa: wystarczy jeden moduł z listy; wszystkie grupy wymagane
  productsList: [["oferty"]],
  getProduct: [["oferty"]],
  getOpenOrders: [["oferty"], ["zamowienia", "zamawianie"]],
  getOrder: [["oferty"], ["zamowienia", "zamawianie"]],
  getInvoices: [["oferty"], ["zamowienia", "zamawianie"]],
  getInvoice: [["oferty"], ["zamowienia", "zamawianie"]],
  getDeliveryData: [["oferty"], ["zamawianie"]],
  order: [["oferty"], ["zamawianie"]],
};
const KLUCZ = /^[A-Za-z][A-Za-z0-9_]{0,40}$/;
const ODDZIALY = new Set(["Latex Wrocław", "Latex Opole", "Stangum Opole"]);

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "Tylko POST" }, 405);
  const auth = req.headers.get("Authorization") ?? "";
  const asUser = createClient(URL, ANON, { global: { headers: { Authorization: auth } } });
  const { data: who } = await asUser.rpc("me");
  const email = String((who as { email?: string } | null)?.email ?? "").toLowerCase();
  const galezie = (((Array.isArray(who) ? who[0] : who) as { branches?: string[] } | null)?.branches ?? []) as string[];
  if (!email) return json({ error: "Brak dostępu – zaloguj się w programie" }, 401);

  let b: Record<string, unknown>;
  try { b = await req.json(); } catch { return json({ error: "Nieprawidłowe dane" }, 400); }
  const m = String(b.m ?? "");
  if (!Object.hasOwn(METODY, m)) return json({ error: "Niedozwolona operacja xPartner" }, 400);
  const grupy = METODY[m];
  for (const grupa of grupy) {
    let ok = false;
    for (const mod of grupa) {
      const { data } = await asUser.rpc("has_module", { m: mod });
      if (data === true) { ok = true; break; }
    }
    if (!ok) return json({ error: m === "order" || m === "getDeliveryData"
      ? "Brak uprawnienia do zamawiania w xPartner – poproś administratora."
      : "Brak dostępu do tej części xPartner – poproś administratora." }, 403);
  }

  const q = new URLSearchParams();
  const params = (b.params && typeof b.params === "object") ? b.params as Record<string, unknown> : {};
  for (const [k, v] of Object.entries(params)) {
    if (!KLUCZ.test(k) || ["a", "m", "login", "pass"].includes(k)) return json({ error: "Nieprawidłowy parametr" }, 400);
    if (v === null || v === undefined || v === "") continue;
    q.set(k, String(v).slice(0, 200));
  }
  const xml = m === "order" ? String(b.body ?? "") : "";
  if (m === "order" && (!xml || xml.length > 200_000)) return json({ error: "Nieprawidłowe zamówienie" }, 400);

  const oddz = typeof b.oddzial === "string" ? b.oddzial.slice(0, 60) : "";
  if (oddz && !ODDZIALY.has(oddz)) return json({ error: "Nieznany oddział" }, 400);
  if (oddz) {
    const { data: ma } = await asUser.rpc("has_branch", { b: oddz });
    if (ma !== true) return json({ error: `Brak dostępu do oddziału ${oddz} – poproś administratora.` }, 403);
  }
  const zam = m === "order" || m === "getDeliveryData";
  const admin = createClient(URL, SERVICE, { auth: { persistSession: false } });
  type Konto = { login?: string; haslo?: string } | null;
  let k: Konto = null, zrodlo = "osoba";
  if (oddz) {
    const { data: ko, error: e0 } = await admin.rpc("xpartner_dane_oddz", { p_email: email, p_oddzial: oddz });
    if (e0) return json({ error: "Nie udało się odczytać konta xPartner oddziału z bazy." }, 500);
    const ka = (Array.isArray(ko) ? ko[0] : ko) as Konto;
    if (ka?.login && ka?.haslo) { k = ka; zrodlo = "oddzial"; }
  }
  if (!k) {
    const jedenTen = galezie.length === 1 && (!oddz || galezie[0] === oddz);
    if (zam && !jedenTen) {   // zamówienie nigdy z „cudzego” konta (decyzja właściciela 2026-12-18)
      return json({ error: oddz
        ? `Oddział ${oddz} nie ma jeszcze konta xPartner – zamawianie wstrzymane. Administrator wpisuje je w UŻYTKOWNICY → konto osoby → xPartner – konta oddziałów.`
        : "Wybierz oddział zamówienia (zaktualizuj program, jeśli nie ma takiego wyboru)." }, 400);
    }
    const { data: konto, error: e1 } = await admin.rpc("xpartner_dane", { p_email: email });
    k = (Array.isArray(konto) ? konto[0] : konto) as Konto;
    if (e1) return json({ error: "Nie udało się odczytać konta xPartner z bazy." }, 500);
  }
  if (!k?.login || !k?.haslo) {
    return json({ error: "Twoje konto nie ma jeszcze loginu API xPartner – poproś administratora (UŻYTKOWNICY → konto → xPartner)." }, 400);
  }
  const url = `${API}?${new URLSearchParams({ a: "b2b_xmlApi", login: k.login, pass: k.haslo, m })}&${q}`;

  const ctl = new AbortController();
  const stop = setTimeout(() => ctl.abort(), m === "order" ? 70_000 : 45_000);
  let odp: Response;
  let dane: Uint8Array;
  try {   // limit czasu obejmuje też odczyt treści odpowiedzi
    odp = await fetch(url, m === "order"
      ? { method: "POST", body: xml, headers: { "Content-Type": "application/xml", "User-Agent": "PanelLatexSerwis-Oferty" }, signal: ctl.signal }
      : { headers: { "User-Agent": "PanelLatexSerwis-Oferty" }, signal: ctl.signal });
    dane = new Uint8Array(await odp.arrayBuffer());
  } catch (e) {
    if (m === "order") await dziennik(admin, email, "brak odpowiedzi – sprawdzić w xPartner", { blad: (e as Error).name, oddzial: oddz, konto: zrodlo, ...zXml(xml, b) });
    return json({ error: `Brak połączenia z xPartner (${(e as Error).name})` }, 502);
  } finally {
    clearTimeout(stop);
  }
  if (m === "order") {
    const txt = new TextDecoder().decode(dane);
    const nr = [...txt.matchAll(/<order(?:XP|Xp|No)>([^<]{1,40})</g)].map((x) => x[1]);
    await dziennik(admin, email, nr.length ? nr.join(", ") : "bez numeru", { oddzial: oddz, konto: zrodlo, ...zXml(xml, b), http: odp.status, numery: nr });
  }
  return new Response(dane, { status: 200, headers: { "Content-Type": "application/xml; charset=utf-8", "X-Xpartner-Status": String(odp.status),
    "X-Xpartner-Konto": zrodlo, "Access-Control-Expose-Headers": "X-Xpartner-Status, X-Xpartner-Konto" } });
});

// Szczegóły zamówienia do Dziennika – z wysłanego XML (nie da się ich podrobić); od programu tylko opis adresu.
function zXml(xml: string, b: Record<string, unknown>): Record<string, unknown> {
  const pole = (t: string) => (xml.match(new RegExp(`<${t}>([^<]{0,100})</${t}>`)) ?? [])[1] ?? "";
  const pozycje = [...xml.matchAll(/<product>\s*<productId>(\d{1,12})<\/productId>\s*<quantity>(\d{1,5})<\/quantity>/g)]
    .slice(0, 50).map((x) => ({ id: Number(x[1]), ilosc: Number(x[2]) }));
  const d = (b.dziennik && typeof b.dziennik === "object") ? b.dziennik as Record<string, unknown> : {};
  return { pozycje, numer_wlasny: pole("extOrderNumber"), opis_faktury: pole("extInvoiceDescription"),
           dostawa_wg_programu: String(d.dostawa ?? "").slice(0, 200), oferta: String(d.oferta ?? "").slice(0, 40) };
}

async function dziennik(admin: ReturnType<typeof createClient>, email: string, label: string, detail: Record<string, unknown>) {
  try {
    await admin.from("audit_log").insert({ email, action: "zamówienie", entity: "xPartner (serwer)", label: label.slice(0, 200), detail });
  } catch { /* dziennik nie zatrzymuje zamówienia */ }
}
