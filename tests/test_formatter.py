# type: ignore

"""
Tests for the Markdown formatter (formatter.py).
"""
from __future__ import annotations

from argparse import Namespace
from pathlib  import Path

import pytest

from fx_markdown_tools.formatter import Formatter
from fx_markdown_tools.options   import FormatOptions


def _format(md_text: str) -> str:
    opts = FormatOptions(md_file=None, out_file=None, do_format_tables=True)
    return Formatter(opts).format_markdown_text(md_text)


def test_columns_are_padded_to_line_up() -> None:
    md = (
        '| Name | Qty |\n'
        '| --- | --- |\n'
        '| Widget | 3 |\n'
        '| Long widget | 10 |\n'
    )
    assert _format(md) == (
        '| Name        | Qty |\n'
        '| ----------- | --- |\n'
        '| Widget      | 3   |\n'
        '| Long widget | 10  |\n'
    )


def test_alignment_markers_are_preserved_and_applied() -> None:
    md = (
        '| L | C | R | D |\n'
        '|:---|:-:|---:|---|\n'
        '| aaaa | bbbb | cccc | dddd |\n'
    )
    assert _format(md) == (
        '| L    |  C   |    R | D    |\n'
        '| :--- | :--: | ---: | ---- |\n'
        '| aaaa | bbbb | cccc | dddd |\n'
    )


def test_missing_leading_and_trailing_pipes_are_added() -> None:
    md = (
        'Name | Qty\n'
        '--- | ---\n'
        'Widget | 3\n'
    )
    assert _format(md) == (
        '| Name   | Qty |\n'
        '| ------ | --- |\n'
        '| Widget | 3   |\n'
    )


def test_escaped_pipes_do_not_split_cells() -> None:
    md = (
        '| A | B |\n'
        '| --- | --- |\n'
        '| x \\| y | z |\n'
    )
    assert _format(md) == (
        '| A      | B   |\n'
        '| ------ | --- |\n'
        '| x \\| y | z   |\n'
    )


def test_short_and_long_rows_are_normalised_to_the_header() -> None:
    md = (
        '| A | B |\n'
        '| --- | --- |\n'
        '| 1 |\n'
        '| 1 | 2 | 3 |\n'
    )
    assert _format(md) == (
        '| A   | B   |\n'
        '| --- | --- |\n'
        '| 1   |     |\n'
        '| 1   | 2   |\n'
    )


def test_wide_characters_count_as_two_columns() -> None:
    md = (
        '| Key | Value |\n'
        '| --- | --- |\n'
        '| 日本語 | x |\n'
    )
    assert _format(md) == (
        '| Key    | Value |\n'
        '| ------ | ----- |\n'
        '| 日本語 | x     |\n'
    )


def test_indentation_is_preserved() -> None:
    md = (
        '  | A | B |\n'
        '  | --- | --- |\n'
        '  | 1 | 22 |\n'
    )
    assert _format(md) == (
        '  | A   | B   |\n'
        '  | --- | --- |\n'
        '  | 1   | 22  |\n'
    )


def test_tables_inside_fenced_code_blocks_are_left_alone() -> None:
    md = (
        '```\n'
        '| A | B |\n'
        '| --- | --- |\n'
        '```\n'
    )
    assert _format(md) == md


def test_non_tables_are_left_alone() -> None:
    md = (
        'A line with a | pipe in it.\n'
        '\n'
        '| header only |\n'
        '\n'
        'Text.\n'
    )
    assert _format(md) == md


def test_mismatched_delimiter_row_is_not_a_table() -> None:
    md = (
        '| A | B | C |\n'
        '| --- | --- |\n'
        '| 1 | 2 | 3 |\n'
    )
    assert _format(md) == md


def test_formatting_is_idempotent() -> None:
    md = (
        '| Name | Qty |\n'
        '|---|--:|\n'
        '| Widget | 3 |\n'
    )
    once  = _format(md)
    twice = _format(once)
    assert once == twice


def test_disabling_table_formatting_leaves_text_unchanged() -> None:
    md   = '| A | B |\n| --- | --- |\n| 1 | 2 |\n'
    opts = FormatOptions(md_file=None, out_file=None, do_format_tables=False)
    assert Formatter(opts).format_markdown_text(md) == md


def test_format_markdown_file_reads_and_writes_files(tmp_path: Path) -> None:
    in_file  = tmp_path / 'in.md'
    out_file = tmp_path / 'out.md'
    in_file.write_text('| A | B |\n| --- | --- |\n| 1 | 2 |\n', encoding='utf-8')

    opts   = FormatOptions(md_file=in_file, out_file=out_file, do_format_tables=True)
    result = Formatter(opts).format_markdown_file()

    assert result == out_file
    assert out_file.read_text(encoding='utf-8') == (
        '| A   | B   |\n'
        '| --- | --- |\n'
        '| 1   | 2   |\n'
    )


def test_in_place_formatting_leaves_an_already_formatted_file_untouched(tmp_path: Path) -> None:
    md_file = tmp_path / 'in.md'
    md_file.write_text('| A   | B   |\n| --- | --- |\n| 1   | 2   |\n', encoding='utf-8')

    before = md_file.stat().st_mtime_ns

    opts = FormatOptions(md_file=md_file, out_file=md_file, do_format_tables=True)
    Formatter(opts).format_markdown_file()

    assert md_file.stat().st_mtime_ns == before


def test_in_place_formatting_writes_when_the_text_changes(tmp_path: Path) -> None:
    md_file = tmp_path / 'in.md'
    md_file.write_text('| A | B |\n| --- | --- |\n| 1 | 2 |\n', encoding='utf-8')

    opts = FormatOptions(md_file=md_file, out_file=md_file, do_format_tables=True)
    Formatter(opts).format_markdown_file()

    assert md_file.read_text(encoding='utf-8') == (
        '| A   | B   |\n'
        '| --- | --- |\n'
        '| 1   | 2   |\n'
    )


def test_format_markdown_file_uses_stdin_and_stdout(monkeypatch:  pytest.MonkeyPatch,
                                                    capsys:       pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr('sys.stdin', __import__('io').StringIO('| A | B |\n| --- | --- |\n| 1 | 2 |\n'))

    opts = FormatOptions(md_file=None, out_file=None, do_format_tables=True)
    Formatter(opts).format_markdown_file()

    assert capsys.readouterr().out == (
        '| A   | B   |\n'
        '| --- | --- |\n'
        '| 1   | 2   |\n'
    )


def test_combining_marks_do_not_add_width() -> None:
    # 'e' + combining acute is one column wide, same as the plain 'e'
    md = (
        '| A | B |\n'
        '| --- | --- |\n'
        '| éx | 1 |\n'
    )
    assert _format(md) == (
        '| A   | B   |\n'
        '| --- | --- |\n'
        '| éx  | 1   |\n'
    )


def test_from_args_defaults_to_stdin_and_stdout() -> None:
    opts = FormatOptions.from_args(Namespace(md_file=None, out_file=None, in_place=False))

    assert opts.md_file          is None
    assert opts.out_file         is None
    assert opts.do_format_tables is True


def test_from_args_treats_dashes_as_stdin_and_stdout() -> None:
    opts = FormatOptions.from_args(Namespace(md_file=Path('-'), out_file=Path('-'), in_place=False))

    assert opts.md_file  is None
    assert opts.out_file is None


def test_from_args_keeps_real_paths() -> None:
    opts = FormatOptions.from_args(Namespace(md_file=Path('in.md'), out_file=Path('out.md'), in_place=False))

    assert opts.md_file  == Path('in.md')
    assert opts.out_file == Path('out.md')


def test_from_args_in_place_writes_back_to_the_input_file() -> None:
    opts = FormatOptions.from_args(Namespace(md_file=Path('in.md'), out_file=None, in_place=True))

    assert opts.md_file  == Path('in.md')
    assert opts.out_file == Path('in.md')


def test_from_args_in_place_without_an_input_file_is_an_error(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        FormatOptions.from_args(Namespace(md_file=None, out_file=None, in_place=True))

    assert exc_info.value.code == 1
    assert '--in-place' in capsys.readouterr().err


def test_formatting_a_file_onto_itself_is_safe(tmp_path: Path) -> None:
    f = tmp_path / 'doc.md'
    f.write_text('| A | B |\n| --- | --- |\n| 1 | 22 |\n', encoding='utf-8')

    opts = FormatOptions(md_file=f, out_file=f, do_format_tables=True)
    Formatter(opts).format_markdown_file()

    assert f.read_text(encoding='utf-8') == (
        '| A   | B   |\n'
        '| --- | --- |\n'
        '| 1   | 22  |\n'
    )
