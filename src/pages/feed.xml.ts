import rss from "@astrojs/rss";
import { getCollection } from "astro:content";
import type { APIRoute } from "astro";

export const GET: APIRoute = async (context) => {
  const posts = (await getCollection("posts"))
    .filter((post) => post.data.lang === "en")
    .sort((a, b) => b.data.date.localeCompare(a.data.date));
  return rss({
    title: "Kenan Ayas Watch",
    description: "Follow the developments of the trial of Kenan Ayas",
    site: context.site ?? "https://www.kenanwatch.org",
    items: posts.map((post) => ({
      title: post.data.title,
      pubDate: new Date(post.data.date.replace(" ", "T")),
      link: post.data.path,
    })),
  });
};
