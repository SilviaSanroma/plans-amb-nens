"""Municipality reference table (Socrata 9aju-tpwc): INE code, name, comarca, centroid.

Used to (1) fill comarca/municipality from an INE code, (2) resolve a municipality name to
an INE code, (3) geocode records without coordinates to the municipality centroid.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

from .http import soql
from .schema import Record, fold, valid_catalonia


@dataclass
class Muni:
    ine: str  # 5 digits
    name: str
    comarca: str
    lat: float
    lon: float


def _name_key(name: str) -> str:
    """Normalise 'la Garriga', 'Garriga, La', 'L'Hospitalet de Llobregat', slug forms…"""
    s = fold(name).replace("-", " ").replace("_", " ")
    s = re.sub(r"^(.*),\s*(el|la|els|les|l')$", r"\2 \1", s)
    s = re.sub(r"^(el|la|els|les|l)\s+|^l'\s*", "", s)  # "l escala" comes from slugs
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def display_name(official: str) -> str:
    """'Garriga, la' -> 'la Garriga'; "Escala, l'" -> "l'Escala"."""
    m = re.match(r"^(.*),\s*(el|la|els|les|l')$", official, re.I)
    if not m:
        return official
    art = m.group(2).lower()
    return f"{art}{m.group(1)}" if art == "l'" else f"{art} {m.group(1)}"


class Municipalities:
    def __init__(self, munis: list[Muni]):
        self.by_ine = {m.ine: m for m in munis}
        self.by_name: dict[str, Muni] = {}
        for m in munis:
            self.by_name.setdefault(_name_key(m.name), m)
        # Merged municipalities ("Palamós i Sant Joan", "Brunyola i Sant Martí Sapresa"):
        # sources still use the old short name, so index the first part as an alias.
        # setdefault keeps any real municipality with that exact name.
        for m in munis:
            if " i " in m.name:
                self.by_name.setdefault(_name_key(m.name.split(" i ", 1)[0]), m)

    @classmethod
    def load(cls) -> "Municipalities":
        rows = soql("9aju-tpwc", "SELECT codi, nom, nom_comarca, latitud, longitud ORDER BY codi")
        munis = [
            Muni(ine=r["codi"][:5], name=display_name(r["nom"]), comarca=r["nom_comarca"],
                 lat=float(r["latitud"]), lon=float(r["longitud"]))
            for r in rows if r.get("latitud")
        ]
        return cls(munis)

    def lookup(self, *, ine: str | None = None, name: str | None = None) -> Muni | None:
        if ine:
            ine = str(ine).strip()
            # Accept 5-digit INE, 6-digit Idescat (INE + check digit), or longer codes.
            m = self.by_ine.get(ine[:5].zfill(5))
            if m:
                return m
        if name:
            return self.by_name.get(_name_key(name))
        return None

    def nearest(self, lat: float, lon: float) -> Muni:
        # Equirectangular distance is plenty at this scale.
        k = math.cos(math.radians(lat))
        return min(self.by_ine.values(), key=lambda m: (m.lat - lat) ** 2 + ((m.lon - lon) * k) ** 2)

    def enrich(self, rec: Record) -> None:
        """Fill ine/municipality/comarca and fall back to centroid coordinates.

        Records with exact coordinates but an unresolvable town name (mobile libraries,
        renamed municipalities like 'Sant Carles de la Ràpita' -> 'la Ràpita') get the
        nearest municipality centroid's code, so comarca filters still work.
        """
        m = self.lookup(ine=rec.ine, name=rec.municipality)
        if m is None and valid_catalonia(rec.lat, rec.lon):
            m = self.nearest(rec.lat, rec.lon)
        if m:
            rec.ine = m.ine
            rec.municipality = m.name
            rec.comarca = rec.comarca or m.comarca
        if valid_catalonia(rec.lat, rec.lon):
            rec.geo_precision = rec.geo_precision or "exact"
        elif m:
            rec.lat, rec.lon, rec.geo_precision = m.lat, m.lon, "municipality"
        else:
            rec.lat = rec.lon = None
            rec.geo_precision = None
