---
created: 2026-11-20 20:31:02+11:00
status: todo
priority: medium
---

# Derive the output filename from the input filename

From `docs/ideas.md`: with no `-o`, every command writes to stdout. Offer a default named after the input:

- `preproc` → `.mdpp`
- `convert` → `.html` / `.md`
- `format` already has `-w`

Decide whether it's the default or behind a flag (stdout is the current behaviour others may rely on: a breaking change if made the default).

- [ ] Rename or fix `test_file_default_output_uses_mdpp_suffix`, which passes the path explicitly
- [ ] Remove the line from `docs/ideas.md` once done

Related: [[20261120093110-batch-mode]]
