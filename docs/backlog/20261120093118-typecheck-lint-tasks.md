---
created: 2026-11-20 20:31:18+11:00
status: todo
priority: medium
---

# Add type checking and linting to the workflow

`pyproject.toml` has `[tool.pyright]` but no poe task runs it, and there's no linter.

- [ ] `typecheck` poe task (pyright, strict)
- [ ] Optionally `ruff check`
- [ ] Fix what they report
