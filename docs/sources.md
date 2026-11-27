# Fonts de dades — Plans amb Nens

Verified live on **2026-11-27** by fetching each endpoint and querying its contents.
"Kid-relevant" counts are for **upcoming** items (end date ≥ 2026-11-27) unless stated,
measured with the explicit audience/age field where one exists, otherwise with a first-pass
keyword regex (`infantil|familiar|nens|canalla|petits|contacontes|titelles|N a M anys|…`).
They are estimates to rank sources, not final numbers.

## Licences at a glance

| Publisher | Licence | Reuse OK? | Obligations |
|---|---|---|---|
| Generalitat (analisi.transparenciacatalunya.cat) | [Llicència oberta d'ús d'informació – Catalunya](https://administraciodigital.gencat.cat/ca/dades/dades-obertes/informacio-practica/llicencies/) (Socrata shows it as "See Terms of Use") | ✅ yes, incl. commercial | Cite the source, don't distort meaning, show last-update date |
| Diputació de Barcelona (do.diba.cat) | CC BY 4.0 (declared in every API response) | ✅ | Attribution |
| Ajuntament de Barcelona (CKAN) | CC BY 4.0 | ✅ | Attribution |
| Ajuntament de Girona (CKAN) | CC BY ("Condicions de reproducció") | ✅ | Attribution |
| Ajuntament de Terrassa | — | (dropped, see below) | — |

**No source blocks reuse.** Two caveats:

1. ⚠️ **Images**: the licences cover the *data*. Event images (Agenda Cultural, DIBA, BCN) are
   supplied by organisers and may carry third-party rights. Plan: hotlink the image URL with
   the source attribution beside it, and never re-host or crop it. If in doubt, show no image.
2. ⚠️ **Personal data**: the tourism register (`t2h3-cgys`) includes owner names and NIF/CIF of
   individuals (`nom_del_titular`, `primer_cognom`, `cif`…). The adapter must **drop those
   fields**. We only need the establishment name, type and location.

---

## ✅ KEEP — Events

### 1. Agenda Cultural de Catalunya — `rhpv-yr4f` ⭐ core source
- **URL**: https://analisi.transparenciacatalunya.cat/resource/rhpv-yr4f.json (SODA)
- **Your note was slightly off**: "per localitzacions" is **not** a locations-metadata table.
  It is the full event feed with the venue fields (address, lat/lon, municipality,
  comarca) attached. The companion **`2n2k-gg9s` "per organitzadors"** holds the same events
  (same `codi`) with organiser fields instead of venue fields. 1,376 vs 1,405 upcoming rows.
  → Use `rhpv-yr4f` as the primary. `2n2k-gg9s` adds only organiser name/contact, so it's not
  worth a second adapter for v1.
- **Update**: continuous (data refreshed today). Format: JSON/CSV/GeoJSON via SODA.
- **Size**: 69,586 rows total, **1,405 upcoming**.
- **Kid signal**: explicit category tag `agenda:categories/infantil` → **304 upcoming**. Many
  descriptions also contain "Edat recomanada: A partir de N anys", so age can be parsed.
- **Fields**: `codi`, `denominaci` (title), `subt_tol`, `descripcio`, `data_inici`, `data_fi`,
  `horari`, `gratuita`, `entrades`, `tags_categor_es`, `tags_mbits`, `espai`, `adre_a`,
  `municipi`, `comarca`, `latitud`, `longitud`, `imatges`, `url`, `urlactivitat`, `permanent`.
- **SoQL**: `WHERE data_fi >= '<today>'`.

### 2. DIBA — Biblioteques: agenda (`actesbiblioteques_ca`) ⭐
- **URL**: `https://do.diba.cat/api/dataset/actesbiblioteques_ca/format/json/camp-data_fi-greaterequal/<YYYY-MM-DD>/pag-ini/1/pag-fi/5000`
- API filter operators (from the API's own error message): `equals, like, lower, lowerequal,
  greater, greaterequal, ornull`. Without a filter the API returns oldest-first from 2014.
- **Update**: daily (`freq_actualitzacio: 1`, modified today). Province of Barcelona only.
- **Upcoming**: 1,389. **Kid-relevant: 489** (field `public` ∈ `Infants`, `Familiar`,
  `Nadons`, plus keywords). Many are *Hora del conte*.
- **Fields**: `acte_id`, `titol`, `data_inici`, `data_fi`, `descripcio` (HTML), `imatge[]`,
  `acte_url`, `grup_adreca{adreca_nom, adreca, municipi_nom, localitzacio "lat,lon"}`,
  `rel_municipis{ine, grup_comarca}`, `tipus[]`, `public[]`, `preu`, `inscripcio`.
- 98% have coordinates.

### 3. DIBA — Teatres i auditoris (`escenari`)
- Same API and shape. Upcoming: 296. **Kid-relevant: 93** (`public: Familiar`).
  `preu` is numeric-ish (`"0.0"`, `"10-12"`). 87% have coordinates.

### 4. DIBA — Museus: agenda (`actesmuseus`)
- Same API and shape. Upcoming: only 60 (smaller network). **Kid-relevant: 23**
  (`public` has `Famílies`, `Nens/Nenes`).

### 5. DIBA — Parcs naturals: agenda (`actesparcs`)
- Same API and shape. Upcoming: 107. `public` is **always empty**, so kid relevance relies on
  keywords: **21**. Many guided walks have "Adults X € / Infants Y €" prices, a useful
  family signal. Only 51% have coordinates; geocode the rest via `rel_municipis`.

### 6. DIBA — Turisme: agenda (`actesturisme_ca`) — this is the "tourism activity agenda"
- Same API and shape. Upcoming: 374, all with coordinates. `public`/`tipus` empty →
  keywords: **65**. Fires, guided routes and markets in Barcelona province.

### 7. Barcelona — Agenda diària (`agenda-diaria`) + Agenda cultural (`agenda-cultural`) ⭐
- **URLs**: CKAN resources `opendatabcn_agenda.json` (≈200 MB) and
  `opendatabcn_agenda-cultural.json` (≈200 MB). The package `metadata_modified`/
  `last_modified` dates say 2021–2023 but **the files are regenerated daily**: record
  `modified` max is 2026-11-25/26. Don't trust CKAN dates for freshness.
- **Overlap**: 4,868 + 5,371 records, 2,372 shared `register_id` → **union 7,889**. Treat them
  as one source deduped by `register_id`.
- **Upcoming**: 4,345 (agenda) / 5,134 (cultural).
- **Kid signal (explicit)**: `secondary_filters_data` tree
  `Agenda >> Nens i nenes: activitats [>> Activitats familiars]` → **981 + 395 upcoming**, and
  age bands `Activitats culturals per infants >> de 0 a 4 anys / de 9 a 12 anys…`.
- **Gotchas**: `location_4326` is stored **[lat, lon]** (reverse of GeoJSON); `body` is HTML;
  `tickets_data` gives `Lliure`/`Pagament`/`Inscripcions` (free flag). Files are large, so
  stream-parse in CI (ijson) or accept ~1 GB RAM.
- There is also `opendatabcn_agenda-ampliada-csv.csv` (350 MB, UTF-16, flattened). Not needed.

### 8. Barcelona — Agenda d'activitats esportives (`agenda-activitats-esportives`)
- 129 records, 88 upcoming; mostly pro matches (FC Barcelona…). 107/129 are already in
  `agenda-diaria`. **Kid-relevant: ~8**. Low value; kept as a cheap extra feed in the same BCN
  adapter.

### 9. Calendari fires de Catalunya — `vm32-przc`
- **Update**: variable (modified 2026-11-24). Rows: 846; **468 upcoming** (to Dec 2027).
- **Fields**: `nom`, `municipi`, `codi_municipi_idescat`, `comarca`, `data_inici`, `data_fi`,
  `dates_a_confirmar`, `sector`, `oferta`, `p_gina_web`, `mbit`. **No coordinates** → geocode
  by INE code.
- **Kid relevance**: not tagged. Fires are generally family-friendly outings but not
  child-specific. Score them as `family-ok` (medium) via `sector` (e.g. Nadal, joguines,
  alimentació, artesania) + keywords. Exclude pure trade shows (`sector` professional/B2B).

### 10. Festes locals — `b4eh-r8up` → derived "festa major" hints
- **Update**: yearly. 2026 rows: 2,794 = **2 local holidays × ~1,398 municipalities/nuclis**.
  **2027 not published yet** (typically appears in December/January). The adapter must handle
  "no data for next year".
- **Fields**: `any_calendari`, `data`, `ajuntament_o_nucli_municipal`, `codi_municipi_ine`,
  `festiu`.
- ⚠️ **Caveat**: a local holiday is *usually* the festa major or the patron saint's day, but not
  always (e.g. Monday after Easter, fair days). Label it honestly in the UI as
  *"Festa local — possible festa major"*, type `event`, category `festa`, low-medium
  relevance, no description. Useful as a calendar layer, not a headline item.

## ✅ KEEP — Places (evergreen)

### 11. Barcelona — Àrees de jocs infantils (`culturailleure-espaisinfantils`) ⭐
- **URL**: CKAN resource `AreesJocsInfantils.json` (11 MB). CC BY 4.0, weekly.
- 3,970 play **elements** grouped into **626 play areas** (`espai_verd_nom`, address, district).
- **Explicit age**: `area_joc_tipus_edat_nom` ∈ `FINS A 5 ANYS` (889), `DE 6 A 12 ANYS` (1,250),
  `MIXTA` (1,724), `MAJORS DE 12 ANYS` (4) → aggregate per area to age_min/age_max.
- Element types (`MULTIJOC`, `GRONXADOR`, `BALANCÍ`…) → "what's there" tags. Coordinates in
  WGS84.

### 12. Barcelona — Patis escolars oberts (`patis-escolars`)
- 88 records, all current (term Oct 2026 → Jun/Aug 2027), all tagged
  `Nens i nenes >> Patis oberts`, 21 `Patis bressol` (for under-3s). Has `timetable` (opening
  hours). Agenda-format JSON, same parser as #7. Modelled as a **place** with recurrence.

### 13. Barcelona — Equipaments de cultura i lleure (`equipament-cultura-i-lleure`)
- 2,426 records (modified 2026-11-25). Useful subsets via `secondary_filters_data`:
  `Espais de joc per a infants` (941, overlaps #11, so prefer #11 for play areas),
  `Parcs i jardins` (358), museums, libraries. Filter to family categories in the adapter.

### 14. Barcelona — Platges (`np-platges`) and Piscines (`np-piscines`)
- 12 beaches and 128 pools, with coordinates, CC BY 4.0. Small but accurate for BCN.

### 15. Platges de Catalunya — `83qv-sib8` + coordinates from `4baz-cjv2`
- `83qv-sib8`: 597 beaches but **only 3 columns** (`ide_platja`, `ide_municipi`,
  `des_nom_platja`). **No coordinates, no services.** Last updated 2025-09-25.
- **Added**: `4baz-cjv2` "Estat de les platges" (lifeguard daily reports, seasonal; last
  2026-08-31). It has coordinates for 325 beach codes (⚠️ `coordenada_x` is latitude and
  `coordenada_y` is longitude). Exact normalised name + municipality join matches 181/597;
  fuzzy matching will add more; the rest fall back to the municipality centroid
  (flagged `geo_precision: municipality`).

### 16. Equipaments de Catalunya — `8gmd-gz7i` ⭐ (added)
- 33,573 facilities, updated daily, all geolocated. Generalitat-wide directory.
- Family-relevant categories: `Museus, col·leccions i centres d'interpretació` (612),
  `Biblioteques` (898), `Espais escènics` (884), `Cinemes` (135), `Albergs de joventut` (42),
  `Parcs naturals` (8), `Piscina a l'aire lliure` (425 + combos), `Piscina coberta`,
  `Rocòdrom` (47). Filter by `categoria` prefix in the adapter.

### 17. DIBA — Museus (`museus`) and Parcs naturals: equipaments (`parcsequipaments_ca`) (added)
- `museus`: 170 local museums with **weekly opening hours** (summer/winter per day), coordinates.
- `parcsequipaments_ca`: 661 facilities across the DIBA park network. Keep
  `centres_i_punts_dinformacio`, `equipaments_deducacio_ambiental`, picnic/leisure areas;
  drop `restaurant`, `productors`, `aparcament`.

### 18. CEEC — Cens d'Equipaments Esportius — `5zd6-bk6r` (installations) + `edxn-ww2s` (spaces)
- 20,686 installations / 72,830 spaces, geolocated. Last updated 2025-01-31 (census, slow).
- Mostly not kid-specific. Worth keeping a narrow subset: `Circuit Pump Track` (25),
  `Rocòdrom`/`Rocòdrom búlder` (471), `Vas recreatiu` (recreational pools, 4,168), and
  installations with `nat`/`iti` (natural areas/itineraries).
- ⚠️ **Data quality**: in `edxn-ww2s` the columns after `tipus_d_espai` are **shifted by
  one** (`llarg` contains "A l'aire lliure", `ample` contains "En servei", `estat_de_servei`
  contains the activity…). The adapter must remap them. Low priority, v1.1.

### 19. Allotjaments turístics — `t2h3-cgys` (campsites, rural, youth hostels)
- 112,271 rows, updated 2026-11-24, but 104,066 are tourist flats (HUT), which we'll exclude.
  Keep `Càmpings` (352) and possibly `Turisme rural` (2,814). **No coordinates** → geocode to
  municipality. ⚠️ Drop personal-data columns (see top). Medium-low value; v1.1.

### 20. Girona — Jocs infantils (`jocs-infantils`) (added)
- https://cdn.girona.cat/umat/Jocs_infantils.csv. 121 points; only type (`JI` = play area,
  or healthy park) + coordinates, **no names**. Last updated 2020-05. Evergreen; show as
  "Zona de jocs infantils (Girona)".

### 21. Girona — Equipaments culturals (`equipaments-culturals`) (added)
- 24 municipal cultural venues with hours, price and coordinates. Small; cheap to add.

### 22. Reference — Municipis Catalunya Geo — `9aju-tpwc` ⭐
- 949 municipalities: `codi` (6-digit INE+DC), `nom`, `codi_comarca`, `nom_comarca`, `latitud`,
  `longitud`. Updated 2026-09-29. Used for geocoding fallback and comarca lookup.
  Note: festes locals uses `codi_municipi_ine` (5-digit), BCN/DIBA use 5-digit INE, Generalitat
  uses 6-digit. Normalise on the **5-digit INE code**.

### 23. Recursos en criança positiva — `9wjp-sjq5`
- 669 resources, semestral (last 2026-06-11), geolocated. These are **parenting support
  services** (SOAF, family programmes), not leisure plans. Keep as a separate low-key
  category `suport-families` in Places, off by default in filters. Your call: drop it if you
  want the site to be leisure-only.

---

## ❌ DROPPED

| Source | Why |
|---|---|
| **Terrassa — agenda d'activitats** (opendata.terrassa.cat) | Effectively **dead**. The portal is behind a Cloudflare browser challenge (HTTP 403 for scripts). The direct CSV link still downloads, but contains **57 events, the latest on 2024-11-19, last published 2024-07-02**. Nothing current. |
| **DIBA — `agendageneral_ca`** | Alive, but it's the Diputació's **corporate agenda** (meetings, webinars, training for municipal staff). 43/1,057 weak keyword hits, none real family plans. |
| **Activitats d'Educació en el Lleure — `3b2j-rg3e`** | Alive (2025 data published 2026-02), but these are casals/colònies **reported after the fact** by organisers: 11k rows/year with participant counts, no contact, no booking, no URL, and published with a year's delay. Not usable as upcoming plans. (Could feed a future "who runs casals near me" directory, but out of scope.) |
| **Activitats de lleure per a menors de 18 anys — `iiu4-a8km`** (found in sweep) | 9 rows of **aggregate yearly statistics** per school year. Not plans. |
| **Espais Naturals de protecció especial — `axtb-wxcs`** | 104 names + type, **no geometry, no municipality**. Can't be placed on a map. PEIN polygons aren't on Socrata (they're a shapefile on the territori GIS portal). For v1, natural spaces come from #16 (`Parcs naturals`), #17 (DIBA park facilities) and DIBA park events. PEIN polygons = possible v2 map layer. |
| **Girona — Piscines** | Census of 1,269 **private** pool footprints from aerial imagery. Not public pools. |
| **Agenda cultural per organitzadors — `2n2k-gg9s`** | Not dead; same events as #1 without venue data. Redundant for v1. |
| **DIBA — Qualitat aigua fonts naturals** (found in sweep) | 2021 static file, water-quality lab results. Not a plan. |

## Additional sources found (summary)
Added from the datos.gob.es / Girona sweep: `4baz-cjv2` (beach coordinates), `8gmd-gz7i`
(Equipaments de Catalunya), DIBA `museus` + `parcsequipaments_ca`, Girona `jocs-infantils` +
`equipaments-culturals`, BCN `np-platges` + `np-piscines`.

## Known gaps (found while building the adapters)
- **Agenda Cultural has no per-event page URL.** `url` is the *venue* website (72% of
  upcoming rows), `urlactivitat` is always empty, and the agenda's own page URLs couldn't be
  derived from `codi`. Records link to the venue site, or the Agenda Cultural home page.
- **Municipality names**: the reference table uses current official names ("Palamós i Sant
  Joan", "la Ràpita", "Castell d'Aro, Platja d'Aro i s'Agaró") that agendas don't use. Handled
  with aliases plus a nearest-municipality fallback when a record has exact coordinates.
- **BCN "Activitats culturals per infants >> + 12 anys"** tags adult shows. It is not
  treated as a kid signal.
- **Fires**: 83 in the 90-day window, but only 4 pass the threshold on their own (the
  Christmas/toy fairs); 53 are borderline. Review `borderline.csv` and tune the rules.

## Open questions for you
1. Keep **criança positiva** (support services) or leisure only?
2. CEEC and the tourism register are scoped as **v1.1**. OK to ship v1 without them?
3. Festes locals: OK with the "possible festa major" wording, given the data can't confirm it?
