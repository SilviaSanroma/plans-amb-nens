"""Merge the same event published by several sources (title + date + town, fuzzy)."""
from __future__ import annotations

import re
from collections import defaultdict

from rapidfuzz import fuzz

from .schema import Record, fold

TITLE_THRESHOLD = 88  # token_set_ratio, 0..100

# Higher = preferred as the surviving record when merging.
SOURCE_PRIORITY = {
    "bcn-agenda": 5,      # richest structured data for Barcelona
    "diba-": 4,           # prefix match: all DIBA feeds
    "agendacat": 3,
}

_NOISE = re.compile(r"\b(espectacle|concert|teatre|infantil|familiar|activitat|taller)\b")


def norm_title(t: str) -> str:
    s = fold(t)
    s = re.sub(r"[\"'«»“”‘’]", "", s)
    s = _NOISE.sub(" ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _priority(rec: Record) -> tuple:
    p = next((v for k, v in SOURCE_PRIORITY.items() if rec.source.startswith(k)), 0)
    completeness = sum(x is not None for x in (rec.image, rec.age_min, rec.description, rec.free))
    return (rec.geo_precision == "exact", p, completeness)


def dedupe(events: list[Record]) -> list[Record]:
    """Group by (start date, INE or municipality); merge fuzzy-equal titles."""
    groups: dict[tuple, list[Record]] = defaultdict(list)
    for e in events:
        key = ((e.start or "")[:10], e.ine or fold(e.municipality))
        groups[key].append(e)

    out: list[Record] = []
    for group in groups.values():
        survivors: list[tuple[Record, str]] = []
        for rec in sorted(group, key=_priority, reverse=True):
            nt = norm_title(rec.title)
            match = next(
                (s for s, snt in survivors
                 if s.source != rec.source and fuzz.token_set_ratio(nt, snt) >= TITLE_THRESHOLD),
                None,
            )
            if match is None:
                survivors.append((rec, nt))
                continue
            _merge_into(match, rec)
        out.extend(s for s, _ in survivors)
    return out


def _merge_into(keep: Record, other: Record) -> None:
    keep.also_in.append(other.id)
    # Fill gaps from the duplicate; never overwrite what the preferred source has.
    for f in ("description", "image", "age_min", "age_max", "price", "free", "setting", "venue",
              "url", "recurrence"):
        if getattr(keep, f) in (None, "") and getattr(other, f) not in (None, ""):
            setattr(keep, f, getattr(other, f))
    keep.tags = sorted(set(keep.tags) | set(other.tags))
    if (other.relevance or 0) > (keep.relevance or 0):
        keep.relevance = other.relevance
        keep.relevance_reasons = [*other.relevance_reasons, f"via:{other.source}"]
    if other.attribution and other.attribution not in keep.attribution:
        keep.attribution = f"{keep.attribution}; {other.attribution}"
