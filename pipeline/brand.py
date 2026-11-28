"""Assign the Petits Plans brand category (pipeline/rules/brand_categories.yaml)."""
from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path

import yaml

from .schema import Record, fold

RULES_PATH = Path(__file__).parent / "rules" / "brand_categories.yaml"


class BrandCategories:
    def __init__(self, path: Path = RULES_PATH):
        cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
        self.allowed = set(cfg["brand_categories"])
        self.map: dict[str, str] = cfg.get("map") or {}
        self.overrides = []
        for o in cfg.get("overrides") or []:
            rx = re.compile(fold(o["pattern"]), re.I) if o.get("pattern") else None
            self.overrides.append((o.get("category", "*"), o.get("source"), rx, o["to"]))
        bad = {v for v in self.map.values()} | {o[3] for o in self.overrides}
        if bad - self.allowed:
            raise ValueError(f"{path}: unknown brand categories {bad - self.allowed}")

    def assign(self, rec: Record) -> str | None:
        text = fold(" ".join(filter(None, [rec.title, rec.venue])))
        for cat, source, rx, to in self.overrides:
            if cat not in ("*", rec.category):
                continue
            if source and rec.source != source:
                continue
            if rx and not rx.search(text):
                continue
            rec.brand_category = to
            return to
        rec.brand_category = self.map.get(rec.category)
        return rec.brand_category


def write_uncategorised(records: list[Record], path: Path) -> Counter:
    """List records without a brand category, most common internal category first."""
    missing = [r for r in records if r.brand_category is None]
    counts = Counter(r.category for r in missing)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["category", "type", "source", "id", "title", "venue", "municipality"])
        for r in sorted(missing, key=lambda r: (-counts[r.category], r.category, r.title)):
            w.writerow([r.category, r.type, r.source, r.id, r.title, r.venue, r.municipality])
    return counts
