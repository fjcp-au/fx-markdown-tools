---
created: 2026-11-20 20:30:55+11:00
status: todo
priority: medium
---

# --skip-unchanged ignores changes to CSS, JS, variables and options

`--skip-unchanged` compares only the SHA-256 of the input Markdown. A page is kept, stale, when only these changed:

- the CSS file (`-c` or the companion `.css`), or the JS file (`-j`)
- `variables.yaml`
- the options (`-r`, `-n`, `-k`)
- the tool's version (template, default CSS, rendering)

Option: hash all of these together into the recorded value (and rename the key, or add a second one). Update `docs/design.md`.
