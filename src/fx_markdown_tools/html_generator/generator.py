from __future__ import annotations

__all__ = ['HTMLGenerator']

import sys

from ..fileio       import write_text_atomic
from ..options      import HTMLOptions, PreprocessOptions
from ..preprocessor import Preprocessor

from .html_body import markdown_text_to_html_body
from .html_page import make_html_page, format_html_page
from .metadata  import INPUT_MARKDOWN_HASH_KEY, get_page_title, hash_markdown_text, read_input_markdown_hash



class HTMLGenerator:
    """
    Convert Markdown files to styled HTML pages.

    The pipeline is:
    1. Preprocess Markdown (expand references, strip frontmatter/comments, etc.)
    2. Render to HTML body via markdown-it-py + plugins, rewriting relative
       links to Markdown files so they point at the generated .html files
    3. Wrap in HTML page template with embedded CSS/JS

    The hash of the input Markdown is recorded in the page's metadata comments,
    so that `--skip-unchanged` can leave an up-to-date output file alone.
    """

    def __init__(self, opts: HTMLOptions) -> None:
        self.opts = opts

    def generate(self) -> None:
        if self.opts.md_file is None:
            md_text = sys.stdin.read()
        else:
            md_text = self.opts.md_file.read_text(encoding='utf-8')

        md_hash = hash_markdown_text(md_text)

        if self._is_output_up_to_date(md_hash):
            print(f'Skipped (unchanged): {self.opts.html_file}')
            return

        if self.opts.do_preprocess:
            md_body, metadata = Preprocessor(
                PreprocessOptions(
                    md_file                      = None,
                    mdpp_file                    = None,
                    variables_file               = self.opts.variables_file,
                    do_expand_references         = True,
                    do_strip_frontmatter         = True,
                    do_strip_comments            = True,
                    do_strip_horizontal_rules    = self.opts.do_strip_hr,
                    do_collapse_blank_lines      = True,
                    do_convert_emoji_shortcodes  = True,
                )
            ).process_markdown_text(md_text)
        else:
            md_body, metadata = md_text, {}

        metadata   = metadata | {INPUT_MARKDOWN_HASH_KEY: md_hash}

        page_title = get_page_title            (self.opts.md_file, md_body)
        html_body  = markdown_text_to_html_body(md_body, self.opts.do_rewrite_md_links)
        html_page  = make_html_page            (metadata, html_body, page_title, self.opts.css_file, self.opts.js_file)
        html_page  = format_html_page          (html_page       )

        if self.opts.html_file is None:
            print(html_page)
        else:
            write_text_atomic(self.opts.html_file, html_page)


    def _is_output_up_to_date(self, md_hash: str) -> bool:
        """
        True if the output file already holds the HTML for this exact input Markdown.
        - Only ever true when `--skip-unchanged` was asked for, an output file was given (`-o`),
          and that file exists and records a matching input Markdown hash
        """

        if not self.opts.do_skip_unchanged:  return False
        if self.opts.html_file is None:      return False
        if not self.opts.html_file.is_file(): return False

        return read_input_markdown_hash(self.opts.html_file) == md_hash
