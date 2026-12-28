---
created: 2026-11-20 20:30:56+11:00
status: todo
priority: medium
---

# --skip-unchanged fails when frontmatter is long

The `input-markdown-hash` comment is written after all the frontmatter comments, but `read_input_markdown_hash` searches only the first 8192 characters of the file (`_METADATA_HEAD_CHARS`). With enough frontmatter it is never found, so the page is always rebuilt.

- [ ] Write the hash comment first, or search all the comments before `<html>`
- [ ] Test with long frontmatter
