# type: ignore

"""
Tests for the preprocessor module.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from fx_markdown_tools.preprocessor import Preprocessor
from fx_markdown_tools.options     import PreprocessOptions


def _pp_opts(**overrides: object) -> PreprocessOptions:
    """Build a PreprocessOptions with all flags off; override as needed."""
    defaults: dict = dict(
        md_file                     = None,
        mdpp_file                   = None,
        variables_file              = None,
        do_expand_references        = False,
        do_strip_frontmatter        = False,
        do_strip_comments           = False,
        do_strip_horizontal_rules   = False,
        do_collapse_blank_lines     = False,
        do_convert_emoji_shortcodes = False,
    )
    defaults.update(overrides)
    return PreprocessOptions(**defaults)


# ---------------------------------------------------------------------------
# {{reference}} expansion
# ---------------------------------------------------------------------------

def test_expand_simple_reference() -> None:
    src = '---\nname: Alex\n---\nHello {{name}}!'
    out, meta = Preprocessor(_pp_opts(do_expand_references=True)).process_markdown_text(src)
    assert 'Hello Alex!' in out
    assert meta['name'] == 'Alex'


def test_expand_nested_reference() -> None:
    src = '---\nperson:\n  name: Bob\n---\nHi {{person.name}}'
    out, _ = Preprocessor(_pp_opts(do_expand_references=True)).process_markdown_text(src)
    assert 'Hi Bob' in out


def test_expand_unknown_reference_left_as_is() -> None:
    src = '---\nname: F\n---\nGot {{nope}}'
    out, _ = Preprocessor(_pp_opts(do_expand_references=True)).process_markdown_text(src)
    assert '{{nope}}' in out


def test_expand_handles_int_and_bool_values() -> None:
    src = '---\ncount: 7\nactive: true\n---\nx={{count}} y={{active}}'
    out, _ = Preprocessor(_pp_opts(do_expand_references=True)).process_markdown_text(src)
    assert 'x=7' in out
    assert 'y=True' in out


def test_expand_skips_complex_value_types() -> None:
    src = '---\nitems:\n  - a\n  - b\n---\n{{items}}'
    out, _ = Preprocessor(_pp_opts(do_expand_references=True)).process_markdown_text(src)
    # Lists aren't expandable; placeholder stays put.
    assert '{{items}}' in out


def test_expand_is_recursive() -> None:
    src = '---\nA: "aaa {{B}} ccc"\nB: "bbb"\n---\nx {{A}} x'
    out, _ = Preprocessor(_pp_opts(do_expand_references=True)).process_markdown_text(src)
    assert 'x aaa bbb ccc x' in out


def test_expand_recurses_through_several_levels() -> None:
    src = '---\nA: "<{{B}}>"\nB: "[{{C}}]"\nC: "end"\n---\n{{A}}'
    out, _ = Preprocessor(_pp_opts(do_expand_references=True)).process_markdown_text(src)
    assert '<[end]>' in out


def test_expand_recurses_into_variables_file_values(tmp_path: Path) -> None:
    variables = tmp_path / 'variables.yaml'
    variables.write_text('greeting: "Hello {{company}}"\ncompany: Acme\n')
    out, _ = Preprocessor(_pp_opts(variables_file=variables, do_expand_references=True)).process_markdown_text('{{greeting}}')
    assert out == 'Hello Acme'


def test_expand_self_reference_is_left_as_is() -> None:
    src = '---\nA: "x {{A}} y"\n---\n{{A}}'
    out, _ = Preprocessor(_pp_opts(do_expand_references=True)).process_markdown_text(src)
    assert 'x {{A}} y' in out


def test_expand_reference_cycle_is_left_as_is() -> None:
    src = '---\nA: "a{{B}}"\nB: "b{{A}}"\n---\n{{A}}'
    out, _ = Preprocessor(_pp_opts(do_expand_references=True)).process_markdown_text(src)
    assert 'ab{{A}}' in out


def test_expand_unknown_reference_inside_value_is_left_as_is() -> None:
    src = '---\nA: "aaa {{nope}} ccc"\n---\n{{A}}'
    out, _ = Preprocessor(_pp_opts(do_expand_references=True)).process_markdown_text(src)
    assert 'aaa {{nope}} ccc' in out


def test_expand_repeated_reference_is_not_a_cycle() -> None:
    src = '---\nA: "{{B}} and {{B}}"\nB: "bee"\n---\n{{A}}'
    out, _ = Preprocessor(_pp_opts(do_expand_references=True)).process_markdown_text(src)
    assert 'bee and bee' in out


def test_expand_with_no_metadata_is_noop() -> None:
    src = 'Hello {{name}}'
    out, _ = Preprocessor(_pp_opts(do_expand_references=True)).process_markdown_text(src)
    assert out == 'Hello {{name}}'



# ---------------------------------------------------------------------------
# Stripping
# ---------------------------------------------------------------------------

def test_strip_frontmatter_removes_block() -> None:
    src = '---\na: 1\n---\nbody'
    out, _ = Preprocessor(_pp_opts(do_strip_frontmatter=True)).process_markdown_text(src)
    assert out == 'body'


def test_strip_frontmatter_preserves_horizontal_rule_after_block() -> None:
    src = '---\na: 1\n---\n---\ncontent'
    out, _ = Preprocessor(_pp_opts(do_strip_frontmatter=True)).process_markdown_text(src)
    # Body starts with HR; processor should add a blank line so it doesn't
    # look like new frontmatter.
    assert out.startswith('\n---')


def test_strip_comments_removes_block_and_inline() -> None:
    src = (
        '<!-- top -->\n'
        'A line <!-- inline --> middle\n'
        '<!-- alone -->\n'
        'B\n'
    )
    out, _ = Preprocessor(_pp_opts(do_strip_comments=True)).process_markdown_text(src)
    assert '<!--' not in out
    assert 'A line' in out
    assert 'middle' in out
    assert 'B' in out


def test_strip_horizontal_rules_recognises_three_styles() -> None:
    src = (
        'before\n\n'
        '---\n'
        'between\n\n'
        '***\n'
        'mid\n\n'
        '___\n'
        'after\n'
    )
    out, _ = Preprocessor(_pp_opts(do_strip_horizontal_rules=True)).process_markdown_text(src)
    assert '---' not in out
    assert '***' not in out
    assert '___' not in out
    assert 'before' in out
    assert 'after' in out


def test_collapse_blank_lines() -> None:
    src = '\n\n\n\nA\n\n\n\nB\n\n\n'
    out, _ = Preprocessor(_pp_opts(do_collapse_blank_lines=True)).process_markdown_text(src)
    # Leading/trailing newlines collapsed to single \n; internal runs to \n\n.
    assert out == '\nA\n\nB\n'


# ---------------------------------------------------------------------------
# Preprocessor.process_file
# ---------------------------------------------------------------------------

def test_file_default_output_uses_mdpp_suffix(tmp_path: Path) -> None:
    f = tmp_path / 'note.md'
    f.write_text('---\nname: F\n---\nHi {{name}}')
    out_path, meta = Preprocessor(_pp_opts(md_file=f, mdpp_file=f.with_suffix('.mdpp'), do_expand_references=True)).process_markdown_file()

    assert out_path == tmp_path / 'note.mdpp'
    assert out_path.exists()
    assert 'Hi F' in out_path.read_text()
    assert meta['name'] == 'F'


def test_file_explicit_output(tmp_path: Path) -> None:
    f = tmp_path / 'note.md'
    f.write_text('Hello')
    target = tmp_path / 'out.txt'
    out_path, _ = Preprocessor(_pp_opts(md_file=f, mdpp_file=target, do_collapse_blank_lines=True)).process_markdown_file()
    assert out_path == target
    assert target.read_text() == 'Hello'


def test_file_stdin_to_stdout(monkeypatch: pytest.MonkeyPatch,
                              capsys: pytest.CaptureFixture[str]) -> None:
    import io
    monkeypatch.setattr('sys.stdin', io.StringIO('Hi {{n}}'))
    out_path, _ = Preprocessor(_pp_opts(do_expand_references=True)).process_markdown_file()
    assert out_path is None
    captured = capsys.readouterr().out
    assert '{{n}}' in captured  # no metadata so unchanged


# ---------------------------------------------------------------------------
# Shared variables file
# ---------------------------------------------------------------------------

def test_variables_file_values_are_expanded(tmp_path: Path) -> None:
    variables = tmp_path / 'variables.yaml'
    variables.write_text('company: Acme\n')
    src = 'Made by {{company}}'
    out, meta = Preprocessor(_pp_opts(variables_file=variables, do_expand_references=True)).process_markdown_text(src)
    assert out == 'Made by Acme'
    assert meta == {} # Variables are not part of the document's metadata


def test_variables_file_supports_dotted_paths(tmp_path: Path) -> None:
    variables = tmp_path / 'variables.yaml'
    variables.write_text('company:\n  name: Acme\n')
    out, _ = Preprocessor(_pp_opts(variables_file=variables, do_expand_references=True)).process_markdown_text('{{company.name}}')
    assert out == 'Acme'


def test_frontmatter_overrides_variables_file(tmp_path: Path) -> None:
    variables = tmp_path / 'variables.yaml'
    variables.write_text('author: Default\nteam: Platform\n')
    src = '---\nauthor: Alex\n---\n{{author}} of {{team}}'
    out, meta = Preprocessor(_pp_opts(variables_file=variables, do_expand_references=True)).process_markdown_text(src)
    assert 'Alex of Platform' in out
    assert meta == {'author': 'Alex'}


def test_variables_file_ignored_when_not_expanding(tmp_path: Path) -> None:
    variables = tmp_path / 'variables.yaml'
    variables.write_text('company: Acme\n')
    out, _ = Preprocessor(_pp_opts(variables_file=variables, do_collapse_blank_lines=True)).process_markdown_text('{{company}}')
    assert out == '{{company}}'


def test_empty_variables_file_is_harmless(tmp_path: Path) -> None:
    variables = tmp_path / 'variables.yaml'
    variables.write_text('')
    out, _ = Preprocessor(_pp_opts(variables_file=variables, do_expand_references=True)).process_markdown_text('{{company}}')
    assert out == '{{company}}'


def test_variables_file_must_be_a_mapping(tmp_path: Path) -> None:
    variables = tmp_path / 'variables.yaml'
    variables.write_text('- a\n- b\n')
    with pytest.raises(ValueError, match='YAML mapping'):
        Preprocessor(_pp_opts(variables_file=variables, do_expand_references=True))
