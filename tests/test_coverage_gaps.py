# type: ignore

"""
Tests targeting branches not exercised by the main test suites:
- cli.py error paths for explicit-but-missing --css/--js
- html_page Doctype, RawText, and inline self-closing branches
- html_body _add_class with a string-typed `class` attribute
"""
from __future__ import annotations

import io
import sys

from pathlib import Path

import pytest

from bs4 import BeautifulSoup

from fx_markdown_tools                              import cli
from fx_markdown_tools.html_generator.html_page     import format_html_page



# ---------------------------------------------------------------------------
# cli.py: explicit --css / --js that doesn't exist must error, not fall back
# ---------------------------------------------------------------------------

def test_html_explicit_css_missing_errors(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    md = tmp_path / 'doc.md'
    md.write_text('# T\n')
    missing = tmp_path / 'missing.css'

    monkeypatch.setattr('sys.argv',
                        ['fx-markdown-tools', 'convert', '-i', str(md), '-c', str(missing)])

    with pytest.raises(SystemExit) as exc_info:
        cli.main()

    assert exc_info.value.code == 1
    assert 'ERROR' in capsys.readouterr().err


def test_html_explicit_js_missing_errors(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    md = tmp_path / 'doc.md'
    md.write_text('# T\n')
    missing = tmp_path / 'missing.js'

    monkeypatch.setattr('sys.argv',
                        ['fx-markdown-tools', 'convert', '-i', str(md), '-j', str(missing)])

    with pytest.raises(SystemExit) as exc_info:
        cli.main()

    assert exc_info.value.code == 2
    assert 'ERROR' in capsys.readouterr().err



# ---------------------------------------------------------------------------
# html_page: Doctype rendering and inline self-closing branches
# ---------------------------------------------------------------------------

def test_format_html_page_renders_doctype() -> None:
    out = format_html_page('<!DOCTYPE html>\n<html><body><p>x</p></body></html>')
    assert '<!DOCTYPE html>' in out


def test_format_html_page_handles_inline_self_closing_tag() -> None:
    # An <img> inside a paragraph exercises the inline self-closing branch
    # of `_bs_tag_to_line`.
    out = format_html_page('<html><body><p>before <img src="x.png"/> after</p></body></html>')
    assert '<img src="x.png"/>' in out



# ---------------------------------------------------------------------------
# html_body: _add_class when the existing class is a string (not a list)
# ---------------------------------------------------------------------------

def test_table_column_classes_when_th_class_is_string() -> None:
    """
    Pre-seed a table's <th> with a string-valued `class` attribute (BeautifulSoup
    parses HTML class as a list, but a string can be assigned via attrs={}). This
    exercises the `isinstance(existing, str)` branch in `_add_class`.
    """
    from fx_markdown_tools.html_generator.html_body import _add_class  # type: ignore[attr-defined]

    soup = BeautifulSoup('<th></th>', 'html.parser')
    th   = soup.find('th')
    assert th is not None
    th.attrs['class'] = 'preexisting'  # string, not list

    _add_class(th, 'added')

    classes = th['class']
    assert 'preexisting' in classes
    assert 'added' in classes


def test_add_class_when_existing_is_list() -> None:
    """When the element was parsed from HTML, BS stores `class` as a list. This
    exercises the `else: classes = list(existing)` branch in `_add_class`."""
    from fx_markdown_tools.html_generator.html_body import _add_class  # type: ignore[attr-defined]

    soup = BeautifulSoup('<th class="alpha beta"></th>', 'html.parser')
    th   = soup.find('th')
    assert th is not None
    assert isinstance(th.get('class'), list)  # confirm BS gave us a list

    _add_class(th, 'gamma')
    assert 'alpha' in th['class']
    assert 'beta'  in th['class']
    assert 'gamma' in th['class']



# ---------------------------------------------------------------------------
# stdin / dash-flag / stdout paths for preproc, html subcommands
# (covers options.py from_args branches and generator stdin/stdout paths)
# ---------------------------------------------------------------------------

def test_pp_stdin_to_stdout(
    monkeypatch: pytest.MonkeyPatch,
    capsys:      pytest.CaptureFixture[str],
) -> None:
    """preproc with no -i (stdin) and no -o (stdout): covers options stdin/stdout pass-branches."""
    monkeypatch.setattr(sys, 'stdin', io.StringIO('# Hello\n'))
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'preproc', '-f'])
    cli.main()
    assert 'Hello' in capsys.readouterr().out


def test_pp_stdin_dash(
    monkeypatch: pytest.MonkeyPatch,
    capsys:      pytest.CaptureFixture[str],
) -> None:
    """preproc -i - sets stdin via dash: covers options args.md_file = None branch."""
    monkeypatch.setattr(sys, 'stdin', io.StringIO('# Hello\n'))
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'preproc', '-i', '-', '-f'])
    cli.main()
    assert 'Hello' in capsys.readouterr().out


def test_pp_stdout_dash(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path:    Path,
    capsys:      pytest.CaptureFixture[str],
) -> None:
    """preproc -o - sets stdout via dash: covers options args.mdpp_file = None branch."""
    f = tmp_path / 't.md'
    f.write_text('# Test\n')
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'preproc', '-i', str(f), '-o', '-', '-f'])
    cli.main()
    assert 'Test' in capsys.readouterr().out


def test_html_stdin_mode(
    monkeypatch: pytest.MonkeyPatch,
    capsys:      pytest.CaptureFixture[str],
) -> None:
    """convert with no -i (stdin) and no -o (stdout): covers all stdin pass-branches in HTMLOptions
    and the stdin/stdout paths in HTMLGenerator.generate. With no extension to guess from, the
    input is assumed to be Markdown."""
    monkeypatch.setattr(sys, 'stdin', io.StringIO('# Hello World\n'))
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert'])
    cli.main()
    assert 'Hello World' in capsys.readouterr().out


def test_html_stdin_dash(
    monkeypatch: pytest.MonkeyPatch,
    capsys:      pytest.CaptureFixture[str],
) -> None:
    """convert -i - sets stdin via dash: covers options args.md_file = None branch."""
    monkeypatch.setattr(sys, 'stdin', io.StringIO('# Hi\n'))
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', '-'])
    cli.main()
    assert 'Hi' in capsys.readouterr().out


def test_html_uses_companion_css_without_explicit_flag(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path:    Path,
    capsys:      pytest.CaptureFixture[str],
) -> None:
    """With no -c, a .css file alongside the input file with the same name is picked up."""
    md  = tmp_path / 'doc.md'
    css = tmp_path / 'doc.css'
    md .write_text('# T\n')
    css.write_text('body { color: navy; }')
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md)])
    cli.main()
    assert 'color: navy' in capsys.readouterr().out


def test_html_explicit_css_wins_over_companion(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path:    Path,
    capsys:      pytest.CaptureFixture[str],
) -> None:
    """An explicit -c is used even when a companion .css file sits next to the input."""
    md        = tmp_path / 'doc.md'
    companion = tmp_path / 'doc.css'
    chosen    = tmp_path / 'other.css'
    md       .write_text('# T\n')
    companion.write_text('body { color: navy; }')
    chosen   .write_text('body { color: teal; }')
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md), '-c', str(chosen)])
    cli.main()
    out = capsys.readouterr().out
    assert 'color: teal' in out
    assert 'color: navy' not in out


def test_html_without_companion_css_uses_builtin(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path:    Path,
    capsys:      pytest.CaptureFixture[str],
) -> None:
    """No -c and no companion .css file: the built-in CSS is embedded, with no error."""
    md = tmp_path / 'doc.md'
    md.write_text('# T\n')
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md)])
    cli.main()
    assert '<style>' in capsys.readouterr().out


def test_html_stdout_dash(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path:    Path,
    capsys:      pytest.CaptureFixture[str],
) -> None:
    """convert -o - writes HTML to stdout: covers options args.html_file = None branch
    and HTMLGenerator print-to-stdout path."""
    md = tmp_path / 'doc.md'
    md.write_text('# Hello\n')
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md), '-o', '-'])
    cli.main()
    assert '<!DOCTYPE html>' in capsys.readouterr().out


# ---------------------------------------------------------------------------
# stdin / dash-flag / stdout paths for convert subcommand (html -> markdown direction)
# (covers MarkdownOptions.from_args branches and MarkdownGenerator stdin/stdout paths)
# ---------------------------------------------------------------------------

def test_html2md_stdin_mode(
    monkeypatch: pytest.MonkeyPatch,
    capsys:      pytest.CaptureFixture[str],
) -> None:
    """convert -f html with no -i (stdin) and no -o (stdout): covers stdin/stdout pass-branches
    in MarkdownOptions and MarkdownGenerator."""
    monkeypatch.setattr(sys, 'stdin', io.StringIO('<h1>Hello World</h1>'))
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-f', 'html'])
    cli.main()
    assert '# Hello World' in capsys.readouterr().out


def test_html2md_stdin_dash(
    monkeypatch: pytest.MonkeyPatch,
    capsys:      pytest.CaptureFixture[str],
) -> None:
    """convert -f html -i - sets stdin via dash: covers options args.html_file = None branch."""
    monkeypatch.setattr(sys, 'stdin', io.StringIO('<p>Hi</p>'))
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-f', 'html', '-i', '-'])
    cli.main()
    assert 'Hi' in capsys.readouterr().out


def test_html2md_stdout_dash(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path:    Path,
    capsys:      pytest.CaptureFixture[str],
) -> None:
    """convert -o - writes Markdown to stdout: covers options args.md_file = None branch."""
    f = tmp_path / 'doc.html'
    f.write_text('<p>Hello</p>')
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(f), '-o', '-'])
    cli.main()
    assert 'Hello' in capsys.readouterr().out


def test_html2md_defaults_to_stdout_without_output_flag(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path:    Path,
    capsys:      pytest.CaptureFixture[str],
) -> None:
    """convert with -i (.html) but no -o: output goes to stdout, not a derived filename."""
    f = tmp_path / 'doc.html'
    f.write_text('<p>Hello</p>')
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(f)])
    cli.main()
    assert not (tmp_path / 'doc.md').exists()
    assert 'Hello' in capsys.readouterr().out


# ---------------------------------------------------------------------------
# html_page: top-level text node inside a block container
# ---------------------------------------------------------------------------

def test_format_html_page_handles_raw_text_in_block() -> None:
    """A NavigableString sitting directly inside a block container (e.g. a
    <section>) exercises the multi-line NavigableString branch of `_bs_to_html`."""
    out = format_html_page(
        '<html><body><section>raw text<p>p</p></section></body></html>'
    )
    assert 'raw text' in out



# ---------------------------------------------------------------------------
# main.py: explicit --js with a valid file
# ---------------------------------------------------------------------------

def test_html_explicit_js_present(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    md  = tmp_path / 'doc.md'
    out = tmp_path / 'doc.html'
    md.write_text('# T\n')
    js = tmp_path / 'custom.js'
    js.write_text('console.log("explicit");')

    monkeypatch.setattr('sys.argv',
                        ['fx-markdown-tools', 'convert', '-i', str(md), '-o', str(out), '-j', str(js)])

    cli.main()

    assert 'console.log("explicit")' in out.read_text()
