---
created: 2026-11-20 20:31:04+11:00
status: todo
priority: low
---

# Implement the preprocessor as a markdown-it-py extension

TODO in the `Preprocessor` docstring. Working on tokens rather than raw text would fix [[20261120093052-hr-stripping-code-blocks]] and [[20261120093053-preprocessor-ignores-code]] at the root.

The text-to-text `preproc` command must keep working (it outputs Markdown, not HTML), so this may mean a token-aware text pass rather than a rendering extension.
