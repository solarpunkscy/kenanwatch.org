import { defineConfig } from "astro/config";
import sitemap from "@astrojs/sitemap";

export default defineConfig({
  site: "https://www.kenanwatch.org",
  trailingSlash: "never",
  build: {
    format: "file",
  },
  integrations: [sitemap({ filter: (page) => !page.includes("/404") })],
  i18n: {
    defaultLocale: "en",
    locales: ["en", "el", "de"],
    routing: {
      prefixDefaultLocale: false,
    },
  },
});
