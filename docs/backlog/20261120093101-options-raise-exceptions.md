---
created: 2026-11-20 20:31:01+11:00
status: todo
priority: medium
---

# Option errors exit 1 instead of raising

Four `sys.exit(1) # TODO: Raise an exception` remain in `options.py`:

- `-y` names a variables file that doesn't exist
- `-c` names a CSS file that doesn't exist
- `format -w` without `-i`
- `preproc` with no processing flag

`Options.from_args()` runs before `main()`'s `try`, so these exit 1 while every other error exits 2 (a missing `-j` file exits 2, a missing `-c` file exits 1).

- [ ] Raise exceptions; move `Options.from_args()` inside the `try`
- [ ] One exit code for all errors; tests
