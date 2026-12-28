---
created: 2026-11-20 20:30:54+11:00
status: todo
priority: medium
---

# Page title extraction is fragile and unescaped

`get_page_title` (`html_generator/metadata.py`) takes the first line matching `^#\s+`:

- A `# comment` in a code block can become the title
- Setext H1s (`Title` / `===`) are missed
- Raw Markdown is kept (`**bold**`, links, `{.class}` attributes)
- The result goes into `<title>` via `str.format` without HTML-escaping, so `<` or `&` breaks it

Better: take the title from the rendered HTML (the `h1.title` element's text), then escape it.
