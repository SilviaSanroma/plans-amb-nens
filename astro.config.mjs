// @ts-check
import { defineConfig } from "astro/config";

// GitHub Pages project site: https://silviasanroma.github.io/plans-amb-nens/
// Every internal link must go through import.meta.env.BASE_URL.
export default defineConfig({
  site: "https://silviasanroma.github.io",
  base: "/plans-amb-nens",
  trailingSlash: "ignore",
  build: { format: "directory" },
});
