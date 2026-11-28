# Esquema comú — proposta

Every adapter emits records in this shape. Your requested fields are kept as-is; the fields
marked **(+)** are additions, with the reason given.

```jsonc
{
  "id": "agendacat:20250704009",      // "<source>:<native id>", stable across runs
  "source": "agendacat",              // adapter key, see sources registry
  "type": "event",                    // "event" | "place"
  "title": "La cuina de Rossini",
  "description": "Text pla, sense HTML, ≤ 600 caràcters",
  "start": "2026-02-28T18:00:00+01:00",  // ISO 8601, Europe/Madrid; null for places
  "end":   "2026-02-28T19:30:00+01:00",
  "all_day": false,                   // (+) many sources have dates without times
  "recurrence": null,                 // free text from source ("Dissabtes 11 h") or null
  "venue": "Gran Teatre del Liceu",   // (+) place name ≠ address, shown on cards
  "address": "La Rambla, 51-59",
  "municipality": "Barcelona",
  "ine": "08019",                     // (+) 5-digit INE code: join key for geocoding/comarca
  "comarca": "Barcelonès",
  "lat": 41.3806, "lon": 2.1735,
  "geo_precision": "exact",           // (+) "exact" | "municipality" (centroid fallback) | null
  "age_min": 6, "age_max": null,      // null = unknown/open
  "price": "15 €",                    // raw text, as the source says it
  "free": false,                      // true | false | null (unknown)
  "setting": "indoor",                // "indoor" | "outdoor" | "mixed" | null  (your indoor/outdoor)
  "category": "teatre",               // one main category from a fixed list (below)
  "brand_category": "cultura",        // (+) Petits Plans colour category, or null (see below)
  "tags": ["nadal", "música"],        // (+) secondary tags for filtering/search
  "url": "https://agenda.cultura.gencat.cat/…",   // link to the original page
  "image": "https://…",               // hotlinked, never re-hosted (licence caveat)
  "relevance": 0.9,                   // (+) 0–1 kid/family score
  "relevance_reasons": ["categoria:infantil", "edat:6+"],  // (+) explains the score, for review
  "attribution": "Agenda Cultural de Catalunya — Generalitat de Catalunya",  // (+) shown on detail page
  "also_in": ["diba-escenari:escenari3211…"],  // (+) ids merged into this one by dedup
  "last_updated": "2026-11-27T05:00:00Z"
}
```

## Fixed category list (Catalan slugs, UI labels in Catalan)
`teatre`, `titelles`, `musica`, `dansa`, `circ`, `cinema`, `contes` (hora del conte, lectura),
`taller`, `exposicio`, `visita` (guided visits/routes), `natura`, `esport`, `fira`, `festa`,
`nadal`, `altres` · places: `parc-infantil`, `pati-obert`, `parc` (parks & gardens),
`platja`, `piscina`, `museu`, `biblioteca`, `espai-natural`, `equipament-esportiu`,
`allotjament`, `suport-families`.

## Brand category (Petits Plans)
`brand_category` is one of the six design-system categories (`cultura`, `natura`, `platja`,
`esport`, `festes`, `tallers`) that pick the colour trio in the UI. It's derived from
`category` (plus a few title-based overrides) in the editable
`pipeline/rules/brand_categories.yaml`. Records that match nothing get `null`, show a neutral
"Altres plans" tag, and are listed in `data/review/uncategorised.csv`.

## Relevance score (0–1)
- **Explicit audience field** says kids/family (DIBA `public`, BCN "Nens i nenes" filter,
  Agenda Cultural `infantil` tag, play areas…) → `0.9`, or `1.0` with an age range.
- **Keyword rules** (editable `pipeline/rules/kid_keywords.yaml`): weighted positive terms
  (`infantil` +0.5, `titelles` +0.5, `contacontes` +0.6, `familiar` +0.4, "de X a Y anys" +0.5)
  and negative terms (`adults`, `+18`, `majors de 18`, `gent gran`, `club de lectura adults`).
  Weights sum up and are clamped to 0–1.
- **Thresholds**: ≥ 0.6 published · 0.3–0.6 **borderline**, written to
  `data/review/borderline.csv` for you to review, published only if `--include-borderline` ·
  < 0.3 dropped.
- Evergreen places from kid-specific datasets (play areas, open school playgrounds) are
  `1.0` automatically; generic places (museums, beaches) get a fixed `0.7`.

## Output files (static, rebuilt daily)
- `public/data/events.json`: upcoming events, next 90 days, sorted by start.
- `public/data/places.json`: evergreen places.
- `public/data/meta.json`: build time, per-source counts and status, attribution list.
- `data/review/borderline.csv`: not published (repo artifact for review).
- `data/review/uncategorised.csv`: published records without a brand category (for review).

Size budget: places will be several thousand records (~2–3 MB). If that hurts mobile, split
per comarca later. Not needed for v1.
