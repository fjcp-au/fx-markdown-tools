---
created: 2026-11-20 20:31:00+11:00
status: todo
priority: low
---

# HTML to Markdown leaks <style> and <script> contents

In `markdown_generator/converter.py`, unknown tags fall through to their children's text, so `<style>`, `<script>`, `<head>` and `<title>` contents end up in the Markdown. Converting a page this tool generated brings back its CSS.

It's documented as fragments only, but nothing guards against it.

- [ ] Drop `style`, `script`, `noscript`, `template` (and `head`)
- [ ] Optionally: given a full page, convert only `<body>`
