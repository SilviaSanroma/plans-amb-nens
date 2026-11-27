// Shared by build-time pages and client scripts. All UI text is Catalan.

export const CATEGORY: Record<string, { label: string; icon: string }> = {
  // events
  teatre: { label: "Teatre", icon: "🎭" },
  titelles: { label: "Titelles", icon: "🧸" },
  musica: { label: "Música", icon: "🎵" },
  dansa: { label: "Dansa", icon: "💃" },
  circ: { label: "Circ", icon: "🎪" },
  cinema: { label: "Cinema", icon: "🎬" },
  contes: { label: "Contes", icon: "📖" },
  taller: { label: "Tallers", icon: "✂️" },
  exposicio: { label: "Exposicions", icon: "🖼️" },
  visita: { label: "Visites i rutes", icon: "🧭" },
  natura: { label: "Natura", icon: "🌳" },
  esport: { label: "Esport", icon: "⚽" },
  fira: { label: "Fires", icon: "🎡" },
  festa: { label: "Festes", icon: "🎉" },
  nadal: { label: "Nadal", icon: "🎄" },
  altres: { label: "Altres", icon: "✨" },
  // places
  "parc-infantil": { label: "Parcs infantils", icon: "🛝" },
  "pati-obert": { label: "Patis oberts", icon: "🏫" },
  parc: { label: "Parcs i jardins", icon: "🌳" },
  platja: { label: "Platges", icon: "🏖️" },
  piscina: { label: "Piscines", icon: "🏊" },
  museu: { label: "Museus", icon: "🏛️" },
  biblioteca: { label: "Biblioteques", icon: "📚" },
  "espai-natural": { label: "Espais naturals", icon: "⛰️" },
  "equipament-esportiu": { label: "Esport", icon: "🧗" },
  allotjament: { label: "Albergs", icon: "🛏️" },
  "suport-families": { label: "Suport a famílies", icon: "🤝" },
};

// Opt-in place categories: hidden unless the user picks them explicitly.
export const OPT_IN_CATEGORIES = ["suport-families"];

export const SETTING: Record<string, string> = {
  indoor: "Interior",
  outdoor: "Exterior",
  mixed: "Interior i exterior",
};

export const AGE_BANDS = [
  { id: "0-2", label: "0–2 anys", min: 0, max: 2 },
  { id: "3-5", label: "3–5 anys", min: 3, max: 5 },
  { id: "6-8", label: "6–8 anys", min: 6, max: 8 },
  { id: "9-12", label: "9–12 anys", min: 9, max: 12 },
  { id: "13-17", label: "13–17 anys", min: 13, max: 17 },
];

export function catLabel(c: string) {
  return CATEGORY[c]?.label ?? c;
}
export function catIcon(c: string) {
  return CATEGORY[c]?.icon ?? "✨";
}

export function ageLabel(min: number | null, max: number | null): string | null {
  if (min == null && max == null) return null;
  if (min != null && max != null) return min === max ? `${min} anys` : `${min}–${max} anys`;
  if (min != null) return min === 0 ? "Totes les edats" : `A partir de ${min} anys`;
  return `Fins a ${max} anys`;
}

// ---------------------------------------------------------------- dates (Europe/Madrid)

const DAY_FMT = new Intl.DateTimeFormat("ca", { weekday: "long", day: "numeric", month: "long", timeZone: "Europe/Madrid" });
const SHORT_FMT = new Intl.DateTimeFormat("ca", { weekday: "short", day: "numeric", month: "short", timeZone: "Europe/Madrid" });
const ISO_DAY = new Intl.DateTimeFormat("en-CA", { year: "numeric", month: "2-digit", day: "2-digit", timeZone: "Europe/Madrid" });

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
  const dow = new Date(`${today}T12:00:00Z`).getUTCDay(); // 0 = Sunday
  if (dow === 0) return [addDays(today, -1), today];
  const sat = addDays(today, 6 - dow);
  return [sat, addDays(sat, 1)];
}

/** "dissabte, 28 de novembre" */
export function dayLabel(day: string): string {
  return DAY_FMT.format(new Date(`${day}T12:00:00Z`));
}

function time(iso: string): string {
  return iso.slice(11, 16).replace(/^0/, "");
}

/** Compact when-label for cards and detail pages. Times are already Madrid-local in the ISO string. */
export function whenLabel(start: string | null, end: string | null, allDay: boolean, today?: string): string {
  if (!start) return "";
  const sd = start.slice(0, 10);
  const ed = (end ?? start).slice(0, 10);
  const short = (d: string) => SHORT_FMT.format(new Date(`${d}T12:00:00Z`));
  // Midnight means "no time given" in several sources (the time is in the schedule text).
  const t = allDay || start.slice(11, 16) === "00:00" ? "" : ` · ${time(start)} h`;
  if (sd === ed) return `${short(sd)}${t}`;
  if (today && sd < today) return `Fins al ${short(ed)}`;
  return `Del ${short(sd)} al ${short(ed)}`;
}
