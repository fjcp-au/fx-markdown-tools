---
created: 2026-11-20 20:31:08+11:00
status: todo
priority: low
---

# Add --variables to convert

`convert` always picks up `variables.yaml` from the current directory, so its output depends on where it's run, and there's no way to choose another file or turn it off.

- [ ] `-y`/`--variables` on `convert`, same rules as `preproc`
- [ ] A way to use no variables file
- [ ] Update `docs/design.md` (which says there is no such flag)
