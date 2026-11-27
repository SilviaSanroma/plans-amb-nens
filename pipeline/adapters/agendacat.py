"""Agenda Cultural de Catalunya (Generalitat) — Socrata rhpv-yr4f ("per localitzacions").

Despite its name, this dataset IS the event feed with venue fields attached.
"""
from __future__ import annotations

from ..categories import guess_category, guess_setting
from ..http import soql
from ..schema import Record, clean_text, parse_dt, to_float
from . import LICENCE_CAT, Context, Source

BASE = "https://agenda.cultura.gencat.cat"

# Agenda Cultural category slug -> our category
CAT_MAP = {
    "titelles": "titelles", "circ": "circ", "teatre": "teatre", "dansa": "dansa",
    "concerts": "musica", "musica": "musica", "cinema": "cinema", "exposicions": "exposicio",
    "nadal": "nadal", "fires-i-mercats": "fira", "festes": "festa", "cultura-popular": "festa",
    "rutes-i-visites": "visita", "conferencies": "altres", "llibres-i-lletres": "contes",
}


def _slugs(v: str | None) -> list[str]:
    """'agenda:categories/teatre,agenda:categories/infantil' -> ['teatre', 'infantil']"""
    return [p.rsplit("/", 1)[-1] for p in (v or "").split(",") if p.strip()]


def _place_slug_to_name(v: str | None) -> str | None:
    """'agenda:ubicacions/barcelona/valles-oriental/la-garriga' -> 'la garriga' (matched later)."""
    if not v:
        return None
    return v.rsplit("/", 1)[-1].replace("-", " ")


def fetch(ctx: Context):
    rows = soql(
        "rhpv-yr4f",
        f"SELECT * WHERE data_fi >= '{ctx.today.isoformat()}' "
        f"AND data_inici <= '{ctx.horizon.isoformat()}' ORDER BY codi",
    )
    for r in rows:
        cats = _slugs(r.get("tags_categor_es"))
        others = _slugs(r.get("tags_altres_categor_es")) + _slugs(r.get("tags_mbits"))
        title = clean_text(r.get("denominaci"))
        if not title:
            continue
        start, all_day = parse_dt(r.get("data_inici"))
        end, _ = parse_dt(r.get("data_fi"), end_of_day=True)
        desc = clean_text(" ".join(filter(None, [r.get("subt_tol"), r.get("descripcio")])), 600)
        category = next((CAT_MAP[c] for c in cats if c in CAT_MAP), None) or guess_category(title, desc)

        rec = Record(
            id=f"agendacat:{r['codi']}",
            source="agendacat",
            type="event",
            title=title,
            description=desc,
            start=start,
            end=end,
            all_day=all_day,  # times live in free-text `horari` -> recurrence
            recurrence=clean_text(r.get("horari"), 200),
            venue=clean_text(r.get("espai")),
            address=clean_text(r.get("adre_a")),
            municipality=_place_slug_to_name(r.get("municipi")) or r.get("localitat"),
            lat=to_float(r.get("latitud")),
            lon=to_float(r.get("longitud")),
            price=clean_text(r.get("entrades"), 200),
            free={"Sí": True, "No": False}.get(r.get("gratuita")),
            setting=guess_setting(r.get("espai"), title),
            category=category,
            tags=sorted(set(cats + others) - {"infantil"}),
            # The dataset has no per-event page URL (verified 2026-11; see docs/sources.md).
            # `url` is the venue's website. Fall back to the agenda home.
            url=_absolute(r.get("url")) or f"{BASE}/content/agenda/ca.html",
            image=_first_image(r.get("imgapp") or r.get("imatges")),
            last_updated=r.get("data_creacio"),
        )
        if "infantil" in cats:
            rec.audience_hint, rec.audience_reasons = 0.9, ["categoria:infantil"]
        yield rec


def _absolute(u: str | None) -> str | None:
    if not u:
        return None
    u = u.strip()
    return u if u.startswith("http") else f"https://{u}"


def _first_image(v: str | None) -> str | None:
    if not v:
        return None
    first = v.split(",")[0].strip()
    return first if first.startswith("http") else f"{BASE}{first}"


SOURCES = [
    Source(
        key="agendacat",
        name="Agenda Cultural de Catalunya",
        publisher="Generalitat de Catalunya, Departament de Cultura",
        licence=LICENCE_CAT[0], licence_url=LICENCE_CAT[1],
        dataset_url="https://analisi.transparenciacatalunya.cat/d/rhpv-yr4f",
        type="event",
        fetch=fetch,
    )
]
