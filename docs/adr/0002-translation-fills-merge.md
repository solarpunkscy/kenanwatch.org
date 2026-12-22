# Translation Fills survive convert via merge

WordPress convert still rebuilds `src/content/` from the dump (and overwrites `categories.json` / redirects). Hand-closed **Translation Gaps** live as **Translation Fills** under committed `fills/` (posts, category rows, and redirect map) and are re-applied after every convert: `npm run convert` always ends with merge, and fills win on path / category `id` / redirect upsert. That keeps re-import possible without baking DeepL text into the dump or abandoning convert.
