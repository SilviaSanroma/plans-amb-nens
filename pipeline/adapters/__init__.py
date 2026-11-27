"""Source adapters. Each module exposes SOURCES: list[Source]. See README "Adding a source"."""
from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass
from datetime import date
from typing import Callable, Iterable

from ..geo import Municipalities
from ..schema import Record


@dataclass
class Context:
    today: date
    horizon: date  # last start date to include for events
    munis: Municipalities


@dataclass
class Source:
    key: str             # short id, used as record.source and id prefix
    name: str            # human name, shown in attribution
    publisher: str
    licence: str
    licence_url: str
    dataset_url: str     # human-facing dataset page (for attribution links)
    type: str            # "event" | "place"
    fetch: Callable[[Context], Iterable[Record]]
    enabled: bool = True

    @property
    def attribution(self) -> str:
        return f"{self.name} — {self.publisher} ({self.licence})"


LICENCE_CAT = ("Llicència oberta d'ús d'informació – Catalunya",
               "https://administraciodigital.gencat.cat/ca/dades/dades-obertes/informacio-practica/llicencies/")
CC_BY_4 = ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/deed.ca")


def all_sources() -> list[Source]:
    out: list[Source] = []
    for mod in pkgutil.iter_modules(__path__):
        if mod.name.startswith("_"):
            continue
        m = importlib.import_module(f"{__name__}.{mod.name}")
        out.extend(getattr(m, "SOURCES", []))
    keys = [s.key for s in out]
    dupes = {k for k in keys if keys.count(k) > 1}
    if dupes:
        raise ValueError(f"duplicate source keys: {dupes}")
    return out
