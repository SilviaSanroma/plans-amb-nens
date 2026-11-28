// Build-time access to the pipeline output in public/data/. Run the pipeline first:
//   uv run python -m pipeline.build
import fs from "node:fs";
import path from "node:path";
import { priceLabel } from "./labels";

export interface Item {
  id: string;
  source: string;
  type: "event" | "place";
  title: string;
  description: string | null;
  start: string | null;
  end: string | null;
  all_day: boolean;
  recurrence: string | null;
  venue: string | null;
  address: string | null;
  municipality: string | null;
  ine: string | null;
  comarca: string | null;
  lat: number | null;
  lon: number | null;
  geo_precision: "exact" | "municipality" | null;
  age_min: number | null;
  age_max: number | null;
  price: string | null;
  free: boolean | null;
  setting: "indoor" | "outdoor" | "mixed" | null;
  category: string;
  brand_category: string | null;
  tags: string[];
  url: string | null;
  image: string | null;
  relevance: number;
  relevance_reasons: string[];
  attribution: string;
  also_in: string[];
  last_updated: string | null;
}

export interface SourceInfo {
  key: string;
  name: string;
  publisher: string;
  type: string;
  licence: string;
  licence_url: string;
  dataset_url: string;
  status: "ok" | "error";
  error: string | null;
  fetched: number;
  published: number;
}

export interface Meta {
  built_at: string;
  today: string;
  horizon: string;
  counts: Record<string, number>;
  sources: SourceInfo[];
}

const DATA_DIR = path.resolve("public/data");

function read<T>(file: string): T {
  const p = path.join(DATA_DIR, file);
  if (!fs.existsSync(p)) {
    throw new Error(`${p} not found. Run the pipeline first: uv run python -m pipeline.build`);
  }
  return JSON.parse(fs.readFileSync(p, "utf-8")) as T;
}

let cache: { events: Item[]; places: Item[]; meta: Meta } | null = null;

export function load() {
  cache ??= {
    events: read<Item[]>("events.json"),
    places: read<Item[]>("places.json"),
    meta: read<Meta>("meta.json"),
  };
  // Two records with the same slug would silently overwrite each other's page.
  for (const list of [cache.events, cache.places]) {
    const seen = new Map<string, string>();
    for (const i of list) {
      const s = slugOf(i.id);
      if (seen.has(s)) throw new Error(`slug collision: ${s} (${seen.get(s)} vs ${i.id})`);
      seen.set(s, i.id);
    }
  }
  return cache;
}

/** URL-safe, stable slug from a record id ("bcn-agenda:99400731731" -> "bcn-agenda-99400731731"). */
export function slugOf(id: string): string {
  return id
    .normalize("NFKD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

export function sourceByKey(): Map<string, SourceInfo> {
  return new Map(load().meta.sources.map((s) => [s.key, s]));
}

/** Slim records for client-side filtering (no descriptions, reasons, tags). */
export function slim(i: Item) {
  return {
    s: slugOf(i.id),
    t: i.title,
    st: i.start,
    en: i.end,
    ad: i.all_day,
    v: i.venue,
    m: i.municipality,
    c: i.comarca,
    la: i.lat,
    lo: i.lon,
    gp: i.geo_precision,
    a0: i.age_min,
    a1: i.age_max,
    f: i.free,
    se: i.setting,
    k: i.category,
    b: i.brand_category,
    pr: priceLabel(i.free, i.price),
    im: i.image,
  };
}
export type Slim = ReturnType<typeof slim>;
