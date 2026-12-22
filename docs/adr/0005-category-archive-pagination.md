# Category Archive pagination URLs

Long **Category Archives** are paginated at 20 **Posts** per page. Page 1 stays on the **Canonical Category Archive URL**. Later pages use a `/page/N` segment under that path, including `/el/kathgoria/.../page/N` and `/de/category/.../page/N`. Numeric suffixes such as `/category/news/2` were rejected because they look like missing **Post** slugs; query strings were rejected because this archive uses file URLs without trailing slashes.

## Considered Options

- `/category/news/2`
- `?page=2` on the canonical archive URL
