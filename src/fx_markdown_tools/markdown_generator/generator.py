from __future__ import annotations

__all__ = ['MarkdownGenerator']

import sys

from ..fileio  import write_text_atomic
from ..options import MarkdownOptions

from .converter import html_text_to_markdown



class MarkdownGenerator:
    """
    Convert HTML fragments to Markdown.
    """

    def __init__(self, opts: MarkdownOptions) -> None:
        self.opts = opts

    def generate(self) -> None:
        if self.opts.html_file is None:
            html_text = sys.stdin.read()
        else:
            html_text = self.opts.html_file.read_text(encoding='utf-8')

        markdown, _ = html_text_to_markdown(html_text)

        if self.opts.md_file is None:
            print(markdown)
        else:
            write_text_atomic(self.opts.md_file, markdown)
