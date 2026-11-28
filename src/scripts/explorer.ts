// Client-side filtering and rendering for the Plans (events) and Llocs (places) pages.
import {
  AGE_BANDS, SETTING, addDays, ageLabel, brandClass, brandOf, dayLabel, madridToday, placeLabel,
  subtypeLabel, weekend, whenLabel,
} from "../lib/labels";
import { ICON, castellArt } from "../lib/icons";
import { drawMap } from "./map";
import { esc, itemHref, type Slim } from "./util";


interface State {
  date: "" | "avui" | "cap" | "dia";
  day: string;
  age: string;
  brand: string;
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
  date: "", day: "", age: "", brand: "", cat: "", comarca: "", muni: "", radius: "10",
  setting: "", free: false, rain: false, near: false, view: "list",
};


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
  const noun = mode === "events" ? "plans" : "llocs";
  const today = madridToday();
  const [sat, sun] = weekend(today);

  let state: State = readUrl();
  let position: [number, number] | null = null;
  let items: Slim[] = [];
  const shown = new Map<string, number>(); // section id -> items shown ("Mostrar-ne més")

  try {
    items = await (await fetch(root.dataset.src!)).json();
  } catch {
    results.innerHTML = `<p class="empty">No hem pogut carregar els ${noun}. Torna-ho a provar d'aquí a una estona.</p>`;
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
  const press = (sel: string, on: (b: HTMLButtonElement) => boolean) =>
    root.querySelectorAll<HTMLButtonElement>(sel).forEach((b) => b.setAttribute("aria-pressed", String(on(b))));

  function syncControls() {
    press("[data-date]", (b) => b.dataset.date === state.date);
    press("[data-age]", (b) => b.dataset.age === state.age);
    press("[data-toggle]", (b) => state[b.dataset.toggle as "near" | "free" | "rain"]);
    press("[data-view]", (b) => b.dataset.view === state.view);
    if (dayInput) {
      dayInput.min = today;
      dayInput.value = state.date === "dia" ? state.day : "";
    }
    for (const name of ["brand", "cat", "comarca", "radius", "setting"] as const) {
      (form.elements.namedItem(name) as HTMLSelectElement).value = state[name];
    }
    const muniSel = form.elements.namedItem("muni") as HTMLSelectElement;
    const list = state.comarca ? munis[state.comarca] ?? [] : [];
    muniSel.innerHTML = `<option value="">Tots</option>` + list.map((m) => `<option>${esc(m)}</option>`).join("");
    muniSel.disabled = !state.comarca;
    muniSel.value = list.includes(state.muni) ? state.muni : "";
    // "Dies de pluja" is a stricter shortcut for "Només interior"
    (form.elements.namedItem("setting") as HTMLSelectElement).disabled = state.rain;
  }

  function update(patch: Partial<State>) {
    state = { ...state, ...patch };
    shown.clear();
    syncControls();
    writeUrl();
    render();
  }

  // Chips toggle: pressing the active one turns it off.
  root.querySelectorAll<HTMLButtonElement>("[data-date]").forEach((b) =>
    b.addEventListener("click", () => update({ date: state.date === b.dataset.date ? "" : (b.dataset.date as State["date"]), day: "" })));
  root.querySelectorAll<HTMLButtonElement>("[data-age]").forEach((b) =>
    b.addEventListener("click", () => update({ age: state.age === b.dataset.age ? "" : b.dataset.age! })));
  dayInput?.addEventListener("change", () => update(dayInput.value ? { date: "dia", day: dayInput.value } : { date: "", day: "" }));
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
  const reset = () => {
    position = null;
    geoStatus.hidden = true;
    update({ ...DEFAULTS, view: state.view });
  };
  $<HTMLButtonElement>("[data-reset]").addEventListener("click", reset);

  function locate() {
    geoStatus.hidden = false;
    if (!("geolocation" in navigator)) {
      geoStatus.textContent = "El teu navegador no pot fer servir la ubicació.";
      return;
    }
    geoStatus.textContent = "Busquem on ets…";
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        position = [pos.coords.latitude, pos.coords.longitude];
        geoStatus.textContent = `${noun[0].toUpperCase()}${noun.slice(1)} a menys de ${state.radius} km de tu. Pots canviar la distància a «Més filtres».`;
        update({ near: true, comarca: "", muni: "" });
      },
      () => {
        geoStatus.textContent = "No podem saber on ets. Revisa els permisos d'ubicació del navegador.";
      },
      { enableHighAccuracy: false, timeout: 10000, maximumAge: 600000 },
    );
  }

  // ------------------------------------------------------------ filtering
  function filtered(): Slim[] {
    const band = AGE_BANDS.find((b) => b.id === state.age);
    const radius = Number(state.radius);
    const out: Slim[] = [];
    for (const i of items) {
      if (state.cat ? i.k !== state.cat : optIn.includes(i.k)) continue;
      if (state.brand && (i.b ?? "altres") !== state.brand) continue;
      if (state.free && i.f !== true) continue;
      // "Dies de pluja" is strict (indoor only); "Només interior" also allows mixed venues.
      if (state.rain && i.se !== "indoor") continue;
      if (!state.rain && state.setting === "indoor" && !(i.se === "indoor" || i.se === "mixed")) continue;
      if (!state.rain && state.setting === "outdoor" && !(i.se === "outdoor" || i.se === "mixed")) continue;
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

  // ------------------------------------------------------------ rendering (EventCard)
  function card(i: Slim) {
    const brand = brandOf(i.b);
    const cls = brandClass(i.b);
    const age = ageLabel(i.a0, i.a1);
    const badges = [
      age && `<span class="pp-badge">${esc(age)}</span>`,
      i.pr && `<span class="pp-badge${i.pr === "Gratuït" ? " pp-badge--free" : ""}">${esc(i.pr)}</span>`,
      i.se && i.se !== "mixed" && `<span class="pp-badge">${i.se === "indoor" ? ICON.house : ICON.sun}${SETTING[i.se]}</span>`,
      i._d != null && `<span class="pp-badge">${ICON.pin}${i._d < 1 ? "A menys d'1 km" : `A ${Math.round(i._d)} km`}</span>`,
    ].filter(Boolean).join("");
    const line1 = mode === "events" ? whenLabel(i.st, i.en, i.ad, today) : subtypeLabel(i.k);
    const line2 = placeLabel(i.v, i.m, i.c);
    // Source photo if any (falls back to the brand art if it fails to load); otherwise the castell.
    const art = i.im
      ? `<img src="${esc(i.im)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.outerHTML=this.dataset.fallback" data-fallback="${esc(castellArt(cls))}">`
      : castellArt(cls);
    return `<li><a class="pp-card" href="${itemHref(base, mode, i)}">
      <span class="pp-card__art" aria-hidden="true">${art}</span>
      <span class="pp-card__body">
        <span class="pp-card__tags"><span class="pp-tag pp-tag--${cls}">${esc(brand.label)}</span></span>
        <h3 class="pp-card__title">${esc(i.t)}</h3>
        <p class="pp-card__meta"><span>${esc(line1)}</span>${line2 ? `<span>${esc(line2)}</span>` : ""}</p>
        ${badges ? `<span class="pp-card__tags">${badges}</span>` : ""}
      </span></a></li>`;
  }

  function section(id: string, title: string, sub: string, list: Slim[]) {
    if (!list.length) return "";
    const n = shown.get(id) ?? PAGE;
    const more = list.length > n
      ? `<div class="more"><button type="button" class="pp-btn pp-btn--secondary" data-more="${id}">Mostrar-ne ${Math.min(PAGE * 3, list.length - n)} més</button></div>`
      : "";
    return `<div class="section-title"><h2>${esc(title)}</h2><p>${esc(sub)}${sub ? " · " : ""}${list.length.toLocaleString("ca")} ${noun}</p></div>
      <ul class="grid">${list.slice(0, n).map(card).join("")}</ul>${more}`;
  }

  function emptyMessage() {
    const where = state.near ? " a prop" : state.comarca ? ` a ${state.muni || state.comarca}` : "";
    if (mode === "places") return `No hi ha llocs${where} amb aquests filtres. Prova d'ampliar la distància o de treure algun filtre.`;
    const when = state.date === "avui" ? "Avui no hi ha plans" : state.date === "cap" ? "Aquest cap de setmana no hi ha plans" : "No hi ha plans";
    return `${when}${where} amb aquests filtres. ${state.near ? "Prova d'ampliar la distància." : "Prova de treure algun filtre."}`;
  }

  function render() {
    const list = filtered();
    countEl.textContent = `${list.length.toLocaleString("ca")} ${list.length === 1 ? noun.slice(0, -1) : noun}`;

    if (state.view === "map") {
      results.hidden = true;
      mapWrap.hidden = false;
      drawMap({ list, mode, base, today, position: state.near ? position : null, radius: Number(state.radius) });
      return;
    }
    results.hidden = false;
    mapWrap.hidden = true;

    if (!list.length) {
      results.innerHTML = `<div class="empty"><div class="castell" aria-hidden="true">${castellArt("altres")}</div>
        <p>${esc(emptyMessage())}</p>
        <button type="button" class="pp-btn pp-btn--secondary" data-reset-inline>Esborrar els filtres</button></div>`;
      results.querySelector("[data-reset-inline]")?.addEventListener("click", reset);
      return;
    }

    let html = "";
    if (mode === "places") {
      html = section("all", state.near ? "A prop teu" : "Llocs", state.near ? "del més proper al més llunyà" : "", list);
    } else if (state.date === "avui") {
      html = section("avui", "Avui", dayLabel(today), sortForDay(list, today));
    } else if (state.date === "cap") {
      // Each day lists everything happening that day (multi-day events appear in both).
      html = (today <= sat ? section("sat", dayLabel(sat), "", sortForDay(list.filter((i) => onDay(i, sat)), sat)) : "") +
        section("sun", dayLabel(sun), "", sortForDay(list.filter((i) => onDay(i, sun)), sun));
    } else if (state.date === "dia") {
      const d = state.day || today;
      html = section("dia", dayLabel(d), "", sortForDay(list, d));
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
      const [, sd, sm] = dayLabel(sat).match(/^\S+ (\d+) (.+)$/) ?? [];
      const [, dd, dm] = dayLabel(sun).match(/^\S+ (\d+) (.+)$/) ?? [];
      // On Saturday "the rest of the weekend" is just Sunday.
      const weekendSub = today === sat ? dayLabel(sun)
        : sm === dm ? `dissabte ${sd} i diumenge ${dd} ${dm}` : `${dayLabel(sat)} i ${dayLabel(sun)}`;
      html =
        section("avui", "Avui", dayLabel(today), sortForDay(avui, today)) +
        section("cap", weekendIsToday ? "La resta del cap de setmana" : "Aquest cap de setmana", weekendSub, sortForDay(cap, sat)) +
        section("later", "Més endavant", `fins al ${dayLabel(addDays(today, 90)).replace(/^\S+ /, "")}`, later);
    }
    results.innerHTML = html;
    results.querySelectorAll<HTMLButtonElement>("[data-more]").forEach((b) =>
      b.addEventListener("click", () => {
        shown.set(b.dataset.more!, (shown.get(b.dataset.more!) ?? PAGE) + PAGE * 3);
        render();
      }));
  }

  syncControls();
  render();
}
