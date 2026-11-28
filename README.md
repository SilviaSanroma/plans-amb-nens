# Plans amb Nens

Plans i activitats per a famílies amb nens a tot Catalunya, **només amb dades obertes**.

- `docs/sources.md`: every source, verified live: licence, freshness, fields, what was
  dropped and why.
- `docs/schema.md`: the common record schema and how relevance scoring works.
- `pipeline/`: Python ingestion pipeline (one adapter per source → common schema → static JSON).
- `public/`: static site root. `public/data/*.json` is generated, not committed.

## Run the pipeline

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run pytest -q
uv run python -m pipeline.build                          # all sources → public/data/
uv run python -m pipeline.build --only agendacat,festes  # just some sources
PAN_CACHE=1 uv run python -m pipeline.build              # cache downloads in .cache/ (dev)
```

Outputs:

| File | Contents |
|---|---|
| `public/data/events.json` | Upcoming kid/family events, next 90 days, deduplicated |
| `public/data/places.json` | Evergreen places (play areas, beaches, museums, parks…) |
| `public/data/meta.json` | Build time, per-source status/counts, licence + attribution for each source |
| `data/review/borderline.csv` | Records scoring between the thresholds, for review (not published) |

A broken source never breaks the build: it shows up in `meta.json` with `"status": "error"`
and everything else still publishes. CI fails only if *every* source fails.

**Daily build**: `.github/workflows/build.yml` runs at 05:30 CET, runs the tests and the
pipeline, builds the Astro site, deploys `dist/` to GitHub Pages and attaches `borderline.csv` to the run as an
artifact. Enable it in *Settings → Pages → Source: GitHub Actions*.

## Run the website locally

Requires Node 22.23.4 or later (see `.nvmrc`; on this Mac: `export PATH=/opt/homebrew/opt/node@22/bin:$PATH`).
Run the pipeline first: the site is built from `public/data/*.json`.

```sh
npm install
npm run dev        # http://127.0.0.1:4321/plans-amb-nens/ (live reload)
npm run build      # full static build into dist/ (~7,600 pages, about a minute)
npm run preview    # serve dist/ exactly as GitHub Pages will
```

Frontend layout (Astro):

| Path | What |
|---|---|
| `src/pages/index.astro` | Plans: filters + "Avui" / "Aquest cap de setmana" / "Més endavant", list or map |
| `src/pages/llocs/` | Evergreen places, same filters |
| `src/pages/pla/[slug].astro`, `lloc/[slug].astro` | One static detail page per event/place, with source attribution |
| `src/pages/fonts/` | All sources, licences and today's status (from `meta.json`) |
| `src/pages/data/*-index.json.ts` | Slim JSON the browser filters on |
| `src/scripts/explorer.ts` | Client-side filtering, URL state, geolocation, Leaflet map |
| `src/lib/labels.ts` | Catalan labels, category icons, date helpers (Europe/Madrid) |

Why Astro rather than plain Vite: it generates a real HTML page for every event and place at
build time (shareable links, search engines, attribution on every page) with no server, and
ships almost no JavaScript except the filter/map script. Plain Vite would have needed a
client-side router and would have left the detail pages empty without JavaScript.

## Design system (Petits Plans)

The look and copy follow `design-system/` (brand book in `design-system/README.md`).

- `design-system/tokens.json` is the source of truth. `npm run tokens` (also run automatically
  before `dev`/`build`) generates `src/styles/tokens.css`, the **only** file allowed to contain
  raw colour values. Everything else uses `var(--…)`.
- Components use the `pp-` classes from `design-system/components/bundle.css`, ported into
  `src/styles/global.css`. Icons and the castell art live in `src/lib/icons.ts`.
- Catalan formats (dates, `11.30 h`, `3,50 €`, `0–3 anys`, comarca articles) are in
  `src/lib/labels.ts`. Unknown price or age is shown as nothing, never as "Gratuït" or
  "Totes les edats".
- Category colours: the pipeline maps every record to one of the 6 brand categories in
  `pipeline/rules/brand_categories.yaml` (records that match none are listed in
  `data/review/uncategorised.csv`).
- Themes: light by default, dark via `prefers-color-scheme` or the header toggle (saved per
  visitor in `localStorage` under `pp-theme`).

## Tuning the kid filter

Edit `pipeline/rules/kid_keywords.yaml`: regex patterns with weights, publish/borderline
thresholds, and age adjustments. No code changes needed. Then rebuild and look at
`data/review/borderline.csv`, whose `reasons` column shows exactly which rules fired.

Structured signals from sources (DIBA `public: Infants`, the Barcelona "Nens i nenes" filter,
the Agenda Cultural `infantil` category) set a base score in the adapter (`audience_hint`)
before the keyword rules apply.

## Adding a new source adapter

1. **Verify it first** and add an entry to `docs/sources.md`: URL, licence (must allow reuse
   with attribution), update frequency, fields, kid-relevant counts.
2. **Create `pipeline/adapters/<name>.py`** (or add to an existing module for the same
   publisher). It must expose `SOURCES: list[Source]`. Adapters are auto-discovered, so no
   registration step is needed.

   ```python
   from ..http import soql, fetch_json        # SODA queries / plain JSON
   from ..schema import Record, clean_text, parse_dt, to_float
   from . import CC_BY_4, LICENCE_CAT, Context, Source

   def fetch(ctx: Context):
       # ctx.today / ctx.horizon: filter server-side where the API allows it
       for row in fetch_json("https://…"):
           start, all_day = parse_dt(row["start"])
           rec = Record(
               id=f"my-source:{row['id']}",      # stable across runs
               source="my-source",
               type="event",                     # or "place"
               title=clean_text(row["title"]),
               start=start, all_day=all_day,
               municipality=row.get("town"),     # or ine="08019"; geo fills the rest
               lat=to_float(row.get("lat")), lon=to_float(row.get("lon")),
               category="teatre",                # from the fixed list in docs/schema.md
               url=row["link"],                  # original page: required for attribution
           )
           if row.get("audience") == "infantil":  # structured kid signal, if any
               rec.audience_hint, rec.audience_reasons = 0.9, ["audience:infantil"]
           yield rec

   SOURCES = [Source(
       key="my-source", name="Human name", publisher="Who publishes it",
       licence=CC_BY_4[0], licence_url=CC_BY_4[1],
       dataset_url="https://… dataset page …", type="event", fetch=fetch,
   )]
   ```
3. **Leave the shared steps to the pipeline**: after `fetch`, it fills
   `ine`/`municipality`/`comarca`, geocodes to the municipality centroid when coordinates
   are missing (`geo_precision: "municipality"`), scores relevance, deduplicates events
   across sources, and sets `attribution` from the `Source`.
4. **Rules for adapters**:
   - Socrata (Generalitat): use `soql()` with `WHERE` date filters, never full exports.
   - Never re-host images: just pass the source URL.
   - Drop personal data (owner names, IDs) at the adapter. Never put it in a `Record`.
   - Return clean text (`clean_text()` strips HTML).
5. **Test it**: `uv run python -m pipeline.build --only my-source`, then check
   `public/data/meta.json` and the borderline CSV. Add a test to `tests/` for any
   source-specific parsing quirk.
