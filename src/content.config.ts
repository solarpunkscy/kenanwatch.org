import { defineCollection, z } from "astro:content";
import { glob } from "astro/loaders";

const entrySchema = z.object({
  title: z.string(),
  lang: z.enum(["en", "el", "de"]),
  translationKey: z.string(),
  slug: z.string(),
  path: z.string(),
  date: z.string(),
  categories: z.array(z.string()).default([]),
  featuredImage: z.string().nullable().optional(),
  featuredImageAlt: z.string().optional(),
  author: z.string(),
  wpId: z.string(),
});

const posts = defineCollection({
  loader: glob({
    pattern: "**/*.md",
    base: "./src/content/posts",
    generateId: ({ data, entry }) => String(data.wpId ?? entry),
  }),
  schema: entrySchema,
});

const pages = defineCollection({
  loader: glob({
    pattern: "**/*.md",
    base: "./src/content/pages",
    generateId: ({ data, entry }) => String(data.wpId ?? entry),
  }),
  schema: entrySchema,
});

export const collections = { posts, pages };
