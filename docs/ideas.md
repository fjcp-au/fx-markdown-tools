# Ideas

- Assume output filename from input filename (if given)

- can some or all of this be replaced by pandoc?

- Allow basic extensions via tagged regexes in a config file

- Footnotes (`[^1]`): not supported yet, because the `commonmark` preset in `html_generator/html_body.py` has no footnote rule. Add `.use(footnote_plugin)` from `mdit_py_plugins.footnote` (already a dependency). It appends `<hr class="footnotes-sep">` and `<section class="footnotes">` at the end of the document, which `_wrap_h1_sections` would then pull into the last H1's `<section>`. Check that against the CSS and against the Confluence title stripping, and add a test.
