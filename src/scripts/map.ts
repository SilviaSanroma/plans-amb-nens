// Leaflet maps (lazy-loaded), styled as the design system's MapPin
// (design-system/components/MapPin): teardrop in the category pastel with an ink outline;
// selected = larger posta pin with an ink centre; clusters = surface-raised disc, ink count.
import { brandClass, brandOf, placeLabel, whenLabel } from "../lib/labels";
import { esc, itemHref, type Slim } from "./util";

interface Args {
  list: Slim[];
  mode: "events" | "places";
  base: string;
  today: string;
  position: [number, number] | null;
  radius: number;
}

const TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const TILE_ATTR = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';
const PIN_PATH = "M16 38s13-12.4 13-22A13 13 0 0 0 3 16c0 9.6 13 22 13 22z";

/** MapPin SVG. Approximate locations (municipality centroid) get a dashed outline. */
function pinHtml(cls: string, selected: boolean, approx: boolean) {
  const fill = selected ? "f-posta" : `art-${cls}`;
  const centre = selected ? "f-ink" : "f-surface";
  const dash = approx ? ' stroke-dasharray="3 2"' : "";
  return `<svg class="pp-map-pin${selected ? " pp-map-pin--selected" : ""}" viewBox="0 0 32 40" aria-hidden="true">` +
    `<path class="${fill} s-ink" stroke-width="${selected ? 2 : 1.5}"${dash} d="${PIN_PATH}"/>` +
    `<circle class="${centre}" cx="16" cy="16" r="5"/></svg>`;
}

function pinIcon(L: any, cls: string, selected: boolean, approx: boolean) {
  const [w, h] = selected ? [44, 55] : [32, 40];
  return L.divIcon({
    className: "pp-map-marker",
    html: pinHtml(cls, selected, approx),
    iconSize: [w, h],
    iconAnchor: [w / 2, h * 0.95], // the tip of the teardrop
    popupAnchor: [0, -h * 0.85],
  });
}

async function leaflet() {
  const L = (await import("leaflet")).default;
  (window as any).L = L; // markercluster expects a global L
  return L;
}

/** Only one pin is selected at a time: the one whose popup is open. */
function selectable(L: any, marker: any, cls: string, approx: boolean) {
  marker.on("popupopen", () => marker.setIcon(pinIcon(L, cls, true, approx)).setZIndexOffset(1000));
  marker.on("popupclose", () => marker.setIcon(pinIcon(L, cls, false, approx)).setZIndexOffset(0));
  return marker;
}

let map: any = null, cluster: any = null, L: any = null;

export async function drawMap({ list, mode, base, today, position, radius }: Args) {
  const el = document.getElementById("map")!;
  if (!map) {
    try {
      L = await leaflet();
      await import("leaflet.markercluster");
    } catch (err) {
      console.error("map failed to load", err);
      el.innerHTML = `<p class="empty">No hem pogut carregar el mapa. Torna-ho a provar o fes servir la llista.</p>`;
      return;
    }
    map = L.map(el, { scrollWheelZoom: true }).setView([41.7, 1.8], 8);
    L.tileLayer(TILES, { maxZoom: 19, attribution: TILE_ATTR }).addTo(map);
  }
  map.invalidateSize();
  cluster?.remove();
  cluster = L.markerClusterGroup({
    showCoverageOnHover: false,
    maxClusterRadius: 50,
    iconCreateFunction: (c: any) => {
      const n = c.getChildCount();
      const size = n < 10 ? 36 : n < 100 ? 42 : 48;
      return L.divIcon({
        className: "pp-map-marker",
        html: `<div class="pp-map-cluster" style="width:${size}px;height:${size}px"><span>${n.toLocaleString("ca")}</span><span class="visually-hidden"> ${mode === "events" ? "plans" : "llocs"}</span></div>`,
        iconSize: [size, size],
      });
    },
  });
  const pts: [number, number][] = [];
  for (const i of list) {
    if (i.la == null || i.lo == null) continue;
    const cls = brandClass(i.b);
    const approx = i.gp === "municipality";
    const when = mode === "events" ? `<p class="pp-popup__meta">${esc(whenLabel(i.st, i.en, i.ad, today))}</p>` : "";
    const marker = L.marker([i.la, i.lo], { icon: pinIcon(L, cls, false, approx), title: `${brandOf(i.b).label}: ${i.t}`, keyboard: true });
    marker.bindPopup(
      `<span class="pp-tag pp-tag--${cls}">${esc(brandOf(i.b).label)}</span>` +
      `<a class="pp-popup__title" href="${itemHref(base, mode, i)}">${esc(i.t)}</a>${when}` +
      `<p class="pp-popup__meta">${esc(placeLabel(i.v, i.m, i.c))}${approx ? "<br>Ubicació aproximada" : ""}</p>`,
      { className: "pp-popup", maxWidth: 260 },
    );
    cluster.addLayer(selectable(L, marker, cls, approx));
    pts.push([i.la, i.lo]);
  }
  map.addLayer(cluster);
  if (position) map.setView(position, radius <= 10 ? 12 : 10);
  else if (pts.length) map.fitBounds(L.latLngBounds(pts).pad(0.05), { maxZoom: 14 });
}

/** Small map on an event/place page (lazy-loaded when scrolled into view). */
export async function miniMap(el: HTMLElement) {
  const Lf = await leaflet();
  const lat = Number(el.dataset.lat), lon = Number(el.dataset.lon);
  const m = Lf.map(el, { scrollWheelZoom: false }).setView([lat, lon], 15);
  Lf.tileLayer(TILES, { maxZoom: 19, attribution: TILE_ATTR }).addTo(m);
  Lf.marker([lat, lon], { icon: pinIcon(Lf, el.dataset.brand || "altres", false, el.dataset.approx === "1"), keyboard: false }).addTo(m);
}
