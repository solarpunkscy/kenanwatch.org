import { allCategories, type Lang } from "./site";

export type NavLink = {
  label: string;
  href: string;
  children?: NavLink[];
};

/** Curated Primary Nav trees matching live kenanwatch.org top menus. */
export const PRIMARY_NAV: Record<Lang, NavLink[]> = {
  en: [
    { label: "Home", href: "/" },
    {
      label: "The Trial",
      href: "/category/trial",
      children: [
        {
          label: "Cyprus: Larnaca District Court",
          href: "/category/trial/cyprus-larnaca-district-court",
        },
        {
          label: "Cyprus: Supreme Court",
          href: "/category/trial/cyprus-supreme-court",
        },
        {
          label: "Germany: Higher Regional Court of Hamburg",
          href: "/category/trial/germany-federal-court-of-justice",
        },
      ],
    },
    {
      label: "News",
      href: "/category/news",
      children: [
        { label: "Interviews", href: "/category/news/interviews" },
        { label: "Articles", href: "/category/news/articles" },
        { label: "Press Releases", href: "/category/news/press-releases" },
        { label: "For Kenan", href: "/category/news/six-articles-for-kenan" },
        { label: "Events", href: "/category/media/campaigns/events" },
      ],
    },
    { label: "About", href: "/about" },
  ],
  el: [
    { label: "Αρχική", href: "/el" },
    {
      label: "Η Δίκη",
      href: "/el/kathgoria/h-dikh",
      children: [
        {
          label: "Κύπρος: Επαρχιακό Δικαστήριο Λάρνακας",
          href: "/el/kathgoria/h-dikh/kupros-eparxiako-dikasthrio-larnakas",
        },
        {
          label: "Κύπρος: Ανώτατο Δικαστήριο",
          href: "/el/kathgoria/h-dikh/kupros-anwtato-dikasthrio",
        },
        {
          label: "Γερμανία: Ανώτατο Περιφερειακό Δικαστήριο Αμβούργου",
          href: "/el/kathgoria/h-dikh/germania-omospondiako-dikasthrio-dikaiosunhs",
        },
      ],
    },
    {
      label: "Νέα",
      href: "/el/kathgoria/nea",
      children: [
        { label: "Συνεντεύξεις", href: "/el/kathgoria/nea/sunenteukseis" },
        { label: "Άρθρα", href: "/el/kathgoria/nea/arthra" },
        { label: "Δελτία Τύπου", href: "/el/kathgoria/nea/deltia-tupou" },
        { label: "Για τον Κενάν", href: "/el/kathgoria/nea/gia-ton-kenan" },
        {
          label: "Εκδηλώσεις",
          href: "/el/kathgoria/arxeiwn-polumeswn/kampanies/ekdiloseis",
        },
      ],
    },
    { label: "Το Παρατηρητήριο", href: "/el/to-parathrhthrio" },
  ],
  de: [
    { label: "Home", href: "/de" },
    {
      label: "Die Gerichtsverfahren",
      href: "/de/category/die-gerichtsverfahren",
      children: [
        {
          label: "Zypern: Bezirksgericht Larnaca",
          href: "/de/category/die-gerichtsverfahren/zypern-bezirksgericht-larnaca",
        },
        {
          label: "Zypern: Oberster Gerichtshof",
          href: "/de/category/die-gerichtsverfahren/zypern-oberster-gerichtshof",
        },
        {
          label: "Deutschland: Oberlandesgericht Hamburg",
          href: "/de/category/die-gerichtsverfahren/deutschland-oberlandesgericht-hamburg",
        },
      ],
    },
    {
      label: "Nachrichten",
      href: "/de/category/nachrichten",
      children: [
        { label: "Interviews", href: "/de/category/nachrichten/interviews-de" },
        { label: "Artikel", href: "/de/category/nachrichten/artikel" },
        {
          label: "Presseerklärungen",
          href: "/de/category/nachrichten/presseerklaerungen",
        },
        { label: "Für Kenan", href: "/de/category/nachrichten/fuer-kenan" },
        { label: "Veranstaltungen", href: "/de/category/veranstaltungen" },
      ],
    },
    { label: "Über uns", href: "/de/ueber-uns" },
  ],
};

/** Footer category columns: Trial, News, and Media. */
export function footerCategoryColumns(lang: Lang): NavLink[] {
  const trialNews = PRIMARY_NAV[lang].filter((item) => item.children?.length);
  const media = allCategories.find((category) => category.lang === lang && category.trid === 330);
  if (!media) return trialNews;
  const children = allCategories
    .filter((category) => category.lang === lang && category.parent === media.id)
    .map((category) => ({ label: category.name, href: category.path }));
  return [...trialNews, { label: media.name, href: media.path, children }];
}
