# type: ignore

"""
Tests for the unified fx-markdown-tools CLI (cli.py).
"""
from __future__ import annotations

from pathlib       import Path
from unittest.mock import MagicMock

import pytest

from fx_markdown_tools import cli


def test_main_help_shows_subcommands(monkeypatch: pytest.MonkeyPatch,
                                     capsys:      pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', '--help'])

    with pytest.raises(SystemExit) as exc_info:
        cli.main()

    assert exc_info.value.code == 0
    out = capsys.readouterr().out
    assert 'preproc'    in out
    assert 'convert'    in out


def test_main_no_subcommand_exits_with_error(monkeypatch: pytest.MonkeyPatch,
                                             capsys:      pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools'])

    with pytest.raises(SystemExit) as exc_info:
        cli.main()

    assert exc_info.value.code != 0


def test_main_preproc_dispatches_to_submodule(monkeypatch: pytest.MonkeyPatch,
                                              tmp_path:    Path) -> None:
    f = tmp_path / 'test.md'
    f.write_text('# Test\n\n{{name}}')

    # Create output to avoid stdout
    out = tmp_path / 'test.mdpp'
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'preproc', '-i', str(f), '-o', str(out), '-r'])

    cli.main()

    assert out.exists()


def test_main_convert_md_to_html_dispatches_to_submodule(monkeypatch: pytest.MonkeyPatch,
                                                          tmp_path:    Path) -> None:
    f   = tmp_path / 'test.md'
    out = tmp_path / 'test.html'
    f.write_text('# Test\n\nContent')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(f), '-o', str(out)])

    cli.main()

    assert out.exists()


def test_main_convert_html_to_md_dispatches_to_submodule(monkeypatch: pytest.MonkeyPatch,
                                                          tmp_path:    Path) -> None:
    f   = tmp_path / 'test.html'
    out = tmp_path / 'test.md'
    f.write_text('<h1>Test</h1><p>Content</p>')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(f), '-o', str(out)])

    cli.main()

    assert out.exists()
    assert '# Test' in out.read_text()


def test_main_convert_input_format_override(monkeypatch: pytest.MonkeyPatch,
                                            tmp_path:    Path) -> None:
    # No recognizable extension: -f overrides the (default markdown) guess
    f   = tmp_path / 'test.txt'
    out = tmp_path / 'test.md'
    f.write_text('<h1>Test</h1><p>Content</p>')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(f), '-o', str(out), '-f', 'html'])

    cli.main()

    assert out.exists()
    assert '# Test' in out.read_text()


def test_main_convert_input_format_override_beats_extension(monkeypatch: pytest.MonkeyPatch,
                                                             tmp_path:    Path) -> None:
    # .html extension would normally be guessed as HTML input, but -f markdown overrides it
    f   = tmp_path / 'test.html'
    out = tmp_path / 'out.html'
    f.write_text('# Test\n\nContent')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(f), '-o', str(out), '-f', 'markdown'])

    cli.main()

    assert out.exists()
    assert '<h1' in out.read_text()


def test_main_convert_guesses_markdown_from_mdpp_extension(monkeypatch: pytest.MonkeyPatch,
                                                            tmp_path:    Path) -> None:
    # .mdpp extension is treated as Markdown, like .md
    f   = tmp_path / 'test.mdpp'
    out = tmp_path / 'test.html'
    f.write_text('# Test\n\nContent')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(f), '-o', str(out)])

    cli.main()

    assert out.exists()
    assert '<h1' in out.read_text()


def test_main_unknown_subcommand_exits_with_error(monkeypatch: pytest.MonkeyPatch,
                                                   capsys:      pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'unknown'])

    with pytest.raises(SystemExit) as exc_info:
        cli.main()

    assert exc_info.value.code != 0


@pytest.mark.parametrize('flag', ['--version', '-V'])
def test_main_version_flag(flag:       str,
                           monkeypatch: pytest.MonkeyPatch,
                           capsys:      pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', flag])

    with pytest.raises(SystemExit) as exc_info:
        cli.main()

    assert exc_info.value.code == 0
    out = capsys.readouterr().out
    assert 'fx-markdown-tools' in out



# ---------------------------------------------------------------------------
# Preproc subcommand tests
# ---------------------------------------------------------------------------

def test_preproc_with_all_flag(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    f = tmp_path / 'test.md'
    f.write_text('---\nname: World\n---\n# Hello {{name}}\n\n<!-- comment -->\n\n---\n\n\n\nText :rocket:')

    out = tmp_path / 'test.mdpp'
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'preproc', '-i', str(f), '-o', str(out), '-a'])

    cli.main()

    content = out.read_text()
    assert 'Hello World' in content  # References expanded
    assert '---' not in content      # Frontmatter stripped
    assert 'comment' not in content  # Comments stripped
    assert '🚀' in content           # Emoji converted


def test_preproc_requires_processing_option(monkeypatch: pytest.MonkeyPatch,
                                            tmp_path:    Path,
                                            capsys:      pytest.CaptureFixture[str]) -> None:
    f = tmp_path / 'test.md'
    f.write_text('# Test')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'preproc', '-i', str(f)])

    with pytest.raises(SystemExit) as exc_info:
        cli.main()

    assert exc_info.value.code == 1
    err = capsys.readouterr().err
    assert 'processing option' in err.lower()



# ---------------------------------------------------------------------------
# Convert subcommand tests
# ---------------------------------------------------------------------------

def test_html_with_custom_css(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    md  = tmp_path / 'test.md'
    out = tmp_path / 'test.html'
    md.write_text('# Test')

    css = tmp_path / 'custom.css'
    css.write_text('body { color: red; }')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md), '-o', str(out), '-c', str(css)])

    cli.main()

    html_content = out.read_text()
    assert 'color: red' in html_content


def test_html_without_css_uses_builtin(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    md  = tmp_path / 'test.md'
    out = tmp_path / 'test.html'
    md.write_text('# Test')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md), '-o', str(out)])

    cli.main()

    assert '<style>' in out.read_text() # built-in CSS is embedded


def test_html_with_explicit_js(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    md  = tmp_path / 'test.md'
    out = tmp_path / 'test.html'
    md.write_text('# Test')

    js = tmp_path / 'custom.js'
    js.write_text('console.log("hello");')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md), '-o', str(out), '-j', str(js)])

    cli.main()

    html_content = out.read_text()
    assert 'console.log' in html_content


def test_html_without_js_omits_script(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    md  = tmp_path / 'test.md'
    out = tmp_path / 'test.html'
    js  = tmp_path / 'test.js' # present alongside the input, but must NOT be auto-detected
    md.write_text('# Test')
    js.write_text('console.log("should not appear");')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md), '-o', str(out)])

    cli.main()

    assert 'console.log' not in out.read_text()


def test_html_with_strip_hr(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    md  = tmp_path / 'test.md'
    out = tmp_path / 'test.html'
    md.write_text('# Test\n\n---\n\nContent')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md), '-o', str(out), '-r'])

    cli.main()

    html_content = out.read_text()
    assert '<hr' not in html_content


def test_html_with_no_preproc_skips_preprocessing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    md  = tmp_path / 'test.md'
    out = tmp_path / 'test.html'
    md.write_text('---\nname: World\n---\n\n# Hello {{name}}\n\n<!-- comment -->\n\nText :rocket:')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md), '-o', str(out), '--no-preproc'])

    cli.main()

    html_content = out.read_text()
    assert '{{name}}'  in html_content # references not expanded
    assert 'comment'   in html_content # comments not stripped
    assert ':rocket:'  in html_content # emoji not converted


def test_html_without_no_preproc_flag_preprocesses(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    md  = tmp_path / 'test.md'
    out = tmp_path / 'test.html'
    md.write_text('---\nname: World\n---\n\n# Hello {{name}}\n\nText :rocket:')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md), '-o', str(out)])

    cli.main()

    html_content = out.read_text()
    assert 'Hello World' in html_content
    assert '🚀' in html_content


def test_skip_unchanged_skips_when_hash_matches(monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
                                                capsys: pytest.CaptureFixture[str]) -> None:
    md  = tmp_path / 'test.md'
    out = tmp_path / 'test.html'
    md.write_text('# Test\n\nContent\n')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md), '-o', str(out), '-s'])

    cli.main()
    first = out.read_text()
    capsys.readouterr()

    cli.main()

    assert 'Skipped (unchanged)' in capsys.readouterr().out
    assert out.read_text() == first


def test_skip_unchanged_regenerates_when_markdown_changed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    md  = tmp_path / 'test.md'
    out = tmp_path / 'test.html'
    md.write_text('# Test\n\nContent\n')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md), '-o', str(out), '--skip-unchanged'])

    cli.main()
    md.write_text('# Test\n\nDifferent content\n')
    cli.main()

    assert 'Different content' in out.read_text()


def test_skip_unchanged_ignored_without_output_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
                                                    capsys: pytest.CaptureFixture[str]) -> None:
    md = tmp_path / 'test.md'
    md.write_text('# Test\n\nContent\n')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md), '-s'])

    cli.main()

    assert '<!DOCTYPE html>' in capsys.readouterr().out


def test_skip_unchanged_converts_when_output_has_no_hash(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    md  = tmp_path / 'test.md'
    out = tmp_path / 'test.html'
    md .write_text('# Test\n\nContent\n')
    out.write_text('<!DOCTYPE html>\n<html></html>\n') # no metadata comments

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(md), '-o', str(out), '-s'])

    cli.main()

    assert 'Content' in out.read_text()


def test_main_format_dispatches_to_submodule(monkeypatch: pytest.MonkeyPatch,
                                             tmp_path:    Path) -> None:
    f   = tmp_path / 'test.md'
    out = tmp_path / 'formatted.md'
    f.write_text('| A | B |\n| --- | --- |\n| 1 | 22 |\n')

    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'format', '-i', str(f), '-o', str(out)])

    cli.main()

    assert out.exists()
    assert out.read_text() == (
        '| A   | B   |\n'
        '| --- | --- |\n'
        '| 1   | 22  |\n'
    )


# ---------------------------------------------------------------------------
# Shared variables file
# ---------------------------------------------------------------------------

def test_preproc_uses_explicit_variables_file(monkeypatch: pytest.MonkeyPatch,
                                              tmp_path:    Path) -> None:
    f         = tmp_path / 'test.md'
    out       = tmp_path / 'test.mdpp'
    variables = tmp_path / 'shared.yaml'
    f        .write_text('By {{company}}')
    variables.write_text('company: Acme\n')

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'preproc', '-i', str(f), '-o', str(out), '-r', '-y', str(variables)])

    cli.main()

    assert out.read_text() == 'By Acme'


def test_preproc_falls_back_to_variables_yaml_in_cwd(monkeypatch: pytest.MonkeyPatch,
                                                   tmp_path:    Path) -> None:
    f   = tmp_path / 'test.md'
    out = tmp_path / 'test.mdpp'
    f.write_text('By {{company}}')
    (tmp_path / 'variables.yaml').write_text('company: Acme\n')

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'preproc', '-i', str(f), '-o', str(out), '-r'])

    cli.main()

    assert out.read_text() == 'By Acme'


def test_missing_explicit_variables_file_is_an_error(monkeypatch: pytest.MonkeyPatch,
                                                     capsys:      pytest.CaptureFixture[str],
                                                     tmp_path:    Path) -> None:
    f = tmp_path / 'test.md'
    f.write_text('# Test')

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'preproc', '-i', str(f), '-r', '-y', str(tmp_path / 'nope.yaml')])

    with pytest.raises(SystemExit) as exc_info:
        cli.main()

    assert exc_info.value.code == 1
    assert 'Variables file not found' in capsys.readouterr().err


def test_convert_uses_variables_yaml_in_cwd(monkeypatch: pytest.MonkeyPatch,
                                          tmp_path:    Path) -> None:
    """`convert` has no variables flag of its own — it just picks up the default file."""

    f   = tmp_path / 'test.md'
    out = tmp_path / 'test.html'
    f.write_text('# Test\n\nBy {{company}}')
    (tmp_path / 'variables.yaml').write_text('company: Acme\n')

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(f), '-o', str(out)])

    cli.main()

    html = out.read_text()
    assert 'By Acme' in html
    assert 'company' not in html # Variables don't leak into the page's metadata comments


def test_convert_without_variables_yaml_leaves_references_alone(monkeypatch: pytest.MonkeyPatch,
                                                              tmp_path:    Path) -> None:
    f   = tmp_path / 'test.md'
    out = tmp_path / 'test.html'
    f.write_text('# Test\n\nBy {{company}}')

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr('sys.argv', ['fx-markdown-tools', 'convert', '-i', str(f), '-o', str(out)])

    cli.main()

    assert '{{company}}' in out.read_text()
