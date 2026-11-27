"""Generalitat evergreen places: beaches (83qv-sib8 + coords from 4baz-cjv2), Equipaments de
Catalunya (8gmd-gz7i, family-relevant categories), and positive-parenting resources (9wjp-sjq5).
"""
from __future__ import annotations

import re

from rapidfuzz import fuzz

from ..http import soql
from ..schema import Record, clean_text, fold, to_float
from . import LICENCE_CAT, Context, Source

# ---------------------------------------------------------------- beaches


def _beach_key(name: str) -> str:
    s = fold(name)
    s = re.sub(r"^(platja|platges|cala|playa)\s+(de\s+les|de\s+la|dels|del|de|d')?\s*", "", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def fetch_platges(ctx: Context):
    beaches = soql("83qv-sib8", "SELECT ide_platja, ide_municipi, des_nom_platja ORDER BY ide_platja")
    # Beach-status reports carry coordinates. NB: coordenada_x is LATITUDE, coordenada_y LONGITUDE.
    status = soql(
        "4baz-cjv2",
        "SELECT municipi_codimunicipi, platja, coordenada_x, coordenada_y "
        "GROUP BY municipi_codimunicipi, platja, coordenada_x, coordenada_y "
        "ORDER BY municipi_codimunicipi, platja",
    )
    by_muni: dict[str, list[tuple[str, float, float]]] = {}
    for s in status:
        lat, lon = to_float(s.get("coordenada_x")), to_float(s.get("coordenada_y"))
        if lat and lon:
            by_muni.setdefault(s["municipi_codimunicipi"][:5], []).append((_beach_key(s["platja"]), lat, lon))

    for b in beaches:
        name = clean_text(b.get("des_nom_platja"))
        if not name:
            continue
        ine = b["ide_municipi"][:5]
        key = _beach_key(name)
        best = max(((fuzz.token_set_ratio(key, k), lat, lon) for k, lat, lon in by_muni.get(ine, [])),
                   default=(0, None, None))
        lat, lon = (best[1], best[2]) if best[0] >= 85 else (None, None)
        rec = Record(
            id=f"platges-cat:{b['ide_platja']}",
            source="platges-cat",
            type="place",
            title=name,
            ine=ine,
            lat=lat, lon=lon,
            free=True, setting="outdoor", category="platja",
            url="https://analisi.transparenciacatalunya.cat/d/83qv-sib8",
        )
        rec.audience_hint, rec.audience_reasons = 0.7, ["lloc generalista"]
        yield rec


# ---------------------------------------------------------------- Equipaments de Catalunya

# categoria prefix -> (our category, setting)
EQUIP_CATS = [
    ("Cultura|Museus, col·leccions i centres d'interpretació", "museu", "indoor"),
    ("Cultura|Biblioteques", "biblioteca", "indoor"),
    ("Medi ambient|Parcs naturals", "espai-natural", "outdoor"),
    ("Medi ambient|Espais naturals", "espai-natural", "outdoor"),
    ("Turisme|Albergs de joventut", "allotjament", "indoor"),
    ("Esports. Lleure|Instal·lacions esportives|Piscina a l'aire lliure", "piscina", "outdoor"),
    ("Esports. Lleure|Instal·lacions esportives|Piscina coberta", "piscina", "indoor"),
    ("Esports. Lleure|Instal·lacions esportives|Rocòdrom", "equipament-esportiu", "indoor"),
]


def fetch_equipaments(ctx: Context):
    where = " OR ".join(f"categoria like '%{p.replace(chr(39), chr(39) * 2)}%'" for p, _, _ in EQUIP_CATS)
    rows = soql("8gmd-gz7i", f"SELECT * WHERE {where} ORDER BY idequipament")
    for r in rows:
        cat = r.get("categoria") or ""
        match = next(((c, s) for p, c, s in EQUIP_CATS if p in cat), None)
        if not match:
            continue
        name = clean_text(r.get("nom"))
        if not name:
            continue
        street = " ".join(filter(None, [r.get("via"), r.get("num")])).strip()
        rec = Record(
            id=f"equipaments-cat:{r['idequipament']}",
            source="equipaments-cat",
            type="place",
            title=name,
            venue=name,
            address=street or None,
            municipality=r.get("poblacio"),
            ine=(r.get("codi_municipi") or "").zfill(5)[:5] or None,
            comarca=r.get("comarca"),
            lat=to_float(r.get("latitud")), lon=to_float(r.get("longitud")),
            setting=match[1],
            category=match[0],
            tags=[cat.split("|")[-2].lower()] if cat.count("|") >= 2 else [],
            url=_web(r.get("web")),
            last_updated=r.get("data_modificacio"),
        )
        rec.audience_hint, rec.audience_reasons = 0.7, ["lloc generalista"]
        yield rec


def _web(u) -> str | None:
    if isinstance(u, dict):  # Socrata "url"-typed columns come as {"url": "..."}
        u = u.get("url")
    if not u:
        return None
    u = str(u).strip()
    return u if u.startswith("http") else f"https://{u}"


# ---------------------------------------------------------------- positive parenting


def fetch_crianca(ctx: Context):
    rows = soql("9wjp-sjq5", "SELECT * ORDER BY id_recurs")
    for r in rows:
        name = clean_text(r.get("nom_recurs"))
        if not name:
            continue
        rec = Record(
            id=f"crianca:{r['id_recurs']}",
            source="crianca",
            type="place",
            title=name,
            description=clean_text(r.get("tipus_de_recursos_i_programes"), 600),
            address=clean_text(r.get("adre_a")),
            municipality=r.get("municipi"),
            comarca=r.get("comarca"),
            lat=to_float(r.get("latitud")), lon=to_float(r.get("longitud")),
            setting="indoor",
            category="suport-families",
            url=_web(r.get("web_del_recurs")),
        )
        rec.audience_hint, rec.audience_reasons = 0.7, ["recurs de suport a famílies"]
        yield rec


def _src(key, name, dept, dataset_id, fetch):
    return Source(
        key=key, name=name, publisher=f"Generalitat de Catalunya{', ' + dept if dept else ''}",
        licence=LICENCE_CAT[0], licence_url=LICENCE_CAT[1],
        dataset_url=f"https://analisi.transparenciacatalunya.cat/d/{dataset_id}",
        type="place", fetch=fetch,
    )


SOURCES = [
    _src("platges-cat", "Platges de Catalunya (+ coordenades de l'Estat de les platges)", "", "83qv-sib8", fetch_platges),
    _src("equipaments-cat", "Equipaments de Catalunya", "", "8gmd-gz7i", fetch_equipaments),
    _src("crianca", "Recursos en criança positiva a Catalunya", "Departament de Drets Socials i Inclusió", "9wjp-sjq5", fetch_crianca),
]
