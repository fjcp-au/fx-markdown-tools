---
created: 2026-11-20 20:31:15+11:00
status: done
priority: high
---

# Sort out uncommitted deletions and untracked .microspace/

- `uv.lock` deleted but not committed: probably restore it, since every dependency is pinned
- `.claude/settings.json` deleted but not committed: commit the deletion if it's obsolete
- `.microspace/` untracked: commit it (its `.gitignore` already excludes local files)


## Outcome

- 2026-11-20: committed as they were, at the maintainer's request: `uv.lock` and `.claude/settings.json` deleted, `.microspace/.gitignore` updated
