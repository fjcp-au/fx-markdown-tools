# type: ignore

"""
Tests for html_generator.html_page: HTML page assembly + formatting.
"""
from __future__ import annotations

from pathlib import Path

from fx_markdown_tools.html_generator.html_page import (
    format_html_page,
    make_html_page,
)


def test_make_html_page_includes_title_body_and_css(tmp_path: Path) -> None:
    css = tmp_path / 'styles.css'
    css.write_text('body { color: red; }')

    html = make_html_page(
        metadata   = {'a': 1},
        html_body  = '<p>Hello</p>',
        page_title = 'My Title',
        css_file   = css,
    )

    assert 'My Title' in html
    assert '<p>Hello</p>' in html
    assert 'color: red' in html
    assert '<!-- a: 1 -->' in html


def test_make_html_page_with_js(tmp_path: Path) -> None:
    css = tmp_path / 's.css'
    css.write_text('')
    js  = tmp_path / 's.js'
    js.write_text('console.log("hi");')

    html = make_html_page({}, '<p>x</p>', 'T', css, js_file=js)
    assert 'console.log("hi");' in html


def test_make_html_page_without_js_omits_script(tmp_path: Path) -> None:
    css = tmp_path / 's.css'
    css.write_text('')
    html = make_html_page({}, '<p>x</p>', 'T', css)
    # Template still has the {js} slot but it should be empty.
    assert 'console.log' not in html


def test_format_html_page_produces_output() -> None:
    raw = (
        '<!DOCTYPE html>\n'
        '<html><head><title>X</title></head><body><p>hi</p></body></html>'
    )
    out = format_html_page(raw)
    assert '<!DOCTYPE html>' in out
    assert '<title>X</title>' in out
    assert '<p>hi</p>' in out


def test_format_html_page_collapses_inline_text() -> None:
    out = format_html_page('<p>  multi   space\n   text  </p>')
    assert '<p>multi space text</p>' in out


def test_format_html_page_emits_self_closing_tags() -> None:
    out = format_html_page('<html><head><meta charset="utf-8"></head><body></body></html>')
    assert '<meta charset="utf-8"/>' in out


def test_format_html_page_preserves_pre_whitespace() -> None:
    """<pre><code> content must keep its exact newlines/indentation, not be
    collapsed onto a single line like ordinary inline content."""
    out = format_html_page(
        '<html><body><pre><code class="language-python">def f():\n'
        '    return 1\n'
        '</code></pre></body></html>'
    )
    assert '<pre><code class="language-python">def f():\n    return 1\n</code></pre>' in out


def test_format_html_page_preserves_pre_nested_tags_and_entities() -> None:
    """Nested tags and text needing HTML-encoding inside <pre> are preserved,
    with entities re-encoded and whitespace untouched."""
    out = format_html_page(
        '<html><body><pre><code>a &lt; b\n<span>c</span></code></pre></body></html>'
    )
    assert '<pre><code>a &lt; b\n<span>c</span></code></pre>' in out


def test_format_html_page_preserves_pre_self_closing_tags() -> None:
    out = format_html_page('<html><body><pre><code>before<br/>after</code></pre></body></html>')
    assert '<pre><code>before<br/>after</code></pre>' in out


def test_format_html_page_preserves_absence_of_whitespace_around_inline_tags() -> None:
    """Joining inline parts must not invent whitespace that wasn't there:
    `([Promotion](...))` must not become `( <a ...>Promotion</a> )`."""
    out = format_html_page('<p>Test (<a href="x">Promotion</a>) end.</p>')
    assert '<p>Test (<a href="x">Promotion</a>) end.</p>' in out


def test_format_html_page_preserves_whitespace_between_inline_tags() -> None:
    out = format_html_page('<p>see <a href="x">this</a> <em>now</em> ok</p>')
    assert '<p>see <a href="x">this</a> <em>now</em> ok</p>' in out


def test_format_html_page_collapses_whitespace_around_nested_inline_tags() -> None:
    out = format_html_page('<p>a\n  <em>b\n   c</em>\n  d</p>')
    assert '<p>a <em>b c</em> d</p>' in out
