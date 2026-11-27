// Client-side filtering, rendering and map for the Plans (events) and Llocs (places) pages.
import { AGE_BANDS, ageLabel, addDays, catIcon, catLabel, dayLabel, madridToday, weekend, whenLabel } from "../lib/labels";

interface Slim {
  s: string; t: string; st: string | null; en: string | null; ad: boolean;
  v: string | null; m: string | null; c: string | null; la: number | null; lo: number | null;
  gp: "exact" | "municipality" | null; a0: number | null; a1: number | null; f: boolean | null;
  se: "indoor" | "outdoor" | "mixed" | null; k: string; im: string | null;
  _d?: number; // distance in km, set when "a prop meu" is on
}

interface State {
  date: "tot" | "avui" | "cap" | "dia";
  day: string;
  age: string;
  cat: string;
  comarca: string;
  muni: string;
  radius: string;
  setting: string;
  free: boolean;
  rain: boolean;
  near: boolean;
  view: "list" | "map";
}

const PAGE = 12;
const DEFAULTS: State = {
  date: "tot", day: "", age: "", cat: "", comarca: "", muni: "", radius: "10",
  setting: "", free: false, rain: false, near: false, view: "list",
};

const cap1 = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
const esc = (s: unknown) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

function km(a: [number, number], b: [number, number]) {
  const R = 6371, rad = Math.PI / 180;
  const dLat = (b[0] - a[0]) * rad, dLon = (b[1] - a[1]) * rad;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a[0] * rad) * Math.cos(b[0] * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

/** Does the event happen on `day` (YYYY-MM-DD)? Dates in the data are Madrid-local ISO strings. */
const onDay = (i: Slim, day: string) => !!i.st && i.st.slice(0, 10) <= day && (i.en ?? i.st).slice(0, 10) >= day;
const startsOn = (i: Slim, day: string) => !!i.st && i.st.slice(0, 10) === day;

export async function initExplorer(root: HTMLElement) {
  const mode = root.dataset.mode as "events" | "places";
  const base = root.dataset.base!;
  const munis: Record<string, string[]> = JSON.parse(root.dataset.munis || "{}");
  const optIn: string[] = JSON.parse(root.dataset.optin || "[]");
  const $ = <T extends Element>(sel: string) => root.querySelector<T>(sel)!;
  const results = $<HTMLElement>("[data-results]");
  const countEl = $<HTMLElement>("[data-count]");
  const geoStatus = $<HTMLElement>(".geo-status");
  const mapWrap = $<HTMLElement>("[data-mapwrap]");
  const form = $<HTMLFormElement>("form");
  const dayInput = root.querySelector<HTMLInputElement>('input[name="day"]');
  const today = madridToday();
  const [sat, sun] = weekend(today);

  let state: State = readUrl();
  let position: [number, number] | null = null;
  let items: Slim[] = [];
  const shown = new Map<string, number>(); // section id -> items shown ("Mostra'n més")

  try {
    items = await (await fetch(root.dataset.src!)).json();
  } catch {
    results.innerHTML = `<p class="empty">No s'han pogut carregar les dades. Torna-ho a provar més tard.</p>`;
    countEl.textContent = "";
    return;
  }

  // ------------------------------------------------------------ URL state
  function readUrl(): State {
    const p = new URLSearchParams(location.search);
    const s = { ...DEFAULTS };
    for (const k of Object.keys(DEFAULTS) as (keyof State)[]) {
      const v = p.get(k);
      if (v == null) continue;
      (s as any)[k] = typeof DEFAULTS[k] === "boolean" ? v === "1" : v;
    }
    s.near = false; // geolocation needs a fresh user gesture
    return s;
  }
  function writeUrl() {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries(state) as [keyof State, any][]) {
      if (k === "near" || v === DEFAULTS[k]) continue;
      p.set(k, typeof v === "boolean" ? (v ? "1" : "0") : v);
    }
    const qs = p.toString();
    history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
  }

  // ------------------------------------------------------------ controls
  function syncControls() {
    root.querySelectorAll<HTMLButtonElement>("[data-date]").forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.date === state.date)));
    if (dayInput) {
      dayInput.hidden = state.date !== "dia";
      dayInput.min = today;
      dayInput.value = state.day || today;
    }
    root.querySelectorAll<HTMLButtonElement>("[data-toggle]").forEach((b) =>
      b.setAttribute("aria-pressed", String(state[b.dataset.toggle as "near" | "free" | "rain"])));
    root.querySelectorAll<HTMLButtonElement>("[data-view]").forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.view === state.view)));
    for (const name of ["age", "cat", "comarca", "radius", "setting"] as const) {
      const el = form.elements.namedItem(name) as HTMLSelectElement;
      el.value = state[name];
    }
    const muniSel = form.elements.namedItem("muni") as HTMLSelectElement;
    const list = state.comarca ? munis[state.comarca] ?? [] : [];
    muniSel.innerHTML = `<option value="">Tots</option>` + list.map((m) => `<option>${esc(m)}</option>`).join("");
    muniSel.disabled = !state.comarca;
    muniSel.value = list.includes(state.muni) ? state.muni : "";
    // "Dia de pluja" is a shortcut for setting=indoor
    (form.elements.namedItem("setting") as HTMLSelectElement).disabled = state.rain;
  }

  function update(patch: Partial<State>) {
    state = { ...state, ...patch };
    shown.clear();
    syncControls();
    writeUrl();
    render();
  }

  root.querySelectorAll<HTMLButtonElement>("[data-date]").forEach((b) =>
    b.addEventListener("click", () => update({ date: b.dataset.date as State["date"], day: b.dataset.date === "dia" ? state.day || today : "" })));
  dayInput?.addEventListener("change", () => update({ day: dayInput.value }));
  root.querySelectorAll<HTMLButtonElement>("[data-toggle]").forEach((b) =>
    b.addEventListener("click", () => {
      const k = b.dataset.toggle as "near" | "free" | "rain";
      if (k === "near" && !state.near) return locate();
      update({ [k]: !state[k] });
    }));
  root.querySelectorAll<HTMLButtonElement>("[data-view]").forEach((b) =>
    b.addEventListener("click", () => update({ view: b.dataset.view as State["view"] })));
  form.addEventListener("change", (e) => {
    const t = e.target as HTMLSelectElement;
    if (!t.name || t.name === "day") return;
    const patch: Partial<State> = { [t.name]: t.value };
    if (t.name === "comarca") patch.muni = "";
    update(patch);
  });
  $<HTMLButtonElement>("[data-reset]").addEventListener("click", () => {
    position = null;
    geoStatus.hidden = true;
    update({ ...DEFAULTS, view: state.view });
  });

  function locate() {
    if (!("geolocation" in navigator)) {
      geoStatus.hidden = false;
      geoStatus.textContent = "El teu navegador no permet la geolocalització.";
      return;
    }
    geoStatus.hidden = false;
    geoStatus.textContent = "Buscant la teva ubicació…";
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        position = [pos.coords.latitude, pos.coords.longitude];
        geoStatus.textContent = `Mostrant plans a menys de ${state.radius} km. Pots canviar el radi a «Més filtres».`;
        update({ near: true, comarca: "", muni: "" });
      },
      () => {
        geoStatus.textContent = "No hem pogut obtenir la teva ubicació. Revisa els permisos del navegador.";
      },
      { enableHighAccuracy: false, timeout: 10000, maximumAge: 600000 },
    );
  }

  // ------------------------------------------------------------ filtering
  function filtered(): Slim[] {
    const band = AGE_BANDS.find((b) => b.id === state.age);
    const setting = state.rain ? "indoor" : state.setting;
    const radius = Number(state.radius);
    const out: Slim[] = [];
    for (const i of items) {
      if (state.cat ? i.k !== state.cat : optIn.includes(i.k)) continue;
      if (state.free && i.f !== true) continue;
      // Rainy-day mode is strict (indoor only); the "Interior" select also allows mixed venues.
      if (state.rain && i.se !== "indoor") continue;
      if (!state.rain && setting === "indoor" && !(i.se === "indoor" || i.se === "mixed")) continue;
      if (setting === "outdoor" && !(i.se === "outdoor" || i.se === "mixed")) continue;
      if (state.comarca && i.c !== state.comarca) continue;
      if (state.muni && i.m !== state.muni) continue;
      // Unknown ages stay in: every published item already passed the kid-relevance filter.
      if (band && (i.a0 != null || i.a1 != null) && ((i.a0 ?? 0) > band.max || (i.a1 ?? 99) < band.min)) continue;
      if (mode === "events") {
        if (state.date === "avui" && !onDay(i, today)) continue;
        if (state.date === "cap" && !(onDay(i, sat) || onDay(i, sun))) continue;
        if (state.date === "dia" && !onDay(i, state.day || today)) continue;
      }
      if (state.near && position) {
        if (i.la == null || i.lo == null) continue;
        i._d = km(position, [i.la, i.lo]);
        if (i._d > radius) continue;
      } else {
        delete i._d;
      }
      out.push(i);
    }
    if (state.near && position) out.sort((a, b) => a._d! - b._d!);
    return out;
  }

  /** Events first by "starts that day", then by time; long-running ones (exhibitions) last. */
  function sortForDay(list: Slim[], day: string) {
    return list.sort((a, b) =>
      Number(startsOn(b, day)) - Number(startsOn(a, day)) ||
      (state.near ? a._d! - b._d! : 0) ||
      (a.st ?? "").slice(11).localeCompare((b.st ?? "").slice(11)) ||
      a.t.localeCompare(b.t, "ca"));
  }

  // ------------------------------------------------------------ rendering
  function card(i: Slim) {
    const href = `${base}${mode === "events" ? "pla" : "lloc"}/${i.s}/`;
    const age = ageLabel(i.a0, i.a1);
    const where = [i.v, i.m].filter(Boolean).join(" · ");
    const badges = [
      age && `<span class="badge age">${esc(age)}</span>`,
      i.f === true && `<span class="badge free">Gratuït</span>`,
      i._d != null && `<span class="badge">${i._d < 1 ? "<1" : Math.round(i._d)} km</span>`,
      `<span class="badge">${esc(catLabel(i.k))}</span>`,
    ].filter(Boolean).join("");
    const when = mode === "events" ? `<span class="card-when">${esc(whenLabel(i.st, i.en, i.ad, today))}</span>` : "";
    const img = i.im
      ? `<img src="${esc(i.im)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()" style="width:100%;height:100%;object-fit:cover;border-radius:10px;position:absolute;inset:0">`
      : "";
    return `<li><a class="card" href="${href}">
      <div class="card-thumb" style="position:relative" aria-hidden="true">${esc(catIcon(i.k))}${img}</div>
      <div class="card-body">${when}
        <h3 class="card-title">${esc(i.t)}</h3>
        ${where ? `<span class="card-where">${esc(where)}</span>` : ""}
        <div class="badges">${badges}</div>
      </div></a></li>`;
  }

  function section(id: string, title: string, sub: string, list: Slim[]) {
    if (!list.length) return "";
    const n = shown.get(id) ?? PAGE;
    const more = list.length > n
      ? `<button type="button" class="btn secondary more" data-more="${id}">Mostra'n més (${list.length - n})</button>`
      : "";
    return `<h2 class="section-title">${esc(title)} <small>${sub ? `${esc(sub)} · ` : ""}${list.length}</small></h2>
      <ul class="grid">${list.slice(0, n).map(card).join("")}</ul>${more}`;
  }

  function render() {
    const list = filtered();
    const plural = (n: number, one: string, many: string) => `${n.toLocaleString("ca")} ${n === 1 ? one : many}`;
    countEl.textContent = mode === "events" ? plural(list.length, "pla", "plans") : plural(list.length, "lloc", "llocs");

    if (state.view === "map") {
      results.hidden = true;
      mapWrap.hidden = false;
      drawMap(list);
      return;
    }
    results.hidden = false;
    mapWrap.hidden = true;

    if (!list.length) {
      results.innerHTML = `<div class="empty"><p>No hem trobat cap ${mode === "events" ? "pla" : "lloc"} amb aquests filtres.</p>
        <button type="button" class="btn secondary" data-reset-inline>Esborra els filtres</button></div>`;
      results.querySelector("[data-reset-inline]")?.addEventListener("click", () => $<HTMLButtonElement>("[data-reset]").click());
      return;
    }

    let html = "";
    if (mode === "places") {
      html = section("all", state.near ? "A prop teu" : "Llocs", state.near ? "per distància" : "", list);
    } else if (state.date === "avui") {
      html = section("avui", "Avui", dayLabel(today), sortForDay(list, today));
    } else if (state.date === "cap") {
      // Each day lists everything happening that day (multi-day events appear in both).
      html = (today <= sat ? section("sat", cap1(dayLabel(sat)), "", sortForDay(list.filter((i) => onDay(i, sat)), sat)) : "") +
        section("sun", cap1(dayLabel(sun)), "", sortForDay(list.filter((i) => onDay(i, sun)), sun));
    } else if (state.date === "dia") {
      const d = state.day || today;
      html = section("dia", cap1(dayLabel(d)), "", sortForDay(list, d));
    } else {
      // Default view: each event appears once, in the first section it matches.
      const avui: Slim[] = [], cap: Slim[] = [], later: Slim[] = [];
      const weekendIsToday = today === sat || today === sun;
      for (const i of list) {
        if (onDay(i, today)) avui.push(i);
        else if (onDay(i, sat) || onDay(i, sun)) cap.push(i);
        else later.push(i);
      }
      later.sort((a, b) => (a.st ?? "").localeCompare(b.st ?? ""));
      html =
        section("avui", "Avui", dayLabel(today), sortForDay(avui, today)) +
        section("cap", weekendIsToday ? "La resta del cap de setmana" : "Aquest cap de setmana",
          `${dayLabel(sat)} i ${dayLabel(sun)}`, sortForDay(cap, sat)) +
        section("later", "Més endavant", `fins al ${dayLabel(addDays(today, 90))}`, later);
    }
    results.innerHTML = html;
    results.querySelectorAll<HTMLButtonElement>("[data-more]").forEach((b) =>
      b.addEventListener("click", () => {
        shown.set(b.dataset.more!, (shown.get(b.dataset.more!) ?? PAGE) + PAGE * 3);
        render();
      }));
  }

  // ------------------------------------------------------------ map (lazy-loaded)
  let map: any = null, cluster: any = null, L: any = null;
  async function drawMap(list: Slim[]) {
    if (!map) {
      try {
        L = (await import("leaflet")).default;
        (window as any).L = L; // markercluster expects a global L
        await import("leaflet.markercluster");
      } catch (err) {
        console.error("map failed to load", err);
        mapWrap.querySelector("#map")!.innerHTML =
          `<p class="empty">No s'ha pogut carregar el mapa. Torna-ho a provar o fes servir la llista.</p>`;
        return;
      }
      map = L.map("map", { scrollWheelZoom: true }).setView([41.7, 1.8], 8);
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      }).addTo(map);
    }
    map.invalidateSize();
    cluster?.remove();
    cluster = L.markerClusterGroup({ showCoverageOnHover: false, maxClusterRadius: 45 });
    const pts: [number, number][] = [];
    for (const i of list) {
      if (i.la == null || i.lo == null) continue;
      const approx = i.gp === "municipality";
      const icon = L.divIcon({
        className: "",
        html: `<div style="font-size:20px;line-height:30px;width:30px;height:30px;text-align:center;border-radius:50%;background:var(--surface);border:2px ${approx ? "dashed" : "solid"} var(--primary);box-shadow:0 1px 4px rgb(0 0 0/.3)">${esc(catIcon(i.k))}</div>`,
        iconSize: [30, 30],
        iconAnchor: [15, 15],
      });
      const href = `${base}${mode === "events" ? "pla" : "lloc"}/${i.s}/`;
      const when = mode === "events" ? `${esc(whenLabel(i.st, i.en, i.ad, today))}<br>` : "";
      cluster.addLayer(L.marker([i.la, i.lo], { icon, title: i.t }).bindPopup(
        `${when}<a href="${href}">${esc(i.t)}</a><br><span style="color:#666">${esc([i.v, i.m].filter(Boolean).join(" · "))}</span>${approx ? "<br><em>Ubicació aproximada</em>" : ""}`,
      ));
      pts.push([i.la, i.lo]);
    }
    map.addLayer(cluster);
    if (state.near && position) {
      map.setView(position, Number(state.radius) <= 10 ? 12 : 10);
    } else if (pts.length) {
      map.fitBounds(L.latLngBounds(pts).pad(0.05), { maxZoom: 14 });
    }
  }

  syncControls();
  render();
}
