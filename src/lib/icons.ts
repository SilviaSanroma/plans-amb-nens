// Brand iconography (design-system README §3): rounded line icons, 2px stroke, round caps
// and joins, drawn in currentColor. Paths in the style of the component previews (Lucide-like).
// Plus the brand art: the castell of discs with the enxaneta on top.

const svg = (body: string, extra = "") =>
  `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"${extra}>${body}</svg>`;

export const ICON = {
  calendar: svg('<rect x="3.5" y="5" width="17" height="15" rx="3"/><path d="M3.5 10h17M8 3v4M16 3v4"/>'),
  clock: svg('<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>'),
  pin: svg('<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>'),
  euro: svg('<path d="M17 6.5A6.5 6.5 0 1 0 17 17.5"/><path d="M4.5 10.5h8M4.5 13.5h8"/>'),
  child: svg('<circle cx="12" cy="5.5" r="2.5"/><path d="M8 21l1.5-7M16 21l-1.5-7M7 10.5l5-1.5 5 1.5M12 9v5"/>'),
  sun: svg('<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M5.6 18.4L7 17M17 7l1.4-1.4"/>'),
  house: svg('<path d="M4 11l8-6 8 6v8a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z"/>'),
  umbrella: svg('<path d="M4 12a8 8 0 0 1 16 0z"/><path d="M12 12v6a2 2 0 0 1-4 0"/>'),
  list: svg('<path d="M9 6h11M9 12h11M9 18h11"/><circle cx="4.5" cy="6" r="1"/><circle cx="4.5" cy="12" r="1"/><circle cx="4.5" cy="18" r="1"/>'),
  map: svg('<path d="M9 4L3.5 6v14L9 18l6 2 5.5-2V4L15 6z"/><path d="M9 4v14M15 6v14"/>'),
  arrowLeft: svg('<path d="M19 12H5M11 6l-6 6 6 6"/>'),
  external: svg('<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4"/>'),
  route: svg('<circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="6" r="2.5"/><path d="M8.5 18H15a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h6.5"/>'),
  moon: svg('<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/>'),
  sliders: svg('<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>'),
  source: svg('<path d="M4 5a2 2 0 0 1 2-2h9l5 5v11a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z"/><path d="M14 3v5h5M8 13h8M8 17h5"/>'),
};
export type IconName = keyof typeof ICON;

/**
 * Brand pattern for cards without a photo (EventCard preview): a 4·3·2 castell of discs in the
 * category colour on its *-soft background, the enxaneta on top in posta.
 * `cls` is the brand class ("cultura"…, or "altres" for unmapped records).
 */
export function castellArt(cls: string, label = ""): string {
  const f = cls; // .f-<cls> / .f-<cls>-soft are defined in global.css per brand category
  const discs = [
    [186, 92], [214, 92], [242, 92], [270, 92],
    [200, 66], [228, 66], [256, 66],
    [214, 40], [242, 40],
  ].map(([x, y]) => `<circle class="art-${f}" cx="${x}" cy="${y}" r="12"/>`).join("");
  const a11y = label ? `role="img" aria-label="${label}"` : `aria-hidden="true" focusable="false"`;
  // "meet" keeps the whole castell (enxaneta included) at any card width; the soft background
  // fills the rest of the box via the .art-bg-* class (a "slice" rect cropped the enxaneta).
  return `<svg class="castell-art art-bg-${f}" viewBox="0 0 300 112" preserveAspectRatio="xMaxYMid meet" ${a11y}>` +
    `${discs}<circle class="f-posta" cx="228" cy="17" r="8"/></svg>`;
}

/** Logo mark: castell of dots, base row mar, middle row pi, enxaneta posta (Logo preview). */
export const LOGO_MARK =
  '<svg viewBox="0 0 48 48" aria-hidden="true" focusable="false">' +
  '<circle class="f-mar" cx="10" cy="38" r="7"/><circle class="f-mar" cx="24" cy="38" r="7"/><circle class="f-mar" cx="38" cy="38" r="7"/>' +
  '<circle class="f-pi" cx="17" cy="25" r="7"/><circle class="f-pi" cx="31" cy="25" r="7"/>' +
  '<circle class="f-posta" cx="24" cy="12" r="5.5"/></svg>';
