import type { CollectionEntry } from "astro:content";
import {
  allCategories,
  sortAlternates,
  type Alternate,
  type Category,
  type Lang,
} from "./site";

export const PAGE_SIZE = 20;
export const HOME_LEAD_KEY = "feb-2026-release";
export const HOME_MORE_COUNT = 4;

export type PostEntry = CollectionEntry<"posts">;

export function excerptFromMarkdown(body: string, max = 220): string {
  const lines = body.replace(/\r/g, "").split("\n");
  const chunks: string[] = [];

  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed) {
      if (chunks.length) break;
      continue;
    }
    if (
      trimmed.startsWith("![") ||
      trimmed.startsWith("<") ||
      trimmed.startsWith("#") ||
      trimmed.startsWith("---") ||
      trimmed.startsWith(">")
    ) {
      continue;
    }
    chunks.push(trimmed);
  }

  let text = chunks.join(" ");
  text = text.replace(/!\[[^\]]*\]\([^)]+\)/g, "");
  text = text.replace(/\[([^\]]+)\]\([^)]+\)/g, "$1");
  text = text.replace(/[*_`]/g, "");
  text = text.replace(/\s+/g, " ").trim();
  if (text.length <= max) return text;
  const cut = text.slice(0, max);
  const lastSpace = cut.lastIndexOf(" ");
  return `${(lastSpace > 80 ? cut.slice(0, lastSpace) : cut).trim()}…`;
}

export function postsForLang(posts: PostEntry[], lang: Lang): PostEntry[] {
  return posts
    .filter((post) => post.data.lang === lang)
    .sort((a, b) => b.data.date.localeCompare(a.data.date));
}

export function postsForCategory(posts: PostEntry[], category: Category): PostEntry[] {
  return postsForLang(posts, category.lang).filter((post) =>
    category.slugs.every((slug) => post.data.categories.includes(slug)),
  );
}

export function homeSelection(posts: PostEntry[], lang: Lang): {
  lead: PostEntry | undefined;
  more: PostEntry[];
} {
  const langPosts = postsForLang(posts, lang);
  const lead =
    langPosts.find((post) => post.data.translationKey === HOME_LEAD_KEY) ?? langPosts[0];
  const more = langPosts
    .filter((post) => post.data.translationKey !== lead?.data.translationKey)
    .slice(0, HOME_MORE_COUNT);
  return { lead, more };
}

export function childCategories(category: Category, posts: PostEntry[]): Category[] {
  return allCategories.filter(
    (entry) =>
      entry.lang === category.lang &&
      entry.parent === category.id &&
      postsForCategory(posts, entry).length > 0,
  );
}

export function leafCategoryFor(lang: Lang, slugs: string[]): Category | undefined {
  if (!slugs.length) return undefined;
  return allCategories.find(
    (category) =>
      category.lang === lang &&
      category.slugs.length === slugs.length &&
      category.slugs.every((slug, index) => slug === slugs[index]),
  );
}

export function postNeighbors(
  posts: PostEntry[],
  post: PostEntry,
): { newer?: PostEntry; older?: PostEntry } {
  const leaf = leafCategoryFor(post.data.lang, post.data.categories);
  const sequence = leaf
    ? postsForCategory(posts, leaf)
    : postsForLang(posts, post.data.lang);
  const index = sequence.findIndex((entry) => entry.id === post.id);
  if (index < 0) return {};
  return {
    newer: index > 0 ? sequence[index - 1] : undefined,
    older: index < sequence.length - 1 ? sequence[index + 1] : undefined,
  };
}

export function categoryByTrid(lang: Lang, trid: number): Category | undefined {
  return allCategories.find((entry) => entry.lang === lang && entry.trid === trid);
}

export function categoryPageCount(postCount: number): number {
  return Math.max(1, Math.ceil(postCount / PAGE_SIZE));
}

export function categoryPagePath(categoryPath: string, page: number): string {
  return page <= 1 ? categoryPath : `${categoryPath}/page/${page}`;
}

export function paginatePosts<T>(posts: T[], page: number): T[] {
  const start = (page - 1) * PAGE_SIZE;
  return posts.slice(start, start + PAGE_SIZE);
}

export function categoryPageAlternates(
  category: Category,
  page: number,
  posts: PostEntry[],
): Alternate[] {
  const siblings =
    category.trid == null
      ? [category]
      : allCategories.filter((entry) => entry.trid === category.trid);

  return sortAlternates(
    siblings.map((sibling) => {
      const total = categoryPageCount(postsForCategory(posts, sibling).length);
      const targetPage = page <= total ? page : 1;
      return { lang: sibling.lang, path: categoryPagePath(sibling.path, targetPage) };
    }),
  );
}

export function categoryArchivePaths(posts: PostEntry[]): {
  path: string;
  id: string;
  page: number;
}[] {
  const paths: { path: string; id: string; page: number }[] = [];
  for (const category of allCategories) {
    const total = categoryPageCount(postsForCategory(posts, category).length);
    for (let page = 1; page <= total; page += 1) {
      paths.push({
        path: categoryPagePath(category.path, page),
        id: String(category.id),
        page,
      });
    }
  }
  return paths;
}

export function homeDoors(lang: Lang): { name: string; path: string; trid: number }[] {
  return [331, 337, 330]
    .map((trid) => categoryByTrid(lang, trid))
    .filter((category): category is Category => !!category)
    .map((category) => ({ name: category.name, path: category.path, trid: category.trid! }));
}
