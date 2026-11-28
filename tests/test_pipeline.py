from pipeline.classify import Classifier
from pipeline.dedup import dedupe
from pipeline.geo import Muni, Municipalities, display_name
from pipeline.schema import Record, fix_shouting, parse_age, parse_dt


def ev(title, source="a", start="2026-12-05T18:00:00+01:00", ine="08019", **kw):
    return Record(id=f"{source}:{title}", source=source, type="event", title=title,
                  start=start, ine=ine, **kw)


# ---------------------------------------------------------------- ages

def test_parse_age_variants():
    assert parse_age("Per a infants de 3 a 6 anys") == (3, 6)
    assert parse_age("Edat recomanada: a partir de 6 anys") == (6, None)
    assert parse_age("Per a nens i nenes fins a 5 anys") == (0, 5)
    assert parse_age("Espectacle +4 anys") == (4, None)
    assert parse_age("Activitat per a nadons") == (0, 2)
    assert parse_age("Concert de 20 a 22 h") == (None, None)
    # Restriction, not a kids' range (regression: adult stand-up show)
    assert parse_age("Espectacle no recomanat per a menors de 13 anys") == (13, None)


def test_parse_dt_midnight_is_all_day():
    iso, all_day = parse_dt("2026-12-05T00:00:00.000")
    assert all_day and iso.startswith("2026-12-05T00:00:00")
    iso, all_day = parse_dt("2026-12-05 17:30:00")
    assert not all_day and iso == "2026-12-05T17:30:00+01:00"


# ---------------------------------------------------------------- classifier

def test_explicit_kid_audience_publishes():
    c = Classifier()
    r = ev("Concert de Nadal", audience_hint=0.9, audience_reasons=["public:Infants"])
    c.score(r)
    assert c.bucket(r) == "publish"


def test_keywords_publish_contacontes():
    c = Classifier()
    r = ev("Hora del conte: La rínxols d'or")
    c.score(r)
    assert c.bucket(r) == "publish"


def test_adult_show_with_teen_age_is_not_published():
    """Regression: BCN tagged a stand-up show '13 anys' + 'petit' + 'màgia'."""
    c = Classifier()
    r = ev("Espectacle Acojonado", description="Ser el petit de quatre germans... màgia",
           age_min=13, age_max=13)
    c.score(r)
    assert c.bucket(r) != "publish"


def test_plain_conte_in_adult_play_is_not_enough():
    c = Classifier()
    r = ev("Espectacle Sala 6", description="Un conte sobre la bogeria")
    c.score(r)
    assert c.bucket(r) != "publish"


def test_adults_price_list_is_not_negative():
    c = Classifier()
    r = ev("Passejada familiar pel parc", price="Adults: 4 euros / Infants 2 euros")
    c.score(r)
    assert not any(x.startswith("-") for x in r.relevance_reasons)


# ---------------------------------------------------------------- dedup

def test_dedup_merges_same_event_across_sources():
    a = ev('Espectacle familiar "El fil invisible"', source="bcn-agenda", lat=41.4, lon=2.1,
           geo_precision="exact")
    b = ev("El fil invisible", source="agendacat", image="https://x/img.jpg")
    out = dedupe([a, b])
    assert len(out) == 1
    assert out[0].source == "bcn-agenda"
    assert out[0].also_in == ["agendacat:El fil invisible"]
    assert out[0].image == "https://x/img.jpg"  # gap filled from the duplicate


def test_dedup_keeps_different_days_and_same_source():
    a = ev("Hora del conte", source="diba-biblioteques")
    b = ev("Hora del conte", source="diba-biblioteques")  # same source: two sessions/libraries
    c = ev("Hora del conte", source="agendacat", start="2026-12-06T18:00:00+01:00")
    assert len(dedupe([a, b, c])) == 3


def test_same_native_id_at_two_venues_gets_unique_ids():
    from pipeline.build import disambiguate_ids
    a = ev("Concert", source="agendacat", venue="Antic Casino")
    b = ev("Concert", source="agendacat", venue="Castell de Benedormiens")
    c = ev("Altre", source="agendacat")
    disambiguate_ids([a, b, c])
    assert a.id == "agendacat:Concert@antic-casino"
    assert b.id == "agendacat:Concert@castell-de-benedormiens"
    assert c.id == "agendacat:Altre"  # unique ids are left alone


# ---------------------------------------------------------------- geo

def test_municipality_lookup_variants():
    m = Municipalities([
        Muni("08088", display_name("Garriga, la"), "Vallès Oriental", 41.68, 2.28),
        Muni("17118", display_name("Palamós i Sant Joan"), "Baix Empordà", 41.85, 3.13),
        Muni("17062", display_name("Escala, l'"), "Alt Empordà", 42.12, 3.13),
    ])
    assert m.lookup(name="la-garriga").ine == "08088"
    assert m.lookup(name="palamos").ine == "17118"
    assert m.lookup(name="l escala").name == "l'Escala"
    assert m.lookup(ine="080884").name == "la Garriga"  # 6-digit Idescat code


def test_fix_shouting_titles():
    assert fix_shouting("BIBLIOTECA DE LA FUNDACIÓ RAFAEL MASÓ") == "Biblioteca de la Fundació Rafael Masó"
    assert fix_shouting("BIBLIOTECA DE L’INSTITUT D’ESTUDIS NAHMÀNIDES") == "Biblioteca de l’Institut d’Estudis Nahmànides"
    assert fix_shouting("HORA DEL CONTE: L'ESTEL") == "Hora del Conte: l'Estel"
    assert fix_shouting("ESTÀSON-Per a infants de 6 a 8 anys.") == "ESTÀSON-Per a infants de 6 a 8 anys."  # mixed case kept


def test_brand_categories():
    from pipeline.brand import BrandCategories
    b = BrandCategories()
    assert b.assign(ev("Titelles al parc", category="titelles")) == "cultura"
    assert b.assign(ev("Hora del conte", category="contes")) == "tallers"
    assert b.assign(ev("Ruta pel Montseny", category="visita")) == "natura"
    assert b.assign(ev("Visita guiada al Museu", category="visita")) == "cultura"
    assert b.assign(ev("Concert de Nadal", category="nadal")) == "cultura"
    assert b.assign(ev("Fira de Nadal", category="nadal")) == "festes"
    assert b.assign(ev("Trobada 'Las Kellys'", category="altres")) is None
