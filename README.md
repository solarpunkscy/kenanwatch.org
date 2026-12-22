# Kenan Ayas Watch

Static archive of [kenanwatch.org](https://www.kenanwatch.org/).

## Develop

```bash
npm install
npm run convert
npm run copy-media
npm run build
npx wrangler pages dev dist
```

The All-in-One WP Migration backup and extracted WordPress dump stay private and are gitignored.

**Translation fills:** German **Translation Gaps** and Greek-only English/German gaps are closed via durable files under `fills/` (merged after convert). Default fill path is DeepL API (`npm run fill-gaps`, `npm run fill-el-gaps`); paste on deepl.com remains the fallback. See [docs/translation-gap-fill.md](docs/translation-gap-fill.md) (`npm run merge-fills`, `npm run scan-gaps`, `npm run fill-gaps`, `npm run fill-el-gaps`).

Images and PDFs are served from `/wp-content/uploads/`. The rally video is served from `https://media.kenanwatch.org/wp-content/uploads/2024/06/kenan.mp4`.
