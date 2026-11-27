"""Ajuntament de Barcelona Open Data (CKAN): agendas, open school playgrounds, play areas,
parks, beaches, pools.

Gotchas (verified 2026-11):
- CKAN `last_modified` dates are stale (2021-2023) but the files are regenerated daily.
- `agenda-diaria` and `agenda-cultural` overlap (~2.4k shared register_id): merged here.
- `location_4326` is [lat, lon] (reversed GeoJSON). We use `geo_epgs_4326_latlon` instead.
"""
from __future__ import annotations

import re
import unicodedata
from collections import defaultdict

from ..categories import guess_category, guess_setting
from ..http import fetch_json
from ..schema import Record, clean_text, parse_dt, to_float
from . import CC_BY_4, Context, Source

CKAN = "https://opendata-ajuntament.barcelona.cat/data/dataset"
RES = {
    "agenda": f"{CKAN}/a25e60cd-3083-4252-9fce-81f733871cb1/resource/da9e71de-0f8e-417d-928a-56380bfd0231/download",
    "cultural": f"{CKAN}/2767159c-1c98-46b8-a686-2b25b40cb053/resource/59b9c807-f6c1-4c10-ac51-1ace65485079/download",
    "esportiva": f"{CKAN}/286de6ac-00db-47ae-9a8e-18c579cbfc2f/resource/ca2ca99a-23da-4123-8a9b-6896d32c2c71/download",
    "patis": f"{CKAN}/c1a07526-e116-4041-b4c5-d99d8f3ad7a8/resource/86e4596b-c15a-487e-b257-173e652bea25/download",
    "jocs": f"{CKAN}/b7c00f59-f511-410f-8b57-1ab152bb3d06/resource/0cd26368-fbf1-4c1d-870d-001f695d977f/download",
    "equipaments": f"{CKAN}/58e3a2f5-53fb-42b4-9836-d6bc43e66a98/resource/6a04b51f-9527-4e24-b7f3-3cc37a456c25/download",
    "platges": f"{CKAN}/953a7e5e-e238-417f-b21d-232447c164cb/resource/50cadf75-c52e-44c6-ba5a-a387c968258b/download",
    "piscines": f"{CKAN}/8f924c90-18c2-4eea-83fd-2134a34959c6/resource/11a7b4ee-0093-4d47-a1e4-464a7365ca9e/download",
}
BCN_INE = "08019"

TIPOLOGIA_MAP = [
    ("Narracions", "contes"), ("Lectures", "contes"), ("Cursos i tallers", "taller"),
    ("Concerts", "musica"), ("Espectacles", "teatre"), ("Exposicions", "exposicio"),
    ("Itineraris", "visita"), ("Visites", "visita"), ("Projeccions", "cinema"),
    ("Jocs", "taller"), ("Balls", "dansa"), ("Cercaviles", "festa"), ("Festes", "festa"),
    ("Festivals", "festa"), ("Mostres, fires", "fira"), ("Petits mercats", "fira"),
    ("Actes esportius", "esport"), ("Patis oberts", "pati-obert"),
]
AGE_RX = re.compile(r"Actes per edat >> (\d+) anys")
BAND_RX = re.compile(r"per infants >> de (\d+) a (\d+) anys")


def _slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def _guia_url(item: dict) -> str:
    return f"https://guia.barcelona.cat/ca/detall/{_slug(item['name'])}_{item['register_id']}.html"


def _paths(item: dict, key: str) -> list[str]:
    return [x.get("full_path") or x.get("name") or "" for x in item.get(key) or []]


def _latlon(item: dict) -> tuple[float | None, float | None]:
    g = item.get("geo_epgs_4326_latlon") or {}
    return to_float(g.get("lat")), to_float(g.get("lon"))


def _main_address(item: dict) -> dict:
    addrs = item.get("addresses") or []
    return next((a for a in addrs if a.get("main_address")), addrs[0] if addrs else {})


def _ages(classif: list[str], filters: list[str]) -> tuple[int | None, int | None]:
    ages = [int(m.group(1)) for p in classif if (m := AGE_RX.search(p))]
    for p in filters:
        if m := BAND_RX.search(p):
            ages += [int(m.group(1)), int(m.group(2))]
    if not ages:
        return None, None
    lo, hi = min(ages), max(ages)
    return lo, (None if hi >= 18 else hi)


def _agenda_record(item: dict, key: str, type_: str = "event") -> Record:
    addr = _main_address(item)
    classif = _paths(item, "classifications_data")
    filters = _paths(item, "secondary_filters_data")
    tickets = {t.get("name") for t in item.get("tickets_data") or []}
    lat, lon = _latlon(item)
    title = clean_text(item.get("name")) or ""
    body = clean_text(item.get("body"), 600)
    tipologia = [p for p in classif if p.startswith("Tipologia AG")]
    category = next((c for needle, c in TIPOLOGIA_MAP if any(needle in p for p in tipologia)), None)
    start, all_day = parse_dt(item.get("start_date"))
    end, _ = parse_dt(item.get("end_date"), end_of_day=True)
    age_min, age_max = _ages(classif, filters)
    street = " ".join(filter(None, [addr.get("address_name"), addr.get("street_number_1")]))
    image = (item.get("image_data") or {}).get("image")

    rec = Record(
        id=f"{key}:{item['register_id']}",
        source=key,
        type=type_,
        title=title,
        description=body,
        start=start if type_ == "event" else None,
        end=end if type_ == "event" else None,
        all_day=all_day,
        recurrence=clean_text((item.get("timetable") or {}).get("html"), 300),
        venue=clean_text(addr.get("place")),
        address=street or None,
        municipality="Barcelona",
        ine=BCN_INE,
        lat=lat, lon=lon,
        age_min=age_min, age_max=age_max,
        price=", ".join(sorted(tickets)) or None,
        free=True if "Lliure" in tickets or "Gratuït" in tickets else (False if "Pagament" in tickets else None),
        setting=guess_setting(addr.get("place"), title),
        category=category or guess_category(title, body),
        tags=sorted({p.rsplit(">> ", 1)[-1].strip().lower() for p in tipologia}),
        url=_guia_url(item),
        image=image,
        last_updated=item.get("modified"),
    )
    # "Activitats culturals per infants >> + 12 anys" is NOT a kid signal (it tags adult
    # shows like stand-up). Only "Nens i nenes" or explicit bands ending at <= 12 count.
    kid_filters = [p for p in filters if "Nens i nenes" in p
                   or ((m := BAND_RX.search(p)) and int(m.group(2)) <= 12)]
    if kid_filters:
        rec.audience_hint = 0.9
        rec.audience_reasons = [f"filtre:{kid_filters[0].split('>> ', 1)[-1]}"]
    return rec


def fetch_agenda(ctx: Context):
    seen: set = set()
    today, horizon = ctx.today.isoformat(), ctx.horizon.isoformat()
    for res in ("agenda", "cultural", "esportiva"):
        for item in fetch_json(RES[res]):
            rid = item.get("register_id")
            if rid in seen or item.get("status") != "published":
                continue
            seen.add(rid)
            if any("Patis oberts" in p for p in _paths(item, "secondary_filters_data")):
                continue  # handled by the patis place source
            if (item.get("end_date") or item.get("start_date") or "")[:10] < today:
                continue
            if (item.get("start_date") or "")[:10] > horizon:
                continue
            yield _agenda_record(item, "bcn-agenda")


def fetch_patis(ctx: Context):
    for item in fetch_json(RES["patis"]):
        if (item.get("end_date") or "")[:10] < ctx.today.isoformat():
            continue
        rec = _agenda_record(item, "bcn-patis", type_="place")
        rec.title = re.sub(r"^Patis escolars oberts al barri\s*-\s*", "Pati obert: ", rec.title)
        rec.category, rec.setting, rec.free = "pati-obert", "outdoor", True
        if any("Patis bressol" in p for p in _paths(item, "secondary_filters_data")):
            rec.age_min, rec.age_max = 0, 3
        rec.audience_hint, rec.audience_reasons = 1.0, ["dataset:patis oberts"]
        yield rec


EDAT = {"FINS A 5 ANYS": (0, 5), "DE 6 A 12 ANYS": (6, 12), "MAJORS DE 12 ANYS": (12, None)}


def fetch_jocs(ctx: Context):
    """3,970 play elements -> one place per play area (grouped by green space + street)."""
    areas: dict[tuple, list[dict]] = defaultdict(list)
    for el in fetch_json(RES["jocs"]):
        k = (el.get("espai_verd_codi") or el.get("codi_carrer"), el.get("nom_carrer"))
        areas[k].append(el)
    for (_, _), els in areas.items():
        first = els[0]
        lats = [to_float(e.get("latitud")) for e in els if to_float(e.get("latitud"))]
        lons = [to_float(e.get("longitud")) for e in els if to_float(e.get("longitud"))]
        if not lats:
            continue
        ranges = [EDAT[e["area_joc_tipus_edat_nom"]] for e in els if e.get("area_joc_tipus_edat_nom") in EDAT]
        mixed = any(e.get("area_joc_tipus_edat_nom") == "MIXTA" for e in els)
        age_min = 0 if (mixed or not ranges) else min(r[0] for r in ranges)
        age_max = None if any(r[1] is None for r in ranges) else (12 if mixed or not ranges else max(r[1] for r in ranges))
        green = clean_text(first.get("espai_verd_nom"))
        street = " ".join(filter(None, [first.get("tipus_via"), first.get("nom_carrer"),
                                        str(first.get("numero_postal") or "")])).strip()
        kinds = sorted({(e.get("tipus") or "").capitalize() for e in els if e.get("tipus")})
        rec = Record(
            id=f"bcn-jocs:{first.get('espai_verd_codi') or first['codi']}:{_slug(first.get('nom_carrer') or '')}",
            source="bcn-jocs",
            type="place",
            title=f"Àrea de joc infantil — {green or street}",
            description=f"{len(els)} elements: {', '.join(kinds[:8])}.",
            venue=green,
            address=street or None,
            municipality="Barcelona", ine=BCN_INE,
            comarca="Barcelonès",
            lat=round(sum(lats) / len(lats), 6), lon=round(sum(lons) / len(lons), 6),
            age_min=age_min, age_max=age_max,
            free=True, setting="outdoor", category="parc-infantil",
            tags=[k.lower() for k in kinds],
            url="https://opendata-ajuntament.barcelona.cat/data/ca/dataset/culturailleure-espaisinfantils",
        )
        rec.audience_hint, rec.audience_reasons = 1.0, ["dataset:àrees de joc infantil"]
        yield rec


def _equipment_places(res: str, key: str, category: str, setting: str, *, filter_rx: str | None = None):
    for item in fetch_json(RES[res]):
        filters = _paths(item, "secondary_filters_data")
        if filter_rx and not any(re.search(filter_rx, p) for p in filters):
            continue
        rec = _agenda_record(item, key, type_="place")
        rec.category, rec.setting = category, setting
        rec.age_min = rec.age_max = None
        rec.audience_hint, rec.audience_reasons = 0.7, ["lloc generalista"]
        yield rec


def fetch_parcs(ctx: Context):
    yield from _equipment_places("equipaments", "bcn-parcs", "parc", "outdoor",
                                 filter_rx=r"Parcs i miradors >> Parcs i jardins$")


def fetch_platges(ctx: Context):
    for rec in _equipment_places("platges", "bcn-platges", "platja", "outdoor"):
        rec.free = True
        yield rec


def fetch_piscines(ctx: Context):
    for rec in _equipment_places("piscines", "bcn-piscines", "piscina", "mixed"):
        t = (rec.title or "").lower()
        rec.setting = "outdoor" if "aire lliure" in t or "descoberta" in t else (
            "indoor" if "coberta" in t else "mixed")
        yield rec


def _src(key, name, ckan_name, type_, fetch):
    return Source(
        key=key, name=name, publisher="Ajuntament de Barcelona",
        licence=CC_BY_4[0], licence_url=CC_BY_4[1],
        dataset_url=f"https://opendata-ajuntament.barcelona.cat/data/ca/dataset/{ckan_name}",
        type=type_, fetch=fetch,
    )


SOURCES = [
    _src("bcn-agenda", "Agenda de Barcelona (diària, cultural, esportiva)", "agenda-diaria", "event", fetch_agenda),
    _src("bcn-patis", "Patis escolars oberts", "patis-escolars", "place", fetch_patis),
    _src("bcn-jocs", "Àrees de jocs infantils", "culturailleure-espaisinfantils", "place", fetch_jocs),
    _src("bcn-parcs", "Parcs i jardins (equipaments de cultura i lleure)", "equipament-cultura-i-lleure", "place", fetch_parcs),
    _src("bcn-platges", "Platges de Barcelona", "np-platges", "place", fetch_platges),
    _src("bcn-piscines", "Piscines de Barcelona", "np-piscines", "place", fetch_piscines),
]
