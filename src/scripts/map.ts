// Leaflet map for the explorer (lazy-loaded). Restyled as brand MapPins in the map step.
import { brandOf, placeLabel, whenLabel } from "../lib/labels";
import { esc, itemHref, type Slim } from "./util";

interface Args {
  list: Slim[];
  mode: "events" | "places";
  base: string;
  today: string;
  position: [number, number] | null;
  radius: number;
}

let map: any = null, cluster: any = null, L: any = null;

export async function drawMap({ list, mode, base, today, position, radius }: Args) {
  const el = document.getElementById("map")!;
  if (!map) {
    try {
      L = (await import("leaflet")).default;
      (window as any).L = L; // markercluster expects a global L
      await import("leaflet.markercluster");
    } catch (err) {
      console.error("map failed to load", err);
      el.innerHTML = `<p class="empty">No hem pogut carregar el mapa. Torna-ho a provar o fes servir la llista.</p>`;
      return;
    }
    map = L.map(el, { scrollWheelZoom: true }).setView([41.7, 1.8], 8);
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
    const when = mode === "events" ? `${esc(whenLabel(i.st, i.en, i.ad, today))}<br>` : "";
    cluster.addLayer(L.marker([i.la, i.lo], { title: i.t, icon: L.divIcon({ className: "", iconSize: [16, 16] }) }).bindPopup(
      `<strong>${esc(brandOf(i.b).label)}</strong><br>${when}<a href="${itemHref(base, mode, i)}">${esc(i.t)}</a><br>${esc(placeLabel(i.v, i.m, i.c))}`,
    ));
    pts.push([i.la, i.lo]);
  }
  map.addLayer(cluster);
  if (position) map.setView(position, radius <= 10 ? 12 : 10);
  else if (pts.length) map.fitBounds(L.latLngBounds(pts).pad(0.05), { maxZoom: 14 });
}

/** Small map on an event/place page (lazy-loaded when scrolled into view). */
export async function miniMap(el: HTMLElement) {
  const Lf = (await import("leaflet")).default;
  const lat = Number(el.dataset.lat), lon = Number(el.dataset.lon);
  const m = Lf.map(el, { scrollWheelZoom: false }).setView([lat, lon], 15);
  Lf.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(m);
  Lf.marker([lat, lon], { icon: Lf.divIcon({ className: "", iconSize: [16, 16] }) }).addTo(m);
}
