// Generate src/styles/tokens.css from design-system/tokens.json.
//   node scripts/build-tokens.mjs        (also runs automatically before dev/build)
// tokens.css is the ONLY file in the app allowed to contain raw colour values.
import fs from "node:fs";

const SRC = "design-system/tokens.json";
const OUT = "src/styles/tokens.css";
const t = JSON.parse(fs.readFileSync(SRC, "utf-8"));

const colours = (theme) => t.color.tokens.map((c) => `  --${c.name}: ${c.value[theme]};`);
const shadow = (theme) => t.shadow.tokens.map((s) => `  --${s.name}: ${s.value[theme]};`);

const fam = t.type.families;
const type = t.type.groups.flatMap((g) =>
  g.styles.map((s) => {
    const family = `var(--font-${g.family})`;
    const lines = [`  --type-${s.name}: ${s.fontWeight} ${s.fontSize}/${s.lineHeight} ${family};`];
    if (s.letterSpacing) lines.push(`  --type-${s.name}-tracking: ${s.letterSpacing};`);
    lines.push(`  --size-${s.name}: ${s.fontSize};`);
    return lines.join("\n");
  }),
);

const dark = [...colours("dark"), ...shadow("dark"), "  color-scheme: dark;"].join("\n");

const css = `/* GENERATED from ${SRC} by scripts/build-tokens.mjs. Do not edit by hand. */
/* ${t.name} v${t.version}. Light theme on :root, dark on [data-theme="dark"]. */

:root {
${colours("light").join("\n")}
${shadow("light").join("\n")}
  color-scheme: light;

  --font-display: ${fam.display};
  --font-sans: ${fam.sans};
${type.join("\n")}

${t.spacing.tokens.map((s) => `  --${s.name}: ${s.value};`).join("\n")}

${t.radius.tokens.map((r) => `  --${r.name}: ${r.value};`).join("\n")}
}

[data-theme="dark"] {
${dark}
}

/* No explicit choice (no JS, or "Sistema"): follow the operating system. */
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
${dark.replace(/^/gm, "  ")}
  }
}
`;

fs.writeFileSync(OUT, css);
console.log(`tokens: wrote ${OUT} (${t.color.tokens.length} colours, ${type.length} type styles)`);
