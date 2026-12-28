# type: ignore

"""
Tests for the atomic file writer (fileio.py).
"""
from __future__ import annotations

import os

from pathlib import Path

import pytest

from fx_markdown_tools.fileio import write_text_atomic


def test_writes_a_new_file(tmp_path: Path) -> None:
    f = tmp_path / 'new.txt'

    write_text_atomic(f, 'hello\n')

    assert f.read_text(encoding='utf-8') == 'hello\n'


def test_overwrites_an_existing_file(tmp_path: Path) -> None:
    f = tmp_path / 'existing.txt'
    f.write_text('old\n', encoding='utf-8')

    write_text_atomic(f, 'new\n')

    assert f.read_text(encoding='utf-8') == 'new\n'


def test_leaves_no_temporary_files_behind(tmp_path: Path) -> None:
    write_text_atomic(tmp_path / 'out.txt', 'x')

    assert [p.name for p in tmp_path.iterdir()] == ['out.txt']


def test_an_existing_files_permissions_are_preserved(tmp_path: Path) -> None:
    f = tmp_path / 'existing.txt'
    f.write_text('old\n', encoding='utf-8')
    f.chmod(0o640)

    write_text_atomic(f, 'new\n')

    assert f.stat().st_mode & 0o777 == 0o640


def test_a_new_file_is_readable_rather_than_private(tmp_path: Path) -> None:
    f = tmp_path / 'new.txt'

    write_text_atomic(f, 'x')

    # mkstemp would have given 0600; the umask-derived mode should be more permissive
    assert f.stat().st_mode & 0o044


def test_a_failed_write_leaves_the_original_intact_and_cleans_up(monkeypatch: pytest.MonkeyPatch,
                                                                 tmp_path:    Path) -> None:
    f = tmp_path / 'existing.txt'
    f.write_text('original\n', encoding='utf-8')

    def boom(*args: object, **kwargs: object) -> None:
        raise OSError('disk full')

    monkeypatch.setattr(os, 'replace', boom)

    with pytest.raises(OSError):
        write_text_atomic(f, 'replacement\n')

    assert f.read_text(encoding='utf-8') == 'original\n'
    assert [p.name for p in tmp_path.iterdir()] == ['existing.txt']


def test_unicode_round_trips(tmp_path: Path) -> None:
    f = tmp_path / 'unicode.txt'

    write_text_atomic(f, '日本語 ✅ café\n')

    assert f.read_text(encoding='utf-8') == '日本語 ✅ café\n'
