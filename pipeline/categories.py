"""Fallback category + indoor/outdoor guessing from free text (title, venue, source tags).

Adapters should map structured source categories first and only call these when a source
has none. Order matters: first matching rule wins.
"""
from __future__ import annotations

import re

from .schema import fold

_CATEGORY_RULES: list[tuple[str, str]] = [
    ("titelles", r"titell|putxinel|marionet"),
    ("contes", r"\bconte|contacontes|hora del conte|narraci|lectura"),
    ("circ", r"\bcirc\b|acrobac|malabar|pallass"),
    ("nadal", r"\bnadal|\btio\b|pessebre|pastorets|cavalcada|reis mags|patge"),
    ("cinema", r"cinema|pel.licula|projecci|\bfilm"),
    ("dansa", r"\bdansa|\bball"),
    ("musica", r"concert|music|\bcor\b|orquestra|cantata"),
    ("teatre", r"teatre|espectacle|escena"),
    ("taller", r"taller|manualitat|\bcurs\b"),
    ("exposicio", r"exposici|mostra\b"),
    ("natura", r"natura|ocell|botanic|bosc|educacio ambiental|astronom|parc natural"),
    ("visita", r"visita|itinerari|ruta|passejada|excursi|recorregut"),
    ("esport", r"esport|cursa|futbol|basquet|bicicle|natacio|patinatge"),
    ("fira", r"\bfira|mercat"),
    ("festa", r"festa|cercavila|correfoc|gegants|castell(er)?s"),
]
_COMPILED = [(c, re.compile(p)) for c, p in _CATEGORY_RULES]

_OUTDOOR = re.compile(r"\bparc\b|placa|platja|aire lliure|jardi|ruta|itinerari|passejada|"
                      r"excursi|carrer|rambla|bosc|muntanya|cercavila|pati|font\b")
_INDOOR = re.compile(r"teatre|biblioteca|museu|auditori|\bsala\b|centre civic|ateneu|"
                     r"cinema|casal|ludoteca|escola de musica|llibreria|casa de cultura|"
                     r"centre cultural|pavello|piscina coberta")


def guess_category(*texts: str | None) -> str:
    t = fold(" ".join(x for x in texts if x))
    for cat, rx in _COMPILED:
        if rx.search(t):
            return cat
    return "altres"


def guess_setting(*texts: str | None) -> str | None:
    t = fold(" ".join(x for x in texts if x))
    o, i = bool(_OUTDOOR.search(t)), bool(_INDOOR.search(t))
    if o and i:
        return "mixed"
    return "outdoor" if o else "indoor" if i else None
