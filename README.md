# Kenan Ayas Watch

Static archive of [kenanwatch.org](https://www.kenanwatch.org/).

## Develop

```bash
npm install
npm run copy-media   # when uploads need refreshing
npm run build
npm run preview      # build, then serve with Wrangler
```

The All-in-One WP Migration backup and extracted WordPress dump stay private and are gitignored.

Images and PDFs are served from `/wp-content/uploads/`. The rally video is served from `https://media.kenanwatch.org/wp-content/uploads/2024/06/kenan.mp4`.

## Deploy

This site is a fully prerendered Astro archive. It deploys to Cloudflare Workers Static Assets. Do not add `@astrojs/cloudflare`.

Workers Builds, connected to the GitHub repository:

| Setting | Value |
| --- | --- |
| Production branch | `main` |
| Build command | `npm run build` |
| Deploy command | `npx wrangler deploy` |
| Root directory | `/` |

`npm run build` runs the Python alias and path-decoding steps around `astro build`. Do not replace it with `npx astro build`. Do not run `copy-media` in CI; the uploads are already in Git.

Node 22 is pinned in `.nvmrc` for Workers Builds.
