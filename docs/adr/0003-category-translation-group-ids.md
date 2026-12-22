# Category translation-group ids

Category Archives need a Language Switcher across English, Greek, and German, but WordPress `term_id`, slug, and per-locale `cat-{term_id}` keys cannot join those siblings. Live `categories.json` stores the WPML translation-group id on each Category. German categories 9001–9004 reuse the English/Greek group ids (330, 341, 335, 334) so every archive can find its equivalents from `categories.json` alone.
