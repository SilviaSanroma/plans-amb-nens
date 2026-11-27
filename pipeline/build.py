"""Run all adapters and write static JSON for the site.

    uv run python -m pipeline.build                 # all sources
    uv run python -m pipeline.build --only agendacat,diba-escenari
    PAN_CACHE=1 uv run python -m pipeline.build     # cache HTTP responses in .cache/ (dev)

A failing source never breaks the build: it's logged, reported in meta.json with
status "error", and the other sources still publish.
"""
from __future__ import annotations

import argparse
import json
import logging
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .adapters import Context, Source, all_sources
from .classify import Classifier, write_borderline
from .dedup import dedupe
from .geo import Municipalities
from .schema import EVENT_CATEGORIES, PLACE_CATEGORIES, Record, today

log = logging.getLogger("pipeline")

OUT_DIR = Path("public/data")
REVIEW_FILE = Path("data/review/borderline.csv")
HORIZON_DAYS = 90


def run_source(src: Source, ctx: Context) -> tuple[list[Record], dict]:
    t0 = time.monotonic()
    try:
        recs = list(src.fetch(ctx))
        status, error = "ok", None
    except Exception as e:  # noqa: BLE001 - isolate source failures
        log.exception("source %s failed", src.key)
        recs, status, error = [], "error", f"{type(e).__name__}: {e}"[:300]
    for r in recs:
        r.attribution = r.attribution or src.attribution
    info = {
        "key": src.key, "name": src.name, "publisher": src.publisher, "type": src.type,
        "licence": src.licence, "licence_url": src.licence_url, "dataset_url": src.dataset_url,
        "status": status, "error": error, "fetched": len(recs),
        "seconds": round(time.monotonic() - t0, 1),
    }
    log.info("%-24s %-5s %5d records in %.1fs", src.key, status, len(recs), info["seconds"])
    return recs, info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma-separated source keys")
    ap.add_argument("--include-borderline", action="store_true")
    ap.add_argument("--out", default=str(OUT_DIR))
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    sources = [s for s in all_sources() if s.enabled]
    if args.only:
        wanted = set(args.only.split(","))
        sources = [s for s in sources if s.key in wanted]
        if missing := wanted - {s.key for s in sources}:
            raise SystemExit(f"unknown source keys: {missing}")

    d0 = today()
    ctx = Context(today=d0, horizon=d0 + timedelta(days=HORIZON_DAYS), munis=Municipalities.load())
    clf = Classifier()

    records: list[Record] = []
    infos: list[dict] = []
    for src in sources:
        recs, info = run_source(src, ctx)
        records.extend(recs)
        infos.append(info)

    for r in records:
        ctx.munis.enrich(r)
        clf.score(r)
        _sanity(r)

    events = dedupe([r for r in records if r.type == "event"])
    places = [r for r in records if r.type == "place"]
    merged = sum(len(e.also_in) for e in events)

    keep = {"publish", "borderline"} if args.include_borderline else {"publish"}
    borderline = [r for r in events + places if clf.bucket(r) == "borderline"]
    pub_events = sorted((e for e in events if clf.bucket(e) in keep), key=lambda e: (e.start or "", e.title))
    pub_places = sorted((p for p in places if clf.bucket(p) in keep and p.lat is not None),
                        key=lambda p: (p.category, p.municipality or "", p.title))

    # Per-source published counts for meta.json
    for info in infos:
        info["published"] = sum(1 for r in pub_events + pub_places if r.source == info["key"])
        info["borderline"] = sum(1 for r in borderline if r.source == info["key"])

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    _write(out / "events.json", [e.to_json() for e in pub_events])
    _write(out / "places.json", [p.to_json() for p in pub_places])
    _write(out / "meta.json", {
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "today": d0.isoformat(),
        "horizon": ctx.horizon.isoformat(),
        "counts": {"events": len(pub_events), "places": len(pub_places),
                   "borderline": len(borderline), "merged_duplicates": merged},
        "sources": infos,
    })
    write_borderline(borderline, REVIEW_FILE)

    log.info("events: %d published (%d duplicates merged) | places: %d | borderline: %d -> %s",
             len(pub_events), merged, len(pub_places), len(borderline), REVIEW_FILE)
    failed = [i["key"] for i in infos if i["status"] != "ok"]
    if failed:
        log.warning("sources with errors: %s", ", ".join(failed))
    # Fail CI only if *everything* failed, so one dead source can't wipe the site.
    return 1 if infos and len(failed) == len(infos) else 0


def _sanity(r: Record) -> None:
    allowed = EVENT_CATEGORIES if r.type == "event" else PLACE_CATEGORIES | EVENT_CATEGORIES
    if r.category not in allowed:
        r.category = "altres"


def _write(path: Path, data) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(path)


if __name__ == "__main__":
    raise SystemExit(main())
