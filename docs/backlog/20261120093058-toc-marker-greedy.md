---
created: 2026-11-20 20:30:58+11:00
status: todo
priority: low
---

# {{TOC}} marker is replaced in code and whole containers

`_find_toc_placeholder` takes the first element of any kind whose text is exactly `{{TOC}}`:

- a `` `{{TOC}}` `` code span (documenting the marker) is replaced
- a blockquote or list item that contains only the marker is replaced whole

- [ ] Match only a `<p>` whose only content is the marker text
