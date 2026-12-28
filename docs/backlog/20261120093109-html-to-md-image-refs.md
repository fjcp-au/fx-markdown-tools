---
created: 2026-11-20 20:31:09+11:00
status: todo
priority: low
---

# Use or drop the image refs collected by HTML to Markdown

`html_text_to_markdown` returns every `<img src>` it sees, but `MarkdownGenerator.generate` throws them away (`markdown, _ = ...`).

Either use them (e.g. list them, or download images next to the output) or remove the feature and simplify the API.
