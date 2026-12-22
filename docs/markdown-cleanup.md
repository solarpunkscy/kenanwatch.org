# Markdown cleanup

Follow this spec to treat live Markdown as the source of truth, retire WordPress convert and **Translation Fills**, strip **Conversion Artifacts**, and apply one house style across EN, EL, and DE.

Read `GLOSSARY.md` first. Domain words in this spec match that glossary.

This pass edits live files. Work in the order below. Finish each step’s completion check before starting the next.

## Sources of truth

- **Posts** and **Pages**: live Markdown under `src/content/posts/` and `src/content/pages/`.
- **Category** tree: live `src/data/categories.json`.
- Redirects: live `src/data/redirects.json`, plus the build-time **Category Alias** rewrite in `scripts/write_category_aliases.py`.
- Humans edit `categories.json` and `redirects.json` when the tree or a 301 changes.

The WordPress dump and `.export/uploads` stay so `npm run copy-media` can refresh `/wp-content/uploads/`. They do not regenerate content. `database.sql` is unused by builds.

Develop flow after cleanup:

```bash
npm install
npm run copy-media   # when uploads need refreshing
npm run build
```

Keep `scripts/copy_media.py`, `scripts/write_category_aliases.py`, and `scripts/decode_static_paths.py`. Keep `decode_static_paths.py` in `npm run build`.

## Order

1. Identity-check fills, then delete convert and fills.
2. Image house style, then body house style.
3. **Category Trail** parity and locked slug rewrites, with 301s.
4. `featuredImageAlt` and layout alt.
5. Day 1 DeepL rewrite, plus EL and DE logo alt.
6. A person checks each **Translation Group**.
7. Write ADR 0004, delete ADR 0002, rewrite ADR 0003.
8. README develop flow.

## 1. Retire convert and fills

Live EN/DE **Posts** already are the 60 post fills: 2 EN + 58 DE, byte-identical to `fills/posts/`. Live `categories.json` already holds fill categories `9001`–`9004` and re-parented DE Veranstaltungen `110`. Live `redirects.json` already holds the two Veranstaltungen 301s from `fills/redirects.json`.

1. Confirm every file under `fills/posts/en/` and `fills/posts/de/` is byte-identical to the same filename under `src/content/posts/`.
2. Confirm `categories.json` contains ids `9001`–`9004` and the nested Veranstaltungen row `110`.
3. Confirm `redirects.json` contains:

```json
"/de/category/veranstaltungen": "/de/category/medien/kampagnen/veranstaltungen",
"/de/veranstaltungen": "/de/category/medien/kampagnen/veranstaltungen"
```

4. Point alias reservation in `scripts/write_category_aliases.py` at live Markdown frontmatter `path` for every **Post** and **Page**. Stop reading `posts.json` and `pages.json`.
5. Delete from the working tree (git history keeps them):

- `scripts/convert_wp.py`, `scripts/html_to_markdown.py`, `scripts/wp_sql.py`
- `scripts/merge_fills.py`, `scripts/scan_translation_gaps.py`, `scripts/fill_de_gaps.py`, `scripts/fill_el_gaps.py`
- npm scripts `convert`, `merge-fills`, `scan-gaps`, `fill-gaps`, `fill-el-gaps`
- `src/data/posts.json`, `src/data/pages.json`
- the entire `fills/` directory
- `docs/translation-gap-fill.md`
- the README convert command and fills paragraph

Keep `fill-*` `wpId` values. They remain Astro collection ids. Keep **Translation Gap** in the glossary. `.env` stays gitignored.

Done when: convert and fills are gone from the working tree; alias reservation reads Markdown `path`; the 60 live fill **Posts** are still present; `npm run build` still writes aliases from `categories.json` and `redirects.json`.

## 2. Image house style

Apply to every **Post** and **Page**.

Every content image uses `![descriptive alt](/wp-content/uploads/...)`: nonempty alt, site-root path, no title string.

- Rally gallery images point at unsuffixed originals (`ay.jpeg`, not `ay-1024x682.jpeg`).
- Until step 3, featured and lead images keep the current `featuredImage` file, including `-scaled`.
- When a **Post** has a lead image, `featuredImage` and the body lead URL are the same path. If the body has a lead or content image and `featuredImage` is null, set `featuredImage` to that image’s URL. RAP LIVE is the current case:
  - `src/content/posts/en/2023-12-28-rap-live-solidarity-for-kenan-ayas.md`
  - `src/content/posts/el/2023-12-28-rap-live-allileggyis-gia-kenan-ayias.md`
  - `src/content/posts/de/2023-12-28-rap-live-solidaritaet-mit-kenan-ayas.md`
- **Posts** that used the **Placeholder Featured Image** `deafult-featured-image.jpg` become photo-less: `featuredImage` is null, `featuredImageAlt` is omitted, and the body **Lead Image** is removed. The unused media files stay under `/wp-content/uploads/`.
- PDF references become Markdown links with visible text from that **Post**, site-root path: `[…](/wp-content/uploads/2025/08/….pdf)`. The 6 August 2025 press-release group is the current case.

A person writes descriptive alt in that **Post**’s language, looking at the file under `public/wp-content/uploads/`. WordPress media-library alt is an optional hint. Dump captions stay unused. Filename-stem alts are replaced.

Within one language, the same file keeps the same alt on every **Post** that uses it. EL and DE get the equivalent sentence in that **Post**’s language. The alt describes the photo.

The rally **Posts** keep all eight gallery photos as originals, including the second `ay.jpeg`. That second copy uses the same alt as the lead. Each gallery image has its own descriptive alt.

- EN `src/content/posts/en/2024-06-08-solidarity-rally-for-prisoners-ayaz-and-saka.md`
- EL `src/content/posts/el/2024-06-08-sygkentrosi-allileggyis-gia-toys-fylakismenoys-ayaz-kai-saka.md`
- DE `src/content/posts/de/2024-06-08-tutsaklar-ayaz-ve-saka-icin-dayanisma-mitingi.md`

Done when: no `![]` or `![ ]` remains; every content image has descriptive alt in the **Post** language; gallery files are originals; RAP LIVE has `featuredImage`; PDFs are Markdown links.

## 3. Body house style

Apply to every **Post** and **Page**.

- Opening deks stay `##`. Inner `**` and wrapping `*` come off. Repair `## Kenans aussage am ersten tag des prozesses`.
- A short section title or list intro becomes `### Label`, with `[]` and inner `**` removed. Speaker names, signatures, closing sentences, and a repeated title line stay bold paragraphs.
- If one language in a **Translation Group** has a section label, siblings get the same `###` label in their own language.
- The Laffert byline becomes `*An article by Bartholomew von Laffert*`, and the DE/EL equivalents.
- Lists are tight. One blank line sits between blocks. A date such as `1. März 2024` stays a paragraph.
- Every URL is a Markdown link. Internal kenanwatch hrefs become site-root paths. External URLs stay absolute. `mailto:` stays. Nearby wording is the link text when the **Post** has it; otherwise the URL may be the link text. Repair broken hrefs. Day 11 links to `/de/category/die-gerichtsverfahren` in all three languages.
- `<iframe>` and `<video>` stay HTML. The rally video stays on `https://media.kenanwatch.org/wp-content/uploads/2024/06/kenan.mp4`.
- Delete `Advanced settings.`. Repair broken `**`. Drop empty `****` lines. Keep the words.
- Drop the Greek appendix from the DE Day 11 **Post**: `src/content/posts/de/2023-12-21-tag-11-hamburger-pkk-prozess-fortgesetzt-kenanwatch-nun-auch-auf-deutsch.md`.
- Drop the glued prefix `Menschenrechtsbeobachtungsstelle für den Prozess gegen Kenan Ayas Wer wir sind` from `src/content/pages/de/about.md`.

Done when: headings, lists, links, leftover CMS lines, Day 11, and DE About match this section.

## 4. Translation Group parity, trails, and slugs

Apply image and body house style first. Then use the cleaned EN **Post** as the donor for that **Translation Group**. **Pages** use the same Markdown rules. Help and About already match.

After this pass, EN, EL, and DE share:

- image count and the EN photo
- the same `##` / `###` sequence
- the same list count and item count
- the same iframe/video count
- the same Markdown-link count
- the same paragraph count
- the cleaned EN **Category Trail**, with language-local EL and DE slugs and matching path prefixes

When two featured or lead files are byte-identical, every language uses the EN path. Missing images take the EN image and `featuredImage`. Different published photos also take the EN photo: Day 4 EL, Day 14 DE, and the January 2026 press-release placard photo. A person writes descriptive alt in the receiving **Post**’s language, looking at the file. `featuredImage` and the body lead stay the same path.

If one language has an opening dek, siblings mark that dek `##`. If one language has a section label, siblings get the matching `###` in their own wording. Split or join EL and DE paragraphs until the count matches the cleaned EN **Post**. Keep the words.

Union URLs across the group. Add a sibling’s extra URL to EN and to the other language, on the equivalent phrase. Internal links use that language’s site-root path, except Day 11, which keeps `/de/category/die-gerichtsverfahren`. Repair wrappers such as the EL RAP LIVE Facebook redirect to the real `kenanwatch.org` URL.

Current **Category Trail** mismatches:

- `trid-815`: follow the EN news-only trail. DE drops `artikel` and moves to `/de/nachrichten/zypern-verurteilt-die-versorgung-der-kurdischen-medien`.
- `trid-822`: put DE on `nachrichten` + `artikel` and `/de/nachrichten/artikel/grosser-fehler-nikosia-schickt-den-kurdischen-kaempfer-kenan-agias-zu-einem-scheinprozess-zu-den-deutschen-ihm-droht-die-abschiebung-in-die-autoritaere-tuerkei`.
- DE book **Post** `src/content/posts/de/2025-12-10-buchvorstellung-von-kenan-ayas-und-treffen-fur-die-freiheit-die-menschheit-wird-siegen.md`: categories `medien`, `kampagnen`, `veranstaltungen`; path `/de/medien/kampagnen/veranstaltungen/buchvorstellung-von-kenan-ayas-und-treffen-fur-die-freiheit-die-menschheit-wird-siegen`.

DE **Primary Nav** stays on `/de/category/veranstaltungen`.

### Locked slug rewrites

`%c7%a7` becomes ASCII `g`. Filename stays `{date}-{slug}.md`. Path keeps its prefix and swaps the last segment.

| Current file | New slug |
|---|---|
| `src/content/posts/en/2023-12-05-day-7-seufert-i-dont-want-to-comment-on-erdo%c7%a7ans-relationship-with-is.md` | `day-7-seufert-i-dont-want-to-comment-on-erdogans-relationship-with-is` |
| `src/content/posts/de/2023-12-05-tag-7-seufert-ich-will-das-verhaltnis-erdo%c7%a7ans-zum-is-nicht-kommentieren.md` | `tag-7-seufert-ich-will-das-verhaltnis-erdogans-zum-is-nicht-kommentieren` |
| `src/content/posts/el/2024-01-07-ekdilosi-gia-ti-diki-kata-toy-kenan-ayas-stis-10-ianoyarioy-2023-stis-7-00-m-m-sto-kolibri-me-titlo-katopin-aitimatos-toy-erdo%c7%a7an.md` | `ekdilosi-gia-ti-diki-kata-toy-kenan-ayas-stis-10-ianoyarioy-2023-stis-7-00-m-m-sto-kolibri-me-titlo-katopin-aitimatos-toy-erdogan` |
| `src/content/posts/en/2024-07-30-trial-against-kurdish-activistpersecuted-or-terrorist.md` | `trial-against-kurdish-activist-persecuted-or-terrorist` |
| `src/content/posts/en/2023-12-01-day-5.md` | `day-5-trial-against-kenan-ayaz-bka-gains-knowledge-about-the-pkk-from-emails` |
| `src/content/posts/el/2023-12-01-imera-5.md` | `imera-5-diki-kata-toy-kenan-agiaz-i-bka-apokta-gnosi-gia-to-pkk-apo-minymata-ilektronikoy-tachydromeioy` |
| `src/content/posts/de/2023-12-01-tag-5.md` | `tag-5-prozess-gegen-kenan-ayaz-bka-gewinnt-erkenntnisse-zur-pkk-aus-e-mails` |
| `src/content/posts/en/2023-12-08-day-8-2.md` | `day-8-trial-against-kenan-ayaz-the-food-is-there-as-evidence-of-pkk-membership` |
| `src/content/posts/el/2023-12-08-imera-8-2.md` | `imera-8-diki-kata-toy-kenan-ayas-to-fagito-einai-ekei-os-apodeixi-tis-symmetochis-sto-pkk` |
| `src/content/posts/de/2023-12-08-tag-8.md` | `tag-8-prozess-gegen-kenan-ayaz-das-essen-ist-da-als-indiz-fur-pkk-mitgliedschaft` |
| `src/content/posts/en/2023-12-11-day-9.md` | `day-9-trial-against-kenan-ayaz-satisfaction-of-turkish-interests` |
| `src/content/posts/el/2023-12-11-imera-9.md` | `imera-9-diki-kata-toy-kenan-agiaz-ikanopoiisi-ton-toyrkikon-symferonton` |
| `src/content/posts/de/2023-12-11-tag-9.md` | `tag-9-prozess-gegen-kenan-ayaz-befriedigung-turkischer-interessen` |
| `src/content/posts/en/2024-04-13-days-2324-trial-against-kenan-ayaz-all-motions-for-evidence-by-the-defence-rejected.md` | `days-23-24-trial-against-kenan-ayaz-all-motions-for-evidence-by-the-defence-rejected` |
| `src/content/posts/el/2024-04-13-imera-2324-diki-kata-toy-kenan-ayaz-aporrifthikan-oles-oi-aitiseis-tis-yperaspisis-gia-apodeiktika-stoicheia.md` | `imera-23-24-diki-kata-toy-kenan-ayaz-aporrifthikan-oles-oi-aitiseis-tis-yperaspisis-gia-apodeiktika-stoicheia` |
| `src/content/posts/de/2024-04-13-tag-2324-prozess-gegen-kenan-ayaz-alle-beweisantrage-der-verteidigung-abgelehnt.md` | `tag-23-24-prozess-gegen-kenan-ayaz-alle-beweisantrage-der-verteidigung-abgelehnt` |
| `src/content/posts/en/2024-06-07-press-release-of-the-defense-of-kenan-ayas-one-year-after-the-extradition-of-kenan-ayas-to-germany-expectationf-of-the-trial-in-germany-not-fulfilled.md` | `press-release-of-the-defense-of-kenan-ayas-one-year-after-the-extradition-of-kenan-ayas-to-germany-expectations-of-the-trial-in-germany-not-fulfilled` |

Cyprus-court and announcement slugs stay. EL and DE siblings of the EN press-release typo stay.

After a slug or path rewrite, point internal links and existing 301 targets at the new path. Keep a 301 from every old public URL, including the previous canonical path. Then run the alias rewrite so `public/_redirects` matches `redirects.json`.

Done when: every **Translation Group** matches the parity checklist; the three trail mismatches are fixed; the locked slugs and 301s are live; DE nav still uses `/de/category/veranstaltungen`.

## 5. Layout image alt

Whenever a **Post** has `featuredImage`, frontmatter also has `featuredImageAlt`: the same sentence as that **Post**’s body lead alt, in that **Post**’s language. Same file, same alt within one language, for both fields. When `featuredImage` is null, omit `featuredImageAlt`. Add the optional field to `src/content.config.ts`.

**Posts** with no photo keep the empty card placeholder and no `<img>`.

`src/components/PostList.astro` keeps the current two-link card. The photo `alt` comes from `featuredImageAlt`. The title stays a second link to the same **Post**.

**Page** frontmatter stays as it is. Delete the unused Page featured branch in `src/pages/[...path].astro`. **Page** images stay in the Markdown body.

Header logo alt lives on `UI` in `src/lib/site.ts`. EN uses `Kenan Ayaz Observatory Logo Black Transparent`. Step 6 writes the EL and DE strings. `src/layouts/Base.astro` uses the `UI` string for the page language.

Done when: every archive-card photo `alt` equals that **Post**’s `featuredImageAlt` and body lead alt; photo-less cards have no `<img>`; **Page** layouts render no featured `<img>`.

## 6. Day 1 DeepL and logo alt

Day 1 is the only DeepL **Post** rewrite. After EN Day 1 is cleaned:

- EN `src/content/posts/en/2023-11-03-day-1-the-higher-regional-court-of-hamburg-shows-its-intentions.md`
- DE `src/content/posts/de/2023-11-03-day-1-the-higher-regional-court-of-hamburg-shows-its-intentions.md`
- EL `src/content/posts/el/2023-11-03-imera-1-to-anotato-perifereiako-dikastirio-toy-amvoyrgoy-deichnei-tis-protheseis-toy.md`

A one-off DeepL API step reads `DEEPL_API_KEY` from `.env`, translates title and full body EN → DE with formality **Sie** and EN → EL, and writes the live DE and EL Markdown. Keep each **Post**’s `lang`, `translationKey`, `slug`, `path`, `date`, `categories`, `author`, and `wpId`. Set `featuredImage` to the EN Day 1 photo. After that rewrite, set `featuredImageAlt` to the rewritten body lead alt. A person skims names, Markdown, and leftover English. Every other group keeps its published wording.

The same one-off run translates the EN dump logo alt `Kenan Ayaz Observatory Logo Black Transparent` EN→DE with formality **Sie** and EN→EL, writes those two strings onto `UI`, and a person skims them.

Delete that one-off script after the Day 1 rewrite and logo-alt write. Do not restore `fill-gaps` or `fill-el-gaps`. `.env` stays gitignored.

Done when: DE and EL Day 1 match the cleaned EN skeleton in their languages; logo alt is on `UI` for EN, EL, and DE; the one-off script is gone.

## 7. Person check

A person checks each **Post** and **Page** group against the parity checklist in step 4, including category trails. Confirm Day 1 names, Markdown, and leftover English. Confirm EL and DE logo alt.

## 8. ADRs

Add `docs/adr/0004-live-markdown-source-of-truth.md`:

```md
# Live Markdown is the source of truth

WordPress convert used to rebuild `src/content/` from the dump and then merge Translation Fills. That wipe would now destroy hand-edited Markdown, so convert and fills are retired. Live Markdown under `src/content/` is the source of truth for Posts and Pages. Live `categories.json` is the source of truth for the Category tree. Live `redirects.json`, plus the build-time Category Alias rewrite, is the source of truth for redirects. The WordPress dump and `.export/uploads` stay so `copy-media` can refresh `/wp-content/uploads/`; they do not regenerate content.

## Considered Options

- Keep convert and merge fills after every rebuild.
- Bake later translations into the WordPress dump and reconvert.
```

After `0004` exists, delete `docs/adr/0002-translation-fills-merge.md`. Git keeps 0002.

Rewrite `docs/adr/0003-category-translation-group-ids.md` to:

```md
# Category translation-group ids

Category Archives need a Language Switcher across English, Greek, and German, but WordPress `term_id`, slug, and per-locale `cat-{term_id}` keys cannot join those siblings. Live `categories.json` stores the WPML translation-group id on each Category. German categories 9001–9004 reuse the English/Greek group ids (330, 341, 335, 334) so every archive can find its equivalents from `categories.json` alone.
```

ADR 0001 stays.

## 9. README

README develop flow matches **Sources of truth**. Drop convert and fills. Keep the dump-privacy sentence, `/wp-content/uploads/` sentence, and rally video URL.

## Verification

After cleanup:

- Convert, fills, gap-fill runbook, `posts.json`, and `pages.json` are gone.
- Image and body house style hold on every **Post** and **Page**.
- Each **Translation Group** matches the parity checklist, including EN-donor category trails.
- Locked slugs and 301s are in Markdown and `redirects.json`.
- Archive-card `alt` equals `featuredImageAlt` and the body lead alt; photo-less cards have no `<img>`; header logo `alt` is the `UI` string for that page language; **Page** layouts render no featured `<img>`.
- Day 1 DeepL output and logo alt have been skimmed.
- ADR 0004 exists, ADR 0002 is gone, ADR 0003 matches the rewrite above, ADR 0001 is unchanged.
- README matches the develop flow.
- `npm run build` succeeds.

## Out of scope

- Full editorial rewrite of machine translations, except the Day 1 DeepL rewrite.
- Moving media off `/wp-content/uploads/`.
- Rendering `featuredImage` in the **Post** layout. The lead image stays in the body.
- Deleting the WordPress dump or `.export/`.
- Changing DE **Primary Nav** off `/de/category/veranstaltungen`.
- Expanding Cyprus-court or announcement slugs.
