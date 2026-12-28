# type: ignore

"""
Tests for html_generator.html_body: Markdown → HTML body transformations.
"""
from __future__ import annotations

import re

from fx_markdown_tools.html_generator.html_body import markdown_text_to_html_body


def test_basic_markdown_renders_to_html() -> None:
    out = markdown_text_to_html_body('# Title\n\nSome **bold** text.\n')
    assert '<h1' in out
    assert 'Title' in out
    assert '<strong>bold</strong>' in out


def test_table_gets_column_classes_from_headers() -> None:
    md = '| First Name | Age |\n|---|---|\n| Alex | 42 |\n'
    out = markdown_text_to_html_body(md)
    assert 'first-name' in out
    assert 'age' in out
    # The class shows up on both <th> and <td>.
    assert out.count('first-name') >= 2
    assert out.count('age') >= 2


def test_h1_sections_wrap_following_content() -> None:
    md = '# Top\n\npara\n\n## Sub\n\nmore\n\n# Other\n\nbody\n'
    out = markdown_text_to_html_body(md)
    # Both h1s are wrapped in their own <section>.
    assert out.count('<section') == 2


def test_h1_id_is_moved_to_section() -> None:
    md = '# Hello\n'
    out = markdown_text_to_html_body(md)
    # The anchors plugin assigns id="hello" to h1; section copies it as a class
    # while h1 keeps the id.
    assert re.search(r'<section[^>]+class="hello"', out)
    assert re.search(r'<h1[^>]+id="hello"', out)


def test_toc_marker_is_replaced_with_div() -> None:
    md = '# Title\n\n{{TOC}}\n\n## A\n\nx\n\n## B\n\ny\n'
    out = markdown_text_to_html_body(md)
    assert '<div class="toc"' in out
    toc_block = re.search(r'<div class="toc">.*?</div>', out, re.DOTALL)
    assert toc_block is not None
    # The first heading (the H1) should NOT appear in the TOC list.
    assert 'Title' not in toc_block.group(0)
    # At least one downstream heading is captured.
    assert 'B' in toc_block.group(0)


def test_toc_with_no_headings_decomposes_placeholder() -> None:
    md = '{{TOC}}\n'
    out = markdown_text_to_html_body(md)
    assert 'class="toc"' not in out
    assert '{{TOC}}' not in out


def test_first_h1_gets_title_class() -> None:
    md = '# Page Title\n\n## Sub\n\n# Other H1\n'
    out = markdown_text_to_html_body(md)
    # Only the first H1 carries class="title"; later H1s do not.
    h1_matches = re.findall(r'<h1[^>]*>(.*?)</h1>', out, re.DOTALL)
    assert len(h1_matches) == 2
    assert re.search(r'<h1[^>]*class="[^"]*\btitle\b[^"]*"[^>]*>\s*Page Title', out)
    assert not re.search(r'<h1[^>]*class="[^"]*\btitle\b[^"]*"[^>]*>\s*Other H1', out)


def test_no_h1_no_crash() -> None:
    out = markdown_text_to_html_body('just a paragraph\n')
    assert '<h1' not in out


# ---------------------------------------------------------------------------
# Markdown link rewriting
# ---------------------------------------------------------------------------

def test_relative_md_link_is_rewritten_to_html() -> None:
    out = markdown_text_to_html_body('[other](other.md)\n')
    assert 'href="other.html"' in out


def test_md_link_rewriting_keeps_query_and_fragment() -> None:
    out = markdown_text_to_html_body('[other](../docs/other.MD?v=1#heading)\n')
    assert 'href="../docs/other.html?v=1#heading"' in out


def test_all_markdown_suffixes_are_rewritten() -> None:
    md  = '[a](a.markdown) [b](b.mdown) [c](c.mkd) [d](d.mdpp)\n'
    out = markdown_text_to_html_body(md)
    for name in ('a', 'b', 'c', 'd'):
        assert f'href="{name}.html"' in out


def test_absolute_and_non_md_links_are_left_alone() -> None:
    md = (
        '[x](https://example.com/page.md)\n\n'
        '[y](//example.com/page.md)\n\n'
        '[z](mailto:someone@example.com)\n\n'
        '[p](image.png)\n\n'
        '[q](#section)\n'
    )
    out = markdown_text_to_html_body(md)
    assert 'href="https://example.com/page.md"' in out
    assert 'href="//example.com/page.md"'       in out
    assert 'href="mailto:someone@example.com"'  in out
    assert 'href="image.png"'                   in out
    assert 'href="#section"'                    in out


def test_md_link_rewriting_can_be_disabled() -> None:
    out = markdown_text_to_html_body('[other](other.md)\n', do_rewrite_md_links=False)
    assert 'href="other.md"' in out
