# Translation gap fill runbook

How to scan **Translation Gaps** and fill missing **Posts** and **Categories**, with durable **Translation Fills** under `fills/` so work survives `npm run convert`.

Default fill path: DeepL API via `npm run fill-gaps` (English → German) and `npm run fill-el-gaps` (Greek-only posts → English and German). Paste on [deepl.com](https://www.deepl.com/translator) is the fallback.

See [ADR 0002](adr/0002-translation-fills-merge.md) and `GLOSSARY.md` (**Translation Group**, **Translation Gap**, **Translation Fill**, **Category**, **Post**).

## Prerequisites

- Repo with `src/content/posts` and `src/data/categories.json` (after convert or existing tree).
- DeepL **API** key in gitignored `.env` as `DEEPL_API_KEY`. Translator Pro (web/desktop) does **not** include API access; use a separate DeepL API plan. Free Developer keys end in `:fx` and call `api-free.deepl.com`; paid keys call `api.deepl.com`.
- Fallback: DeepL Translator Pro on the web — English → German, formality **Sie**. Free web tier is last resort (5k chars/paste, 50k/mo). Do **not** use file upload for the remaining posts (quota does not scale).

## One-time / after convert

Seeded fills already in the repo:

- `fills/categories.json` — Medien, Kampagnen, EGMR, Regel 39, and re-parented Veranstaltungen
- `fills/redirects.json` — old Veranstaltungen URLs → nested canonical

Apply them:

```bash
npm run merge-fills
# or full rebuild from the WP dump:
npm run convert   # ends with merge_fills
```

## Scan the work queue

```bash
npm run scan-gaps
```

This overwrites `fills/GAP-QUEUE.md`. Work that queue top to bottom. Post gaps are sorted by English `date` ascending (oldest first); that order is the fill priority. Category gaps appear first — close them before posts.

A German post gap is closed when a DE file exists under `src/content/posts/de/` **or** `fills/posts/de/`. A Greek-only English or German gap is closed when the matching EN/DE file exists under `src/content/posts/{en,de}/` **or** `fills/posts/{en,de}/`. Categories are closed when present in `src/data/categories.json` **or** `fills/categories.json`.

## Categories before posts

Prescribed German categories (already in `fills/categories.json`):

| DE id | name | slug | parent | path |
|------:|------|------|--------|------|
| 9001 | Medien | `medien` | root | `/de/category/medien` |
| 9002 | Kampagnen | `kampagnen` | 9001 | `/de/category/medien/kampagnen` |
| 9003 | Europäischer Gerichtshof für Menschenrechte | `europaeischer-gerichtshof-fuer-menschenrechte` | 100 | `/de/category/die-gerichtsverfahren/…` |
| 9004 | EGMR: Regel 39 | `egmr-regel-39` | 100 | `/de/category/die-gerichtsverfahren/egmr-regel-39` |
| 110 | Veranstaltungen | `veranstaltungen` | 9002 | `/de/category/medien/kampagnen/veranstaltungen` |

Existing EN→DE pairs (WPML `trid`; use DE slug trail on fills):

| EN leaf slug | DE leaf slug |
|--------------|--------------|
| `six-articles-for-kenan` | `fuer-kenan` |
| `trial` | `die-gerichtsverfahren` |
| `cyprus-larnaca-district-court` | `zypern-bezirksgericht-larnaca` |
| `cyprus-supreme-court` | `zypern-oberster-gerichtshof` |
| `germany-federal-court-of-justice` | `deutschland-oberlandesgericht-hamburg` (semantic drift) |
| `news` | `nachrichten` |
| `interviews` | `interviews-de` |
| `articles` | `artikel` |
| `press-releases` | `presseerklaerungen` |
| `events` | `veranstaltungen` (under Kampagnen after fill) |
| `media` | `medien` (new) |
| `campaigns` | `kampagnen` (new) |
| `european-court-human-rights` | `europaeischer-gerichtshof-fuer-menschenrechte` (new) |
| `european-court-human-rights-rule-39` | `egmr-regel-39` (new) |

Redirects in `fills/redirects.json` (merged last):

- `/de/category/veranstaltungen` → `/de/category/medien/kampagnen/veranstaltungen`
- `/de/veranstaltungen` → same

## API fill (default)

`npm run fill-gaps` reads open English post gaps, translates title and body EN→DE with formality **Sie**, and writes `fills/posts/de/`. It does **not** run `merge-fills`.

```bash
npm run fill-gaps -- --dry-run
npm run fill-gaps -- --limit 1
npm run fill-gaps
```

The script skips a gap when a DE fill for that `translationKey` already exists. Existing day 1–3 fills stay untouched.

Slug rules used by the script:

- Larnaca court days (`cldc-day-N`) → `zbl-tag-N`
- Supreme Court days (`csc-day-N`) → `zog-tag-N`
- Other posts → ASCII-fold the German title (`ä`→`ae`, `ö`→`oe`, `ü`→`ue`, `ß`→`ss`)

After a machine batch, skim each new fill (broken markdown, leftover English, names), then merge.

## Greek-only API fill

`npm run fill-el-gaps` reads **Translation Groups** that have Greek and are missing English and/or German. It translates title and body EL→EN-GB and EL→DE (formality **Sie**) and writes `fills/posts/en/` and `fills/posts/de/`. It does **not** run `merge-fills`.

```bash
npm run fill-el-gaps -- --dry-run
npm run fill-el-gaps -- --limit 1
npm run fill-el-gaps
```

The script skips a language when a fill for that `translationKey` already exists. Slugs are ASCII-folded from the translated title. Category trails map from the Greek source via `scripts/fill_el_gaps.py` (the same EN↔DE pairs as the German fill table). The two current Greek-only groups use:

| EL slug | EN slug | DE slug |
|---------|---------|---------|
| `arxeiwn-polumeswn` | `media` | `medien` |
| `kampanies` | `campaigns` | `kampagnen` |
| `ekdiloseis` | `events` | `veranstaltungen` |

EN fill paths have no language prefix. DE fill paths start with `/de/`. Frontmatter copies the Greek `date` and `featuredImage`; `wpId` is `fill-en-<greek-wpId>` or `fill-de-<greek-wpId>`.

After a machine batch, skim each new fill (broken markdown, names, leftover CMS lines such as `Advanced settings.`), then merge.

## Per-post paste workflow (fallback)

For each open item in `fills/GAP-QUEUE.md` (~10 posts per session):

1. Open the English source file listed in the queue.
2. On deepl.com: English → German; **Sie** if available.
3. Paste **title**, then **full body** (one paste on Pro). Copy German back.
4. Write `fills/posts/de/{YYYY-MM-DD}-{german-ascii-slug}.md` (date prefix from EN). Court-day series keep the short slugs above.
5. Frontmatter (not DeepL):

| Field | Rule |
|-------|------|
| `lang` | `"de"` |
| `translationKey` | Copy EN unchanged |
| `date` | Copy EN unchanged |
| `author` | `"Kenan Observatory"` |
| `wpId` | `fill-de-<english-wpId>` (or `fill-de-<translationKey>` if needed) |
| `slug` | Series slug for court days; otherwise ASCII-fold German title (`ä`→`ae`, `ö`→`oe`, `ü`→`ue`, `ß`→`ss`, lowercase, hyphenate) |
| `path` | `/de/` + DE category slug trail + `/` + slug |
| `categories` | DE slug trail (pairing table above) |
| `featuredImage` | Copy EN path when present |
| `title` | DeepL German title |

6. Light skim: broken markdown, leftover English, truncated paste.
7. Re-run `npm run scan-gaps` when convenient; filled keys should leave the queue (fills count even before merge).

## After a session / batch

```bash
npm run merge-fills
npm run scan-gaps
npm run build
```

Verification:

- Per post: skim, frontmatter rules, DE categories, featuredImage from EN when present
- Build succeeds
- Open one filled DE post; language switcher ↔ EN
- Those items gone from `fills/GAP-QUEUE.md`
- If category fills applied: spot-check Veranstaltungen 301

## Out of scope

- Translating from Greek when an English source exists
- Full human editorial rewrite of machine translations
- Browser automation of the DeepL Translator website
