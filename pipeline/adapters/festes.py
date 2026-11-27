"""Festes locals (Socrata b4eh-r8up) -> derived "possible festa major" calendar entries.

Each municipality (or decentralised entity) has two local holidays a year. They usually
coincide with the festa major or patron saint's day, but not always, so the title says
"Festa local" and the UI must not claim it's the festa major. Next year's calendar is
usually published in December/January; until then, horizon dates beyond Dec 31 simply
return nothing.
"""
from __future__ import annotations

from ..http import soql
from ..schema import Record, parse_dt
from . import LICENCE_CAT, Context, Source


def fetch(ctx: Context):
    rows = soql(
        "b4eh-r8up",
        f"SELECT data, ajuntament_o_nucli_municipal, codi_municipi_ine, pedania "
        f"WHERE data >= '{ctx.today.isoformat()}' AND data <= '{ctx.horizon.isoformat()}' "
        f"ORDER BY data, codi_municipi_ine, pedania",
    )
    for r in rows:
        name = (r.get("ajuntament_o_nucli_municipal") or "").strip()
        start, _ = parse_dt(r.get("data"))
        end, _ = parse_dt(r.get("data"), end_of_day=True)
        pedania = r.get("pedania") or "000"
        rec = Record(
            id=f"festes:{r['codi_municipi_ine']}:{pedania}:{r['data'][:10]}",
            source="festes",
            type="event",
            title=f"Festa local a {name}",
            description=("Dia festiu local. Sovint coincideix amb la festa major o el dia del "
                         "patró; consulta el programa a l'ajuntament."),
            start=start, end=end, all_day=True,
            # For a decentralised entity (pedania != 000) the name is the nucli, not the
            # municipality. Geocode by INE code only.
            ine=r.get("codi_municipi_ine"),
            venue=name if pedania != "000" else None,
            setting="outdoor",
            category="festa",
            tags=["festa local"],
            url="https://analisi.transparenciacatalunya.cat/d/b4eh-r8up",
        )
        rec.audience_hint, rec.audience_reasons = 0.6, ["festa local (possible festa major)"]
        yield rec


SOURCES = [
    Source(
        key="festes",
        name="Calendari de festes locals a Catalunya",
        publisher="Generalitat de Catalunya, Departament d'Empresa i Treball",
        licence=LICENCE_CAT[0], licence_url=LICENCE_CAT[1],
        dataset_url="https://analisi.transparenciacatalunya.cat/d/b4eh-r8up",
        type="event",
        fetch=fetch,
    )
]
