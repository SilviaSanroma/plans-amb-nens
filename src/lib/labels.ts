// Labels and Catalan formatters, shared by build-time pages and client scripts.
// Formats follow design-system/README.md ("Formats (Catalan conventions)").

// ---------------------------------------------------------------- brand categories

export type BrandKey = "cultura" | "natura" | "platja" | "esport" | "festes" | "tallers";

/** The 6 Petits Plans categories (design-system/components/bundle.js) + their colour token. */
export const BRAND: Record<BrandKey, { label: string; token: string }> = {
  cultura: { label: "Cultura", token: "lila" },
  natura: { label: "Natura", token: "pi" },
  platja: { label: "Platja i aigua", token: "mar" },
  esport: { label: "Esport", token: "posta" },
  festes: { label: "Festes i fires", token: "sol" },
  tallers: { label: "Tallers i lectura", token: "ametller" },
};
export const BRAND_KEYS = Object.keys(BRAND) as BrandKey[];
/** Records the pipeline couldn't map (see pipeline/rules/brand_categories.yaml). */
export const NO_BRAND = { label: "Altres plans", token: "neutral" };

export function brandOf(key: string | null | undefined) {
  return (key && BRAND[key as BrandKey]) || NO_BRAND;
}
/** CSS modifier for pp-tag / art fills: "cultura" … or "altres" for unmapped records. */
export function brandClass(key: string | null | undefined) {
  return key && key in BRAND ? key : "altres";
}

// ---------------------------------------------------------------- internal categories ("tipus")

export const SUBTYPE: Record<string, string> = {
  teatre: "Teatre", titelles: "Titelles", musica: "Música", dansa: "Dansa", circ: "Circ",
  cinema: "Cinema", contes: "Contes", taller: "Tallers", exposicio: "Exposicions",
  visita: "Visites i rutes", natura: "Natura", esport: "Esport", fira: "Fires", festa: "Festes",
  nadal: "Nadal", altres: "Altres",
  "parc-infantil": "Parc infantil", "pati-obert": "Pati obert", parc: "Parc o jardí",
  platja: "Platja", piscina: "Piscina", museu: "Museu", biblioteca: "Biblioteca",
  "espai-natural": "Espai natural", "equipament-esportiu": "Espai esportiu",
  allotjament: "Alberg", "suport-families": "Suport a famílies",
};
export const subtypeLabel = (c: string) => SUBTYPE[c] ?? c;

// Opt-in place types: hidden unless the user picks them explicitly.
export const OPT_IN_CATEGORIES = ["suport-families"];

export const SETTING: Record<string, string> = {
  indoor: "Interior",
  outdoor: "Exterior",
  mixed: "Interior i exterior",
};

// FilterChip README: the standard age chips are 0–3 / 3–6 / 6–12 anys.
export const AGE_BANDS = [
  { id: "0-3", label: "0–3 anys", min: 0, max: 3 },
  { id: "3-6", label: "3–6 anys", min: 3, max: 6 },
  { id: "6-12", label: "6–12 anys", min: 6, max: 12 },
];

// ---------------------------------------------------------------- ages, prices, times

/**
 * "0–3 anys", "A partir de 6 anys", "Totes les edats".
 * Unlike bundle.js, unknown (both null) returns null: the source didn't say, and
 * "Totes les edats" would be a claim we can't make.
 */
export function ageLabel(min: number | null, max: number | null): string | null {
  if (min == null && max == null) return null;
  if (max == null) return min === 0 ? "Totes les edats" : `A partir de ${min} anys`;
  if ((min ?? 0) === max) return `${max} anys`;
  return `${min ?? 0}–${max} anys`;
}

const eur = (n: number) => `${n.toFixed(2).replace(/\.00$/, "").replace(".", ",")} €`;

/**
 * "Gratuït", "5 €", "3,50 €", "10–12 €", "De pagament", "Cal inscripció", or null.
 * Sources give free-text prices; unlike bundle.js, unknown returns null, never "Gratuït".
 */
export function priceLabel(free: boolean | null, price: string | null): string | null {
  if (free === true) return "Gratuït";
  const text = (price ?? "").replace(/\s+/g, " ").trim();
  const nums = [...text.matchAll(/(\d+(?:[.,]\d{1,2})?)/g)]
    .map((m) => Number(m[1].replace(",", ".")))
    .filter((n) => n > 0 && n < 500);
  if (/^gratu/i.test(text) || (nums.length === 0 && /gratu|lliure/i.test(text) && !/pagament/i.test(text))) return "Gratuït";
  if (nums.length === 1) return eur(nums[0]);
  if (nums.length >= 2) {
    const lo = Math.min(...nums), hi = Math.max(...nums);
    return lo === hi ? eur(lo) : `${eur(lo).replace(" €", "")}–${eur(hi)}`;
  }
  if (/pagament|entrada|taquilla/i.test(text) || free === false) return "De pagament";
  if (/inscrip/i.test(text)) return "Cal inscripció";
  return null;
}

/** "11.30 h", "10 h" (brand book: 24-hour with a point; whole hours without ".00"). */
export function timeLabel(h: number, m: number): string {
  return m ? `${h}.${String(m).padStart(2, "0")} h` : `${h} h`;
}

/**
 * Normalise times inside free-text schedules from sources to the brand format:
 * "12h" -> "12 h", "17:30h" / "17:30 h" / "17:30" -> "17.30 h". Leaves other text alone.
 */
export function normaliseTimes(text: string): string {
  return text
    .replace(/\b([01]?\d|2[0-3])[:.]([0-5]\d)\s*h(?:ores|\.)?\b/gi, (_, h, m) => timeLabel(Number(h), Number(m)))
    .replace(/\b([01]?\d|2[0-3]):([0-5]\d)\b/g, (_, h, m) => timeLabel(Number(h), Number(m)))
    .replace(/\b([01]?\d|2[0-3])\s?h\b(?!\.)/g, (_, h) => `${Number(h)} h`)
    .replace(/(\d) h h\b/g, "$1 h");
}

// ---------------------------------------------------------------- dates (Europe/Madrid)

const WEEKDAYS = ["diumenge", "dilluns", "dimarts", "dimecres", "dijous", "divendres", "dissabte"];
const WEEKDAYS_SHORT = ["dg.", "dl.", "dt.", "dc.", "dj.", "dv.", "ds."];
const MONTHS = ["gener", "febrer", "març", "abril", "maig", "juny", "juliol", "agost", "setembre", "octubre", "novembre", "desembre"];
const MONTHS_SHORT = ["gen.", "febr.", "març", "abr.", "maig", "juny", "jul.", "ag.", "set.", "oct.", "nov.", "des."];
const ISO_DAY = new Intl.DateTimeFormat("en-CA", { year: "numeric", month: "2-digit", day: "2-digit", timeZone: "Europe/Madrid" });

const parts = (day: string) => {
  const [y, m, d] = day.split("-").map(Number);
  return { y, m: m - 1, d, dow: new Date(Date.UTC(y, m - 1, d, 12)).getUTCDay() };
};
/** "de desembre" / "d'abril" */
const ofMonth = (m: number) => (/^[aeiou]/.test(MONTHS[m]) ? `d'${MONTHS[m]}` : `de ${MONTHS[m]}`);

/** Today's date in Madrid as YYYY-MM-DD, regardless of the viewer's time zone. */
export function madridToday(now = new Date()): string {
  return ISO_DAY.format(now);
}

export function addDays(day: string, n: number): string {
  const d = new Date(`${day}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

/** [saturday, sunday] of "this weekend": the current one if today is Sat/Sun. */
export function weekend(today: string): [string, string] {
  const { dow } = parts(today);
  if (dow === 0) return [addDays(today, -1), today];
  const sat = addDays(today, 6 - dow);
  return [sat, addDays(sat, 1)];
}

/** "dissabte 6 de desembre" */
export function dayLabel(day: string): string {
  const p = parts(day);
  return `${WEEKDAYS[p.dow]} ${p.d} ${ofMonth(p.m)}`;
}
/** "ds. 6 des." */
export function shortDayLabel(day: string): string {
  const p = parts(day);
  return `${WEEKDAYS_SHORT[p.dow]} ${p.d} ${MONTHS_SHORT[p.m]}`;
}
/** "6 de desembre" */
const dateNoWeekday = (day: string) => {
  const p = parts(day);
  return `${p.d} ${ofMonth(p.m)}`;
};

/** Time part of a Madrid-local ISO string, or null when the source gave none (00:00). */
function timeOf(iso: string | null, allDay: boolean): { h: number; m: number } | null {
  if (!iso || allDay) return null;
  const [h, m] = iso.slice(11, 16).split(":").map(Number);
  return h === 0 && m === 0 ? null : { h, m };
}

/**
 * When-label for cards and detail pages:
 *   "dissabte 6 de desembre · 11.30 h", "dissabte 6 de desembre · de 17 a 19 h",
 *   "Del 6 al 14 de desembre", "Fins al 22 de desembre" (already running).
 */
export function whenLabel(start: string | null, end: string | null, allDay: boolean, today?: string): string {
  if (!start) return "";
  const sd = start.slice(0, 10);
  const ed = (end ?? start).slice(0, 10);
  if (sd === ed) {
    const a = timeOf(start, allDay), b = timeOf(end, allDay);
    let t = "";
    if (a && b && (b.h > a.h || (b.h === a.h && b.m > a.m))) {
      t = ` · de ${timeLabel(a.h, a.m).replace(" h", "")} a ${timeLabel(b.h, b.m)}`;
    } else if (a) {
      t = ` · ${timeLabel(a.h, a.m)}`;
    }
    return `${dayLabel(sd)}${t}`;
  }
  if (today && sd < today) return `Fins al ${dateNoWeekday(ed)}`;
  const s = parts(sd), e = parts(ed);
  if (s.y === e.y && s.m === e.m) return `Del ${s.d} al ${dateNoWeekday(ed)}`;
  return `Del ${dateNoWeekday(sd)} al ${dateNoWeekday(ed)}`;
}

// ---------------------------------------------------------------- places

// Brand book: places use the comarca with its article ("Blanes · la Selva").
const COMARCA_ARTICLE: Record<string, string> = {
  "alt camp": "l'Alt Camp", "alt emporda": "l'Alt Empordà", "alt penedes": "l'Alt Penedès",
  "alt urgell": "l'Alt Urgell", "alta ribagorca": "l'Alta Ribagorça", anoia: "l'Anoia",
  bages: "el Bages", "baix camp": "el Baix Camp", "baix ebre": "el Baix Ebre",
  "baix emporda": "el Baix Empordà", "baix llobregat": "el Baix Llobregat",
  "baix penedes": "el Baix Penedès", barcelones: "el Barcelonès", bergueda: "el Berguedà",
  cerdanya: "la Cerdanya", "conca de barbera": "la Conca de Barberà", garraf: "el Garraf",
  garrigues: "les Garrigues", garrotxa: "la Garrotxa", girones: "el Gironès",
  llucanes: "el Lluçanès", maresme: "el Maresme", moianes: "el Moianès", montsia: "el Montsià",
  noguera: "la Noguera", osona: "Osona", "pallars jussa": "el Pallars Jussà",
  "pallars sobira": "el Pallars Sobirà", "pla de l'estany": "el Pla de l'Estany",
  "pla d'urgell": "el Pla d'Urgell", priorat: "el Priorat", "ribera d'ebre": "la Ribera d'Ebre",
  ripolles: "el Ripollès", segarra: "la Segarra", segria: "el Segrià", selva: "la Selva",
  solsones: "el Solsonès", tarragones: "el Tarragonès", "terra alta": "la Terra Alta",
  urgell: "l'Urgell", aran: "Aran", "val d'aran": "Aran", "vall d'aran": "Aran",
  "valles occidental": "el Vallès Occidental", "valles oriental": "el Vallès Oriental",
};
const foldKey = (s: string) =>
  s.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/’/g, "'")
    .replace(/^(el|la|les|l')\s*/, "").trim();

export function comarcaLabel(comarca: string | null): string | null {
  if (!comarca) return null;
  return COMARCA_ARTICLE[foldKey(comarca)] ?? comarca;
}

/** "Biblioteca Comarcal · Blanes, la Selva" (EventCard preview) */
export function placeLabel(venue: string | null, municipality: string | null, comarca: string | null): string {
  const where = [municipality, comarcaLabel(comarca)].filter(Boolean).join(", ");
  return [venue && venue !== municipality ? venue : null, where].filter(Boolean).join(" · ");
}
