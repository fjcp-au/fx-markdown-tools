# type: ignore

"""
Tests for MarkdownGenerator: file and stdin/stdout paths.
"""
from __future__ import annotations

import io
import sys

from pathlib import Path

import pytest

from fx_markdown_tools.markdown_generator.generator import MarkdownGenerator
from fx_markdown_tools.options                      import MarkdownOptions


def test_generator_writes_markdown_file(tmp_path: Path) -> None:
    html_file = tmp_path / 'note.html'
    md_file   = tmp_path / 'note.md'
    html_file.write_text('<h1>Title</h1><p>Some <strong>bold</strong> text.</p>')

    MarkdownGenerator(MarkdownOptions(
        html_file = html_file,
        md_file   = md_file,
    )).generate()

    markdown = md_file.read_text()
    assert '# Title'      in markdown
    assert '**bold**'     in markdown


def test_generator_reads_stdin_writes_stdout(
    monkeypatch: pytest.MonkeyPatch,
    capsys:      pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(sys, 'stdin', io.StringIO('<p>Hello World</p>'))

    MarkdownGenerator(MarkdownOptions(
        html_file = None,
        md_file   = None,
    )).generate()

    assert 'Hello World' in capsys.readouterr().out
