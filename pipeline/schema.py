"""Common record schema (see docs/schema.md) and small normalisation helpers."""
from __future__ import annotations

import html
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Madrid")

EVENT_CATEGORIES = {
    "teatre", "titelles", "musica", "dansa", "circ", "cinema", "contes", "taller",
    "exposicio", "visita", "natura", "esport", "fira", "festa", "nadal", "altres",
}
PLACE_CATEGORIES = {
    "parc-infantil", "pati-obert", "parc", "platja", "piscina", "museu", "biblioteca",
    "espai-natural", "equipament-esportiu", "allotjament", "suport-families",
}


@dataclass
class Record:
    id: str
    source: str
    type: str  # "event" | "place"
    title: str
    description: str | None = None
    start: str | None = None
    end: str | None = None
    all_day: bool = False
    recurrence: str | None = None
    venue: str | None = None
    address: str | None = None
    municipality: str | None = None
    ine: str | None = None
    comarca: str | None = None
    lat: float | None = None
    lon: float | None = None
    geo_precision: str | None = None
    age_min: int | None = None
    age_max: int | None = None
    price: str | None = None
    free: bool | None = None
    setting: str | None = None  # indoor | outdoor | mixed
    category: str = "altres"
    brand_category: str | None = None  # Petits Plans category, see pipeline/brand.py
    tags: list[str] = field(default_factory=list)
    url: str | None = None
    image: str | None = None
    relevance: float | None = None
    relevance_reasons: list[str] = field(default_factory=list)
    attribution: str = ""
    also_in: list[str] = field(default_factory=list)
    last_updated: str | None = None
    # --- internal, never written to output ---
    # Explicit kid/family signal from a structured source field, 0..1, with reasons.
    audience_hint: float | None = None
    audience_reasons: list[str] = field(default_factory=list)

    def to_json(self) -> dict:
        d = asdict(self)
        d.pop("audience_hint")
        d.pop("audience_reasons")
        return d


# ---------------------------------------------------------------- text helpers

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def clean_text(s: str | None, max_len: int | None = None) -> str | None:
    """Strip HTML, unescape entities, collapse whitespace."""
    if not s:
        return None
    s = _TAG_RE.sub(" ", str(s))
    s = html.unescape(s)
    s = _WS_RE.sub(" ", s).strip()
    if not s:
        return None
    if max_len and len(s) > max_len:
        s = s[: max_len - 1].rsplit(" ", 1)[0] + "…"
    return s


def fold(s: str | None) -> str:
    """Lowercase + strip accents, for matching."""
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def to_float(v) -> float | None:
    if v is None or v == "":
        return None
    try:
        f = float(str(v).strip().replace(",", "."))
    except ValueError:
        return None
    return f if f == f else None  # drop NaN


def valid_catalonia(lat: float | None, lon: float | None) -> bool:
    """Rough bounding box of Catalonia; catches swapped or zeroed coordinates."""
    return lat is not None and lon is not None and 40.4 <= lat <= 42.95 and 0.1 <= lon <= 3.4


# ---------------------------------------------------------------- dates

def parse_dt(v, *, end_of_day: bool = False) -> tuple[str | None, bool]:
    """Parse the many date formats sources use. Returns (iso string, all_day)."""
    if not v:
        return None, False
    s = str(v).strip()
    fmts = [
        ("%Y-%m-%dT%H:%M:%S.%f", False),  # Socrata floating timestamp
        ("%Y-%m-%dT%H:%M:%S%z", False),
        ("%Y-%m-%d %H:%M:%S", False),
        ("%Y-%m-%d %H:%M", False),
        ("%Y-%m-%d", True),
        ("%d/%m/%Y", True),
    ]
    for fmt, date_only in fmts:
        try:
            dt = datetime.strptime(s, fmt)
            break
        except ValueError:
            continue
    else:
        try:
            dt = datetime.fromisoformat(s)
            date_only = False
        except ValueError:
            return None, False
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ)
    else:
        dt = dt.astimezone(TZ)
    t = dt.time()
    # Sources encode "no time" as 00:00, 23:59:59 or (BCN) 03:00.
    all_day = date_only or (t.hour, t.minute) in {(0, 0), (23, 59)}
    if all_day:
        dt = dt.replace(hour=23 if end_of_day else 0, minute=59 if end_of_day else 0,
                        second=59 if end_of_day else 0, microsecond=0)
    return dt.isoformat(), all_day


def today() -> date:
    return datetime.now(TZ).date()


# ---------------------------------------------------------------- ages

_AGE_PATTERNS = [
    # Restrictions, checked first: "no recomanat per a menors de 13 anys" means 13+.
    (re.compile(r"(?:\bno\b[^.]{0,40}?|prohibit[^.]{0,20}?)menors de\s*(\d{1,2})\s*anys", re.I), "min"),
    # "de 3 a 6 anys", "3 a 6 anys", "3-6 anys", "entre 3 i 6 anys"
    (re.compile(r"(?:de|entre)?\s*(\d{1,2})\s*(?:a|-|–|i)\s*(\d{1,2})\s*anys", re.I), "range"),
    # "a partir de 6 anys", "+6 anys", "majors de 6 anys", "edat recomanada: 6 anys"
    (re.compile(r"(?:a partir d[e']\s*|\+\s*|majors de\s*|més de\s*)(\d{1,2})\s*anys", re.I), "min"),
    # "fins a 5 anys", "menors de 12 anys"
    (re.compile(r"(?:fins a(?:ls)?|menors de)\s*(\d{1,2})\s*anys", re.I), "max"),
    # "0-3", "per a nadons"
    (re.compile(r"\bnadons\b", re.I), "babies"),
]


def parse_age(text: str | None) -> tuple[int | None, int | None]:
    """Extract an age range from free text. Returns (min, max); either may be None."""
    if not text:
        return None, None
    for rx, kind in _AGE_PATTERNS:
        m = rx.search(text)
        if not m:
            continue
        if kind == "range":
            a, b = int(m.group(1)), int(m.group(2))
            if a <= b <= 18:
                return a, b
        elif kind == "min":
            a = int(m.group(1))
            if a <= 18:
                return a, None
        elif kind == "max":
            b = int(m.group(1))
            if b <= 18:
                return 0, b
        elif kind == "babies":
            return 0, 2
    return None, None


_SMALL_WORDS = {"a", "al", "als", "amb", "de", "del", "dels", "el", "els", "en", "i", "la",
                "les", "o", "per", "pel", "pels", "y"}


def fix_shouting(title: str) -> str:
    """'BIBLIOTECA DE LA FUNDACIÓ RAFAEL MASÓ' -> 'Biblioteca de la Fundació Rafael Masó'.

    Only touches titles that are (almost) entirely upper case; mixed-case titles are kept.
    """
    letters = [c for c in title if c.isalpha()]
    if len(letters) < 8 or sum(c.isupper() for c in letters) / len(letters) < 0.9:
        return title
    words = title.lower().split(" ")
    out = []
    for n, w in enumerate(words):
        if n > 0 and w in _SMALL_WORDS:
            out.append(w)
        elif w[:2] in ("l'", "d'", "l’", "d’") and len(w) > 2:
            out.append(w[:2] + w[2:3].upper() + w[3:])  # l'Institut, d'Estudis
        else:
            out.append(w[:1].upper() + w[1:])
    return " ".join(out)
