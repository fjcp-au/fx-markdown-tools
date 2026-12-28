---
created: 2026-11-20 20:30:52+11:00
status: todo
priority: high
---

# Horizontal-rule stripping corrupts code blocks and misses rules

`_strip_horizontal_rules` (`preprocessor.py`, used by `preproc -d` and `convert -r`) is a single regex that needs a blank line before the rule. Confirmed by running it (2026-11-19):

| Input                                           | Result                      |
| ----------------------------------------------- | --------------------------- |
| `---` after a blank line in a fenced code block | **wrongly stripped**        |
| Rule on the first line                          | not stripped                |
| `***` straight after a paragraph                | not stripped (it is a rule) |
| Spaced rules (`- - -`, `* * *`)                 | not stripped                |
| Rule at end of file, no trailing newline        | not stripped                |
| Two rules in a row                              | only the first stripped     |

`para\n---` is correctly left alone (a setext heading).

- [ ] Never touch fenced or indented code
- [ ] Handle the missed cases above
- [ ] Tests for each case
- [ ] Remove the TODO in the docstring

Related: [[20261120093104-preprocessor-as-markdown-it-extension]]
