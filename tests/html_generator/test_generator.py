# type: ignore

"""
End-to-end test for HTMLGenerator: ties the whole pipeline together.
"""
from __future__ import annotations

from pathlib import Path

from fx_markdown_tools.html_generator.generator import HTMLGenerator
from fx_markdown_tools.html_generator.metadata  import INPUT_MARKDOWN_HASH_KEY, hash_markdown_text
from fx_markdown_tools.options                  import HTMLOptions


def test_html_generator_writes_complete_page(tmp_path: Path) -> None:
    md_file   = tmp_path / 'note.md'
    css_file  = tmp_path / 'note.css'
    html_file = tmp_path / 'note.html'

    md_file.write_text(
        '---\n'
        'title: My Note\n'
        '---\n'
        '\n'
        '# My Note\n'
        '\n'
        'Some **bold** text and a [link](https://x).\n'
    )
    css_file.write_text('body { font-family: sans-serif; }')

    HTMLGenerator(HTMLOptions(
        md_file             = md_file,
        variables_file      = None,
        css_file            = css_file,
        js_file             = None,
        html_file           = html_file,
        do_strip_hr         = False,
        do_preprocess       = True,
        do_rewrite_md_links = True,
        do_skip_unchanged   = False,
    )).generate()

    html = html_file.read_text()
    assert '<!DOCTYPE html>' in html
    assert '<title>My Note</title>' in html
    assert '<strong>bold</strong>' in html
    assert 'href="https://x"' in html
    assert 'sans-serif' in html


def test_input_markdown_hash_is_recorded(tmp_path: Path) -> None:
    md_file   = tmp_path / 'note.md'
    html_file = tmp_path / 'note.html'
    md_text   = '# My Note\n\nSome text.\n'

    md_file.write_text(md_text)

    HTMLGenerator(HTMLOptions(
        md_file             = md_file,
        variables_file      = None,
        css_file            = None,
        js_file             = None,
        html_file           = html_file,
        do_strip_hr         = False,
        do_preprocess       = True,
        do_rewrite_md_links = True,
        do_skip_unchanged   = False,
    )).generate()

    assert f'<!-- {INPUT_MARKDOWN_HASH_KEY}: {hash_markdown_text(md_text)} -->' in html_file.read_text()
