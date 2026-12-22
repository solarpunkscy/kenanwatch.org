# Kenan Ayas Watch archive

Public static archive of the Kenan Ayas Watch site: published posts and pages in English, Greek, and German.

## Language

**Category**:
A topic used to group **Posts**, with a language-local name and a hierarchical slug trail.
_Avoid_: Tag, taxonomy (as a user-facing word)

**Category Archive**:
The page that lists every **Post** in one **Category**, at a language-prefixed archive URL.
_Avoid_: Index, feed (for this page)

**Canonical Category Archive URL**:
The preferred **Category Archive** path: `/category/...` in English, `/el/kathgoria/...` in Greek, `/de/category/...` in German.
_Avoid_: Bare prefix path (as the preferred URL)

**Category Alias**:
A secondary path built from the **Category** slug trail (for example `/news/press-releases` or `/el/nea`) that resolves to the same **Category Archive** as the **Canonical Category Archive URL**.
_Avoid_: Permalink, shortlink

**Permalink Prefix**:
The **Category** slug trail embedded in a **Post** URL before the post slug (for example `/news/press-releases/` in `/news/press-releases/some-slug`).
_Avoid_: Category Archive URL

**Category Trail**:
The ordered ancestor chain of **Categories** for a **Post**, shown as links to each **Category Archive**.
_Avoid_: Breadcrumb (unless we later mean a fuller page path including Home)

**Post Neighbors**:
The newer and older **Posts** beside a **Post** in the same leaf **Category Archive**, following that archive’s reverse-chronological order.
_Avoid_: Previous post, next post (as sequential labels)

**Post**:
A published article in one language, with one canonical hierarchical URL.
_Avoid_: Article (as the content type name), entry

**Featured Image**:
A **Post** photo used as that **Post**'s archive-card image. It may be the same file as the **Lead Image**.
_Avoid_: Thumbnail, hero

**Lead Image**:
The first body photo of a **Post** or **Page**.
_Avoid_: Featured image (when meaning the body photo), hero

**Placeholder Featured Image**:
A stand-in photo for a **Post** that had no real photo of its own. In this archive that stand-in is a nearly blank field. It is not a **Conversion Artifact**, because it was published on the **Post**.
_Avoid_: Default featured image, fallback image, Conversion Artifact

**Page**:
A standing site page such as About or How you can help, not listed in category archives.
_Avoid_: Static page (redundant here)

**Translation Group**:
The set of **Posts** or **Pages** that are language variants of one another.
_Avoid_: Locale set, translation family, trid (as a user-facing word)

**Translation Gap**:
A language missing from a **Translation Group**, or a **Category** missing from a language’s category tree.
_Avoid_: Missing locale, incomplete translation (as the gap name)

**Conversion Artifact**:
Leftover Markdown, HTML, or CMS text from the WordPress conversion that is not part of the published **Post** or **Page** wording.
_Avoid_: Migration junk, WP residue

**Home**:
The language landing page of the archive: `/` in English, `/el` in Greek, and `/de` in German.
_Avoid_: Index, front page, blog home

**Primary Nav**:
The language-local header menu matching the live curated tree: Home, Trial and News (with their live submenus), and About. Language switching stays outside this menu.
_Avoid_: Divi menu, top-menu (as the product name)

**Language Switcher**:
The header, **Site Footer**, and in-article control that moves to the equivalent **Post**, **Page**, **Category Archive**, Home, or 404 in another language, omitting any language with a **Translation Gap**.
_Avoid_: Locale picker, WPML switcher

**Site Footer**:
The page footer with About, How you can help, RSS, **Language Switcher** links, the curated Trial and News **Category** links from **Primary Nav**, and the Media **Category Archive**, without site contact email.
_Avoid_: Widget area
