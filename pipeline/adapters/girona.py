"""Ajuntament de Girona open data: children's play areas and municipal cultural venues (CSV)."""
from __future__ import annotations

import csv
import io

from ..http import fetch_text
from ..schema import Record, clean_text, to_float
from . import CC_BY_4, Context, Source

GIRONA_INE = "17079"


def _rows(url: str) -> list[dict]:
    text = fetch_text(url)
    rows = list(csv.DictReader(io.StringIO(text), delimiter=";"))
    # Headers have stray leading spaces (" lon", " lat").
    return [{(k or "").strip(): (v or "").strip() for k, v in r.items()} for r in rows]


def fetch_jocs(ctx: Context):
    for i, r in enumerate(_rows("https://cdn.girona.cat/umat/Jocs_infantils.csv")):
        lat, lon = to_float(r.get("lat")), to_float(r.get("lon"))
        if not (lat and lon):
            continue
        kind = r.get("TIPUS")
        # Points have no names or ids; id = rounded coordinates (stable while the point is).
        rec = Record(
            id=f"girona-jocs:{lat:.5f},{lon:.5f}",
            source="girona-jocs",
            type="place",
            title="Zona de jocs infantils" if kind == "JI" else "Parc saludable",
            municipality="Girona", ine=GIRONA_INE,
            lat=lat, lon=lon,
            free=True, setting="outdoor",
            category="parc-infantil" if kind == "JI" else "parc",
            url="https://www.girona.cat/opendata/dataset/jocs-infantils",
        )
        if kind == "JI":
            rec.audience_hint, rec.audience_reasons = 1.0, ["dataset:jocs infantils"]
        else:
            rec.audience_hint, rec.audience_reasons = 0.6, ["parc saludable"]
        yield rec


def fetch_equipaments(ctx: Context):
    url = ("https://terra.girona.cat/opendata/storage/f/2021-07-27T11%3A46%3A59.277Z/"
           "equipaments-culturals-municipals.csv")
    for r in _rows(url):
        name = clean_text(r.get("Nom"))
        if not name:
            continue
        web = r.get("Web")
        rec = Record(
            id=f"girona-cultura:{r.get('Id')}",
            source="girona-cultura",
            type="place",
            title=name,
            description=clean_text(r.get("Notes"), 400),
            recurrence=clean_text(r.get("Horari"), 300),
            venue=name,
            address=clean_text(r.get("Adreça")),
            municipality="Girona", ine=GIRONA_INE,
            lat=to_float(r.get("lat")), lon=to_float(r.get("lon")),
            price=clean_text(r.get("Preu")),
            setting="indoor",
            category="museu" if "museu" in name.lower() else "biblioteca" if "bibliot" in name.lower() else "altres",
            url=(web if web.startswith("http") else f"https://{web}") if web else None,
        )
        rec.audience_hint, rec.audience_reasons = 0.7, ["lloc generalista"]
        yield rec


SOURCES = [
    Source(key="girona-jocs", name="Jocs infantils de Girona", publisher="Ajuntament de Girona",
           licence=CC_BY_4[0], licence_url=CC_BY_4[1],
           dataset_url="https://www.girona.cat/opendata/dataset/jocs-infantils", type="place",
           fetch=fetch_jocs),
    Source(key="girona-cultura", name="Equipaments culturals de Girona", publisher="Ajuntament de Girona",
           licence=CC_BY_4[0], licence_url=CC_BY_4[1],
           dataset_url="https://www.girona.cat/opendata/dataset/equipaments-culturals", type="place",
           fetch=fetch_equipaments),
]
