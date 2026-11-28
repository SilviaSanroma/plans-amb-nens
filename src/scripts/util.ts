// Small helpers shared by the explorer and the map (kept apart so detail pages stay light).

export interface Slim {
  s: string; t: string; st: string | null; en: string | null; ad: boolean;
  v: string | null; m: string | null; c: string | null; la: number | null; lo: number | null;
  gp: "exact" | "municipality" | null; a0: number | null; a1: number | null; f: boolean | null;
  se: "indoor" | "outdoor" | "mixed" | null; k: string; b: string | null; pr: string | null; im: string | null;
  _d?: number; // distance in km, set when "A prop meu" is on
}

export const esc = (s: unknown) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

export function itemHref(base: string, mode: "events" | "places", i: Slim) {
  return `${base}${mode === "events" ? "pla" : "lloc"}/${i.s}/`;
}
