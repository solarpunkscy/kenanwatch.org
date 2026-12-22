# Live Markdown is the source of truth

WordPress convert used to rebuild `src/content/` from the dump and then merge Translation Fills. That wipe would now destroy hand-edited Markdown, so convert and fills are retired. Live Markdown under `src/content/` is the source of truth for Posts and Pages. Live `categories.json` is the source of truth for the Category tree. Live `redirects.json`, plus the build-time Category Alias rewrite, is the source of truth for redirects. The WordPress dump and `.export/uploads` stay so `copy-media` can refresh `/wp-content/uploads/`; they do not regenerate content.

## Considered Options

- Keep convert and merge fills after every rebuild.
- Bake later translations into the WordPress dump and reconvert.
