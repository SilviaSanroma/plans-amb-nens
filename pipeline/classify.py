"""Kid/family relevance scoring, driven by pipeline/rules/kid_keywords.yaml."""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from .schema import Record, fold, parse_age

RULES_PATH = Path(__file__).parent / "rules" / "kid_keywords.yaml"


@dataclass
class Rule:
    rx: re.Pattern
    weight: float
    label: str


class Classifier:
    def __init__(self, path: Path = RULES_PATH):
        cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
        self.publish = float(cfg["thresholds"]["publish"])
        self.borderline = float(cfg["thresholds"]["borderline"])
        # Patterns are matched against accent-folded text, so fold them too.
        mk = lambda r: Rule(re.compile(fold(r["pattern"]), re.I), float(r["weight"]), r["pattern"])  # noqa: E731
        self.positive = [mk(r) for r in cfg.get("positive", [])]
        self.negative = [mk(r) for r in cfg.get("negative", [])]
        age = cfg.get("age", {})
        self.kid_range_bonus = float(age.get("kid_range_bonus", 0.4))
        self.adult_min_penalty = float(age.get("adult_min_penalty", 0.6))

    def score(self, rec: Record) -> None:
        """Set rec.relevance, rec.relevance_reasons, and age_min/age_max if parseable."""
        text = " ".join(filter(None, [rec.title, rec.description, " ".join(rec.tags), rec.price]))
        folded = fold(text)

        reasons = list(rec.audience_reasons)
        s = rec.audience_hint or 0.0

        for r in self.positive:
            m = r.rx.search(folded)
            if m:
                s += r.weight
                reasons.append(f"+{r.weight}:{m.group(0)}")
        for r in self.negative:
            m = r.rx.search(folded)
            if m:
                s -= r.weight
                reasons.append(f"-{r.weight}:{m.group(0)}")

        if rec.age_min is None and rec.age_max is None:
            rec.age_min, rec.age_max = parse_age(text)
        # The lower bound decides: "13 anys" alone or "+16" is not a kids' plan.
        lo = rec.age_min if rec.age_min is not None else (0 if rec.age_max is not None else None)
        if lo is not None and lo >= 16:
            s -= self.adult_min_penalty
            reasons.append(f"-{self.adult_min_penalty}:edat {rec.age_min}+")
        elif lo is not None and lo <= 12:
            s += self.kid_range_bonus
            reasons.append(f"+{self.kid_range_bonus}:edat {rec.age_min}-{rec.age_max}")

        rec.relevance = round(max(0.0, min(1.0, s)), 2)
        rec.relevance_reasons = reasons

    def bucket(self, rec: Record) -> str:
        assert rec.relevance is not None
        if rec.relevance >= self.publish:
            return "publish"
        if rec.relevance >= self.borderline:
            return "borderline"
        return "drop"


def write_borderline(records: list[Record], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["relevance", "source", "id", "start", "municipality", "title", "reasons", "url"])
        for r in sorted(records, key=lambda r: (-(r.relevance or 0), r.source, r.title)):
            w.writerow([r.relevance, r.source, r.id, (r.start or "")[:10], r.municipality,
                        r.title, " | ".join(r.relevance_reasons), r.url])
