---
created: 2026-11-20 20:30:53+11:00
status: todo
priority: high
---

# Preprocessor transforms text inside code spans and blocks

The preprocessor works on raw text, so code is treated like prose:

- `:emoji:` shortcodes in code are converted: `examples/demo.md` has `` `:rocket:` ``, and the output shows 🚀 (confirmed)
- `{{references}}` in code would be expanded, and `<!-- comments -->` stripped (from reading the code)
- So documents can't show the tool's own syntax

- [ ] Skip fenced code, indented code and inline code spans for every step
- [ ] Tests

Related: [[20261120093104-preprocessor-as-markdown-it-extension]]
