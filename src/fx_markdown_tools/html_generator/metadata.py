from __future__ import annotations

__all__ = ['get_page_title', 'INPUT_MARKDOWN_HASH_KEY', 'hash_markdown_text', 'read_input_markdown_hash']

import hashlib
import re

from pathlib import Path

from ..datatypes import HTMLText, MarkdownText, PageTitle


# Metadata key under which the hash of the input Markdown is recorded in the generated HTML
INPUT_MARKDOWN_HASH_KEY = 'input-markdown-hash'

# The metadata comments sit at the very top of the page, before <html>
_METADATA_HEAD_CHARS = 8192



def get_page_title(md_file: Path | None, md_body: MarkdownText) -> PageTitle:
    """
    The page title is the text of the first H1 in the markdown body.
    - Falls back to the file stem if no H1 is present.
    """

    if m := re.search(r'^#\s+(.+)', md_body, re.MULTILINE):
        return m.group(1).strip()

    return md_file.stem if md_file is not None else 'Untitled'



def hash_markdown_text(md_text: MarkdownText) -> str:
    """Hash of the input Markdown, as recorded in the generated HTML's metadata comments."""

    return hashlib.sha256(md_text.encode('utf-8')).hexdigest()



def read_input_markdown_hash(html_file: Path) -> str | None:
    """
    The input Markdown hash recorded in an existing HTML file's metadata comments, if there is one.
    - Returns None if the file can't be read, or has no such comment
    """

    try:
        html_head: HTMLText = html_file.read_text(encoding='utf-8')[:_METADATA_HEAD_CHARS]
    except OSError:
        return None

    m = re.search(rf'<!--\s*{re.escape(INPUT_MARKDOWN_HASH_KEY)}:\s*(\S+)\s*-->', html_head)

    return m.group(1) if m else None
