---
title:  fx-markdown-tools Demo
author: Alex Example
date:   2025-01-15
tags:   [demo, markdown, example]
---

# fx-markdown-tools Demo Document

This document demonstrates the features of fx-markdown-tools' preprocessing and HTML conversion pipeline.

## Emoji Shortcodes :rocket:

fx-markdown-tools converts emoji shortcodes like `:rocket:` to actual emoji characters. Here are some examples:

- Checkmark: :white_check_mark:
- Warning: :warning:
- Star: :star:
- Heart: :heart:
- Thumbs up: :+1:
- Fire: :fire:
- Light bulb: :bulb:

## Comments

The following comments will be stripped during preprocessing:

<!-- This is a single-line comment that will be removed -->

<!-- 
This is a multi-line comment.
It spans multiple lines.
This will also be removed during preprocessing.
-->

Any content between comments remains visible.

---

## Tables

| Feature               | Status             | Notes                  |
| --------------------- | ------------------ | ---------------------- |
| Frontmatter stripping | :white_check_mark: | YAML metadata removed  |
| Emoji conversion      | :white_check_mark: | Shortcodes → Unicode   |
| Comment removal       | :white_check_mark: | HTML comments stripped |
| HR removal            | :warning:          | Optional via flag      |

## Code Blocks

Inline code like `print("Hello")` is preserved.

```python
def hello_world():
    """A simple greeting function."""
    print("Hello, fx-markdown-tools! 🎉")
    return True
```

## Blockquotes

> This is a blockquote. It can span multiple lines
> and will be nicely formatted in HTML output.
>
> — Anonymous

## Lists

### Unordered List

- First item
- Second item with **bold** and *italic*
- Third item with `inline code`
  - Nested item
  - Another nested item

### Ordered List

1. Step one:   write your markdown
2. Step two:   run `fx-markdown-tools preproc`
3. Step three: convert with `fx-markdown-tools convert`

## Links and Images

Check out the [fx_markdown-tools repository](https://github.com/example/fx-markdown-tools) for more information.

---

## Conclusion

This document demonstrates:

1. **Preprocessing**:   frontmatter, comments, and emoji shortcodes
2. **HTML conversion**: tables, code blocks, lists, and formatting

Run the following commands to process this file:

```bash
# Preprocess only (see the transformed markdown)
fx-markdown-tools preproc demo.md

# Convert to HTML
fx-markdown-tools convert demo.md
```
