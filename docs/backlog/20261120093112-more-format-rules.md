---
created: 2026-11-20 20:31:12+11:00
status: todo
priority: low
---

# More format rules and a --check mode

`format` only aligns tables. Candidates:

- [ ] Heading spacing (two blank lines before, one after)
- [ ] Trailing whitespace
- [ ] Consistent list markers
- [ ] `--check`: exit non-zero when the file would change (for CI and hooks)

Sentence-case headings would change content, so at most a warning.
