import categories from "../data/categories.json";

export type Lang = "en" | "el" | "de";

export const LANGS: Lang[] = ["en", "el", "de"];
export const LANG_ORDER: Lang[] = ["en", "el", "de"];

export type Alternate = { lang: Lang; path: string };

export const UI = {
  en: {
    siteTitle: "Kenan Ayas Watch",
    tagline: "Follow the developments of the trial of Kenan Ayas",
    home: "Home",
    about: "About",
    help: "How you can help",
    latest: "Latest posts",
    category: "Category",
    published: "Published",
    language: "Language",
    menu: "Menu",
    rss: "RSS",
    notFoundTitle: "Page not found",
    notFoundBody: "The page you requested is not in this archive.",
    aboutPath: "/about",
    helpPath: "/how-to-help",
    homePath: "/",
    feedPath: "/feed",
    logoAlt: "Kenan Ayaz Observatory Logo Black Transparent",
  },
  el: {
    siteTitle: "Kenan Ayas Watch",
    tagline: "Παρακολουθήστε τις εξελίξεις της δίκης του Κενάν Αγιάς",
    home: "Αρχική",
    about: "Το Παρατηρητήριο",
    help: "Πώς μπορείς να βοηθήσεις",
    latest: "Τελευταία άρθρα",
    category: "Κατηγορία",
    published: "Δημοσιεύτηκε",
    language: "Γλώσσα",
    menu: "Μενού",
    rss: "RSS",
    notFoundTitle: "Η σελίδα δεν βρέθηκε",
    notFoundBody: "Η σελίδα που ζητήσατε δεν υπάρχει σε αυτό το αρχείο.",
    aboutPath: "/el/to-parathrhthrio",
    helpPath: "/el/pws-mporeis-na-bohthhseis",
    homePath: "/el",
    feedPath: "/el/feed",
    logoAlt: "Μαύρο διαφανές λογότυπο του Παρατηρητηρίου Kenan Ayaz",
  },
  de: {
    siteTitle: "Kenan Ayas Watch",
    tagline: "Die Entwicklungen im Prozess gegen Kenan Ayas verfolgen",
    home: "Startseite",
    about: "Über uns",
    help: "Wie ihr helfen könnt",
    latest: "Neueste Beiträge",
    category: "Kategorie",
    published: "Veröffentlicht",
    language: "Sprache",
    menu: "Menü",
    rss: "RSS",
    notFoundTitle: "Seite nicht gefunden",
    notFoundBody: "Die angeforderte Seite ist in diesem Archiv nicht vorhanden.",
    aboutPath: "/de/ueber-uns",
    helpPath: "/de/wie-ihr-helfen-koennt",
    homePath: "/de",
    feedPath: "/de/feed",
    logoAlt: "Schwarzes, transparentes Logo des Kenan Ayaz Observatory",
  },
} as const;

export const LANG_LABEL: Record<Lang, string> = {
  en: "English",
  el: "Ελληνικά",
  de: "Deutsch",
};

export type Category = {
  id: number;
  lang: Lang;
  name: string;
  slug: string;
  slugs: string[];
  path: string;
  parent: number;
  trid?: number;
};

export const allCategories = categories as Category[];

export function categoriesFor(lang: Lang): Category[] {
  return allCategories.filter((category) => category.lang === lang);
}

export function sortAlternates(alternates: Alternate[]): Alternate[] {
  return [...alternates].sort(
    (a, b) => LANG_ORDER.indexOf(a.lang) - LANG_ORDER.indexOf(b.lang),
  );
}

export const HOME_ALTERNATES: Alternate[] = [
  { lang: "en", path: "/" },
  { lang: "el", path: "/el" },
  { lang: "de", path: "/de" },
];

export const NOT_FOUND_ALTERNATES: Alternate[] = [
  { lang: "en", path: "/404" },
  { lang: "el", path: "/el/404" },
  { lang: "de", path: "/de/404" },
];

export function categoryAlternates(category: Category): Alternate[] {
  if (category.trid == null) {
    return [{ lang: category.lang, path: category.path }];
  }
  return sortAlternates(
    allCategories
      .filter((entry) => entry.trid === category.trid)
      .map((entry) => ({ lang: entry.lang, path: entry.path })),
  );
}

export function formatDate(value: string, lang: Lang): string {
  const date = new Date(value.replace(" ", "T"));
  return new Intl.DateTimeFormat(lang === "el" ? "el-GR" : lang === "de" ? "de-DE" : "en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(date);
}

export function stripPath(path: string): string {
  return path.replace(/^\//, "");
}

/** Bare Category Alias path for a Canonical Category Archive URL, or null if none. */
export function categoryAliasPath(category: Category): string | null {
  const path = category.path;
  let alias: string | null = null;
  if (category.lang === "en" && path.startsWith("/category/")) {
    alias = path.slice("/category".length);
  } else if (category.lang === "el" && path.includes("/kathgoria/")) {
    alias = path.replace("/kathgoria/", "/");
  } else if (category.lang === "de" && path.includes("/category/")) {
    alias = path.replace("/category/", "/");
  }
  if (!alias || alias === path || alias === "/" || alias === "/el" || alias === "/de") {
    return null;
  }
  return alias;
}

export function categoryAliasRedirects(): Record<string, string> {
  const redirects: Record<string, string> = {};
  for (const category of allCategories) {
    const alias = categoryAliasPath(category);
    if (alias) redirects[alias] = category.path;
  }
  return redirects;
}

/** Ancestor Category Trail for a post's category slug list, root → leaf. */
export function categoryTrailFor(
  lang: Lang,
  slugs: string[],
): { name: string; path: string }[] {
  if (!slugs.length) return [];
  const trail: { name: string; path: string }[] = [];
  for (let i = 0; i < slugs.length; i += 1) {
    const prefix = slugs.slice(0, i + 1);
    const match = allCategories.find(
      (category) =>
        category.lang === lang &&
        category.slugs.length === prefix.length &&
        category.slugs.every((slug, index) => slug === prefix[index]),
    );
    if (match) trail.push({ name: match.name, path: match.path });
  }
  return trail;
}
