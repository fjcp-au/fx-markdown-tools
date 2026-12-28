# fx-markdown-tools design

fx-markdown-tools is a Python library (with a CLI) for working with Markdown documents.

It provides preprocessing, formatting, and HTML/Markdown conversion.



# Architecture overview

The library is organized into several independent modules, unified by a single CLI:

```
fx_markdown_tools
├── cli.py                 # Unified CLI with subcommands
├── fileio.py              # Atomic file writing
├── preprocessor.py        # Markdown preprocessing
├── formatter.py           # Markdown tidying (table alignment)
├── html_generator/        # Markdown → HTML
└── markdown_generator/    # HTML → Markdown
```


# Modules


## preprocessor

**Purpose**: Transform raw Markdown before conversion.

**Key class**: `Preprocessor`

- `process_markdown_file()` — read (file or stdin), process, write (file or stdout)
- `process_markdown_text()` — process a string, return the result and parsed metadata

**Features**:

| Feature                     | Description                                         |
|-----------------------------|-----------------------------------------------------|
| `{{reference}}` expansion   | Substitute frontmatter values (dot paths, recursive) |
| Shared variables file       | Extra `{{reference}}` values from a YAML file       |
| Strip frontmatter           | Remove YAML `---` block                             |
| Strip comments              | Remove HTML `<!-- -->` comments                     |
| Strip horizontal rules      | Remove `---`, `***`, `___` dividers                 |
| Collapse blank lines        | Reduce multiple blank lines to one                  |
| Emoji shortcode conversion  | Convert `:rocket:` to 🚀                            |

**Reference expansion is recursive**: a substituted value is itself scanned for
`{{reference}}` placeholders, so values can be built from other values.

```yaml
A: "aaa {{B}} ccc"
B: "bbb"
```

`x {{A}} x` becomes `x aaa bbb ccc x`.

- Frontmatter and variables-file values are both expanded this way
- A reference that reappears while expanding itself is a cycle, and is left
  unexpanded (as `{{A}}`) rather than recursed into forever
- Repeating the same reference side by side is not a cycle — only nesting within
  its own expansion is

**Shared variables file**: a YAML file of values that are available to `{{reference}}`
expansion in every document, as though they were in its frontmatter.

- The file must hold a top-level YAML mapping; nested mappings are reachable by dot path
- Its values are only ever substituted into the text — they are *not* part of the
  document's metadata, so they never reach the generated HTML's metadata comments
- A document's own frontmatter wins where both define the same key
- Chosen with `-y`/`--variables`, which must name a file that exists
- With no `-y`, `variables.yaml` in the current directory is used if present, and no
  variables file is used otherwise

**Custom emoji aliases** (in addition to the `emoji` package's GitHub aliases):

| Shortcode  | Resolves to     | Emoji |
|------------|-----------------|-------|
| `:tick:`   | `:check_mark:`  | ✔️    |
| `:cross:`  | `:cross_mark:`  | ❌    |

**Dependencies**: `emoji`, `python-frontmatter`, `pyyaml`



## formatter

**Purpose**: Tidy up the formatting of Markdown, leaving its content unchanged.

**Key class**: `Formatter`

- `format_markdown_file()` — read (file or stdin), format, write (file or stdout)
- `format_markdown_text()` — format a string, return the result

**Features**:

| Feature          | Description                                                        |
|------------------|--------------------------------------------------------------------|
| Table alignment  | Pad the cells of each GFM pipe table so its columns line up        |

**Table formatting behaviour**:

- A table is a line containing `|` followed by a delimiter row with the same number of cells
- Column widths are measured in terminal columns, so CJK characters and emoji count as two
- Each column's alignment markers (`:---`, `:---:`, `---:`) are preserved, and cells are padded to match
- Missing leading/trailing pipes are added; rows shorter/longer than the header are padded/truncated
- Escaped pipes (`\|`) don't split cells
- The table's indentation is preserved, and lines inside fenced code blocks are left untouched
- Formatting is idempotent

**In-place editing**: `-w`/`--in-place` writes the result back to the input file
(mutually exclusive with `-o`, and an error when reading from stdin).

**Dependencies**: none (standard library only)



## fileio

**Purpose**: Shared file I/O helpers.

**Key function**:

- `write_text_atomic()` — write text to a path atomically

Every command writes its output through this rather than `Path.write_text()`, so:

- A reader sees either the old file or the new one, never a half-written one
- An interrupted or failed write leaves the original file intact
- Writing a file that is also being read from (in-place editing) is safe

Implemented by writing to a temporary file in the target's directory, then
`os.replace()`-ing it over the target (same directory keeps the rename on one
filesystem, which is what makes it atomic). An existing target's permissions are
carried over; a new file gets the usual umask-derived mode rather than
`mkstemp`'s `0600`.

**Dependencies**: none (standard library only)



## html_generator

**Purpose**: Convert Markdown to styled HTML pages.

**Pipeline**:

1. Preprocess with `preprocessor`
2. Render to HTML with `markdown-it-py` + plugins
3. Post-process with BeautifulSoup (sections, TOC, table classes)
4. Wrap in HTML template with embedded CSS/JS

**Key class**: `HTMLGenerator`

- `generate()` — full input-to-output conversion (driven by `HTMLOptions`)

**Key function**:

- `markdown_text_to_html_body()` — text to HTML fragment

**Plugins enabled**:

- Admonitions (`!!!` blocks)
- Anchors (heading IDs)
- Attributes (`{.class #id}`)
- Frontmatter (parsed and stripped)
- Tables, strikethrough, smartquotes

**Post-processing (BeautifulSoup)**:

| Step                | Behaviour                                                                                |
|---------------------|------------------------------------------------------------------------------------------|
| Mark title H1       | Adds `class="title"` to the first `<h1>` so downstream tools can identify/strip it       |
| Wrap H1 sections    | Wraps each `<h1>` and following siblings in a `<section>`; copies the H1 `id` to `class` |
| Insert TOC          | Replaces a `{{TOC}}` placeholder with a `<div class="toc">` wrapping a nested `<ul>` (skipping the first heading) |
| Table column classes| Slugifies each `<th>` text into a class and applies it to all `<td>` in the column       |
| Rewrite Markdown links| Relative `<a href>` links to Markdown files (`.md`, `.markdown`, `.mdown`, `.mkd`, `.mdpp`) get a `.html` suffix instead, so they point at the generated page; query and fragment are preserved. Absolute and protocol-relative URLs, bare fragments and non-Markdown targets are untouched. Disabled by `--keep-md-links` |

**Metadata comments**: the document's frontmatter is written out as `<!-- key: value -->`
comments above `<html>`, along with `input-markdown-hash` — the SHA-256 of the input Markdown
exactly as it was read, before preprocessing.

**Skipping unchanged pages**: `-s`/`--skip-unchanged` (Markdown → HTML only) hashes the input
and compares it with the `input-markdown-hash` comment in the existing output file. If they
match, nothing is written and `Skipped (unchanged): <file>` is printed. Conversion goes ahead
as normal in every other case — no `-o` output file, no existing output file, no hash comment
in it, or a hash that differs.

**CSS**: the stylesheet embedded in the generated page is chosen like this:

- Chosen with `-c`/`--css`, which must name a file that exists
- With no `-c`, a `.css` file sitting next to the input file with the same name
  (`notes.md` → `notes.css`) is used if present
- Otherwise the built-in `default.css` is embedded

Preprocessing here always runs with the same fixed settings (`-r` only chooses whether
horizontal rules are stripped), including picking up a `variables.yaml` variables file if
one is in the current directory. There is no `--variables` flag: for control over
preprocessing, run `preproc` yourself and then `convert -n`.

Final HTML is reformatted by a custom serialiser (`format_html_page`) that produces stable, indented output suitable for diffing.

**Dependencies**: `markdown-it-py`, `mdit-py-plugins`, `beautifulsoup4`



## markdown_generator

**Purpose**: Convert plain HTML fragments to Markdown.

Operates on ordinary HTML only (no Confluence Storage Format or similar dialects).

**Key class**: `MarkdownGenerator`

- `generate()` — full input-to-output conversion (driven by `MarkdownOptions`)

**Key function**:

- `html_text_to_markdown()` — HTML fragment to `(markdown, image_refs)`, where `image_refs` lists every `<img src>` encountered, in first-seen order

**Behaviour**:

| Feature              | Notes                                                                 |
|-----------------------|------------------------------------------------------------------------|
| Headings, emphasis    | `<h1>`-`<h6>`, `<strong>`/`<b>`, `<em>`/`<i>`, `<u>`, `<s>`/`<strike>`/`<del>` |
| Lists                 | `<ul>`/`<ol>`, nested lists indented under their parent `<li>`         |
| Links & images        | `<a href>` → `[text](href)`; `<img src>` → `![alt](src)` + collected ref |
| Code                  | `<code>` inline; `<pre>`/`<pre><code class="language-x">` fenced blocks |
| Tables                | `<table>` → GFM pipe tables (synthesises a blank header row if no `<thead>`) |
| Admonitions           | `<div class="admonition <type>">` → blockquote with an emoji prefix for known types |
| Checkboxes            | `<input type="checkbox">` → `[ ]` / `[x]`                              |

Uses `lxml` for HTML parsing (lenient parser recovers from malformed markup).

**Dependencies**: `lxml`



# CLI

Single entry point with subcommands:

```
fx-markdown-tools preproc [options] <file>   # Preprocess markdown
fx-markdown-tools convert [options] <file>   # Convert Markdown <-> HTML (direction guessed
                                              # from the file extension, or set with -f)
fx-markdown-tools format  [options] <file>   # Tidy up Markdown formatting (currently tables;
                                              # -w edits the file in place)
```



# Data flow

```
                     ┌──────────────────┐
                     │ Source .md       │
                     └────────┬─────────┘
                              │
                              ▼
                     ┌──────────────────┐
                     │ preprocessor     │
                     │ (expand, strip)  │
                     └────────┬─────────┘
                              │
                              ▼
                     ┌──────────────────┐
                     │ html_generator   │
                     │ (render, wrap)   │
                     └────────┬─────────┘
                              │
                              ▼
                     ┌─────────────────┐
                     │ Output .html    │
                     └─────────────────┘
```
