"""Diputació de Barcelona open data API (do.diba.cat): activity agendas + museums + park facilities.

All agenda datasets share one shape, so one parametrised adapter registers a Source per
dataset. API filter syntax: /camp-<field>-<op>/<value>, ops: equals, like, lower,
lowerequal, greater, greaterequal, ornull.
"""
from __future__ import annotations

import re
from functools import partial

from ..categories import guess_category, guess_setting
from ..http import fetch_json
from ..schema import Record, clean_text, fold, parse_dt, to_float
from . import CC_BY_4, Context, Source

API = "https://do.diba.cat/api/dataset"

KID_AUDIENCE = re.compile(r"infant|famil|nens|nenes|nadons", re.I)
ADULT_ONLY = {"adults", "gent gran"}

TIPUS_MAP = {
    "hora del conte": "contes", "club de lectura": "contes", "taller": "taller",
    "tallers": "taller", "exposició": "exposicio", "exposicions": "exposicio",
    "espectacle": "teatre", "teatre": "teatre", "música": "musica", "circ": "circ",
    "dansa": "dansa", "visites": "visita", "itineraris": "visita", "jocs": "taller",
    "visita teatralitzada": "visita", "nadal als museus": "nadal",
}


def _latlon(s: str | None) -> tuple[float | None, float | None]:
    if not s or "," not in s:
        return None, None
    a, b = s.split(",", 1)
    return to_float(a), to_float(b)


def _audience(public: list[str]) -> tuple[float | None, list[str]]:
    if not public:
        return None, []
    joined = ", ".join(public)
    if KID_AUDIENCE.search(fold(joined)):  # fold: "Famílies" must match "famil"
        return 0.9, [f"public:{joined}"]
    if all(p.lower() in ADULT_ONLY for p in public):
        return -0.3, [f"public:{joined}"]
    return 0.0, [f"public:{joined}"]  # "Públic general", "Tots els públics": neutral


def fetch_agenda(dataset: str, key: str, ctx: Context):
    url = (f"{API}/{dataset}/format/json/camp-data_fi-greaterequal/{ctx.today.isoformat()}"
           f"/camp-data_inici-lowerequal/{ctx.horizon.isoformat()}/pag-ini/1/pag-fi/10000")
    data = fetch_json(url)
    for e in data.get("elements") or []:
        title = clean_text(e.get("titol"))
        if not title:
            continue
        addr = e.get("grup_adreca") or {}
        muni = e.get("rel_municipis") if isinstance(e.get("rel_municipis"), dict) else {}
        lat, lon = _latlon(addr.get("localitzacio"))
        tipus = [t for t in (e.get("tipus") or []) if t]
        public = [p for p in (e.get("public") or []) if p]
        desc = clean_text(e.get("descripcio"), 600)
        start, all_day = parse_dt(e.get("data_inici"))
        end, _ = parse_dt(e.get("data_fi"), end_of_day=True)
        preu = clean_text(str(e.get("preu") or ""), 200)
        if preu in ("0.0", "0"):
            preu = "Gratuït"
        category = next((TIPUS_MAP[t.lower()] for t in tipus if t.lower() in TIPUS_MAP), None)
        if dataset == "actesparcs":
            category = category or "natura"
        rec = Record(
            id=f"{key}:{e['acte_id']}",
            source=key,
            type="event",
            title=title,
            description=desc,
            start=start,
            end=end,
            all_day=all_day,
            recurrence=clean_text(e.get("observacions_horari") or e.get("dies"), 200),
            venue=clean_text(addr.get("adreca_nom")),
            address=clean_text(addr.get("adreca")),
            municipality=muni.get("municipi_nom") or addr.get("municipi_nom"),
            ine=muni.get("ine"),
            comarca=((muni.get("grup_comarca") or {}).get("comarca_nom")),
            lat=lat, lon=lon,
            price=preu,
            free=True if preu and re.search(r"gratu", preu, re.I) else None,
            setting="outdoor" if dataset == "actesparcs" else guess_setting(addr.get("adreca_nom"), title),
            category=category or guess_category(title, desc),
            tags=sorted({t.lower() for t in tipus}),
            url=e.get("acte_url") or e.get("url_general"),
            image=(e.get("imatge") or [None])[0],
        )
        rec.audience_hint, rec.audience_reasons = _audience(public)
        yield rec


# ---------------------------------------------------------------- places

PARK_KEEP = re.compile(r"centres_i_punts_dinf|equipaments_deducacio|area_de_lleure|arees_de_lleure|"
                       r"centres_dinformacio|museus|ecomuseus|aules_de_natura", re.I)


def fetch_places(dataset: str, key: str, category: str, ctx: Context):
    data = fetch_json(f"{API}/{dataset}/format/json/pag-ini/1/pag-fi/5000")
    for e in data.get("elements") or []:
        cats = e.get("categoria") or []
        if dataset == "parcsequipaments_ca" and not any(PARK_KEEP.search(c) for c in cats):
            continue
        name = clean_text(e.get("adreca_nom"))
        if not name:
            continue
        addr = e.get("grup_adreca") or {}
        muni = e.get("rel_municipis") if isinstance(e.get("rel_municipis"), dict) else {}
        lat, lon = _latlon(e.get("localitzacio") or addr.get("localitzacio"))
        rec = Record(
            id=f"{key}:{e['punt_id']}",
            source=key,
            type="place",
            title=name,
            description=clean_text(e.get("descripcio"), 600),
            recurrence=clean_text(e.get("horaris"), 300),
            venue=name,
            address=clean_text(addr.get("adreca")),
            municipality=muni.get("municipi_nom") or addr.get("municipi_nom"),
            ine=muni.get("ine"),
            lat=lat, lon=lon,
            setting="indoor" if category == "museu" else "outdoor",
            category=category,
            tags=sorted({c for c in cats if not c.startswith(("montseny", "garraf"))})[:6],
            url=e.get("url_general"),
            image=(e.get("imatge") or [None])[0] if isinstance(e.get("imatge"), list) else e.get("imatge"),
        )
        rec.audience_hint, rec.audience_reasons = 0.7, ["lloc generalista"]
        yield rec


def _src(dataset, key, name, type_, fetch):
    return Source(
        key=key, name=name, publisher="Diputació de Barcelona",
        licence=CC_BY_4[0], licence_url=CC_BY_4[1],
        dataset_url=f"https://dadesobertes.diba.cat/datasets/{dataset}",
        type=type_, fetch=fetch,
    )


SOURCES = [
    _src("actesbiblioteques_ca", "diba-biblioteques", "Biblioteques: agenda d'activitats", "event",
         partial(fetch_agenda, "actesbiblioteques_ca", "diba-biblioteques")),
    _src("escenari", "diba-escenari", "Teatres i auditoris: agenda (Escenari)", "event",
         partial(fetch_agenda, "escenari", "diba-escenari")),
    _src("actesmuseus", "diba-museus-agenda", "Museus: agenda d'activitats", "event",
         partial(fetch_agenda, "actesmuseus", "diba-museus-agenda")),
    _src("actesparcs", "diba-parcs-agenda", "Parcs naturals: agenda d'activitats", "event",
         partial(fetch_agenda, "actesparcs", "diba-parcs-agenda")),
    _src("actesturisme_ca", "diba-turisme", "Turisme: agenda d'activitats", "event",
         partial(fetch_agenda, "actesturisme_ca", "diba-turisme")),
    _src("museus", "diba-museus", "Xarxa de Museus Locals", "place",
         partial(fetch_places, "museus", "diba-museus", "museu")),
    _src("parcsequipaments_ca", "diba-parcs-equipaments", "Parcs naturals: equipaments", "place",
         partial(fetch_places, "parcsequipaments_ca", "diba-parcs-equipaments", "espai-natural")),
]
