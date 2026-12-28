---
created: 2026-11-20 20:31:05+11:00
status: todo
priority: low
---

# Consider section wrapping for all heading levels

TODO in `html_body.py`: only `<h1>` and its following siblings are wrapped in a `<section>`. Consider nested sections for `h2`–`h6`.

Check downstream users of the `section` classes (CSS, Confluence publishing) before changing. Update `docs/design.md`.
