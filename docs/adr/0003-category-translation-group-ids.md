# Category translation-group ids

Category Archives need a Language Switcher across English, Greek, and German, but WordPress `term_id`, slug, and per-locale `cat-{term_id}` keys cannot join those siblings. Convert now persists the WPML translation-group id on each Category, and Translation Fill Categories 9001–9004 reuse the English/Greek group ids (330, 341, 335, 334) so every archive can find its equivalents from `categories.json` alone.
