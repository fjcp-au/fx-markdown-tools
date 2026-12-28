# type: ignore

"""
Tests for html_generator.metadata.get_page_title.
"""
from __future__ import annotations

from pathlib import Path

from fx_markdown_tools.html_generator.metadata import INPUT_MARKDOWN_HASH_KEY, get_page_title, read_input_markdown_hash


def test_first_h1_used_as_title(tmp_path: Path) -> None:
    title = get_page_title(tmp_path / 'foo.md', '# Top Heading\n\nbody\n')
    assert title == 'Top Heading'


def test_first_h1_wins_over_later_headings(tmp_path: Path) -> None:
    title = get_page_title(tmp_path / 'foo.md', '# First\n\n# Second\n')
    assert title == 'First'


def test_falls_back_to_file_stem(tmp_path: Path) -> None:
    title = get_page_title(tmp_path / 'my-note.md', 'no heading here\n')
    assert title == 'my-note'


def test_read_input_markdown_hash_returns_none_for_unreadable_file(tmp_path: Path) -> None:
    assert read_input_markdown_hash(tmp_path / 'does-not-exist.html') is None


def test_read_input_markdown_hash_reads_metadata_comment(tmp_path: Path) -> None:
    html_file = tmp_path / 'page.html'
    html_file.write_text(f'<!DOCTYPE html>\n<!-- {INPUT_MARKDOWN_HASH_KEY}: abc123 -->\n<html></html>\n')

    assert read_input_markdown_hash(html_file) == 'abc123'
