---
created: 2026-11-20 20:31:07+11:00
status: todo
priority: medium
---

# HTML page template improvements

- [ ] Add `<meta name="viewport" content="width=device-width, initial-scale=1">`: pages render poorly on phones
- [ ] `lang="en"` is hardcoded; take it from frontmatter (`lang`) when present
- [ ] Omit the `<script>` element when there's no JS
- [ ] Sanitise metadata comment keys as values already are (`_format_metadata`)
