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
pipeline, deploys `public/` to GitHub Pages and attaches `borderline.csv` to the run as an
artifact. Enable it in *Settings → Pages → Source: GitHub Actions*.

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
