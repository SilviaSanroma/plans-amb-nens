"""Calendari de fires de Catalunya — Socrata vm32-przc. No coordinates: geocoded to municipality.

Fairs aren't child-specific, so the base score depends on the sector: popular fairs
(multisector, crafts, food, livestock, leisure) get a "family-ok" base of 0.5, and the
keyword rules push e.g. "Fira de Nadal"/"joguines" over the publish threshold. Trade
shows (industry, automotive, chemicals…) and international/state-level professional
fairs start at 0.
"""
from __future__ import annotations

from ..http import soql
from ..schema import Record, clean_text, parse_dt
from . import LICENCE_CAT, Context, Source

POPULAR_SECTORS = {
    "Multisectorial", "Alimentació, vins, hoteleria i els seus equips", "Artesania, ceràmica",
    "Lleure, esport i turisme", "Artesania artística i d'ofici", "Ramaderia, avicultura",
    "Agricultura, maquinària agrícola i jardineria", "Llibres, paper i arts gràfiques",
    "Antiquaris, art",
}
LOCAL_SCOPES = {"Local", "Comarcal", "Intercomarcal", "Català"}


def fetch(ctx: Context):
    rows = soql(
        "vm32-przc",
        f"SELECT * WHERE data_fi >= '{ctx.today.isoformat()}' "
        f"AND data_inici <= '{ctx.horizon.isoformat()}' ORDER BY id_calendaris",
    )
    for r in rows:
        title = clean_text(r.get("nom"))
        if not title:
            continue
        start, _ = parse_dt(r.get("data_inici"))
        end, _ = parse_dt(r.get("data_fi"), end_of_day=True)
        tbc = (r.get("dates_a_confirmar") or "").lower() in ("sí", "si", "true")
        rec = Record(
            id=f"fires:{r.get('id_calendaris') or r.get('id_activitats_firals')}",
            source="fires",
            type="event",
            title=title,
            description=clean_text(r.get("oferta"), 600),
            start=start, end=end, all_day=True,
            recurrence=("Dates per confirmar. " if tbc else "") + (clean_text(r.get("dates")) or ""),
            venue=clean_text(r.get("ubicaci")),
            municipality=r.get("municipi"),
            ine=r.get("codi_municipi_idescat"),
            comarca=r.get("comarca"),
            setting="mixed",
            category="nadal" if "nadal" in title.lower() else "fira",
            tags=[t for t in [r.get("sector"), r.get("mbit")] if t],
            url=r.get("p_gina_web") or "https://analisi.transparenciacatalunya.cat/d/vm32-przc",
        )
        if r.get("sector") in POPULAR_SECTORS and r.get("mbit") in LOCAL_SCOPES:
            rec.audience_hint, rec.audience_reasons = 0.5, [f"fira popular:{r.get('sector')}"]
        else:
            rec.audience_hint, rec.audience_reasons = 0.0, [f"fira professional:{r.get('sector')}"]
        yield rec


SOURCES = [
    Source(
        key="fires",
        name="Calendari de fires de Catalunya",
        publisher="Generalitat de Catalunya, Departament d'Empresa i Treball",
        licence=LICENCE_CAT[0], licence_url=LICENCE_CAT[1],
        dataset_url="https://analisi.transparenciacatalunya.cat/d/vm32-przc",
        type="event",
        fetch=fetch,
    )
]
