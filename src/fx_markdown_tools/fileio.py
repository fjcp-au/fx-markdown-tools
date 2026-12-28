"""
File I/O helpers
"""

from __future__ import annotations

__all__ = ['write_text_atomic']

import os
import shutil
import tempfile

from pathlib import Path



def write_text_atomic(path: Path, text: str, encoding: str = 'utf-8') -> None:
    """
    Write `text` to `path` atomically.

    The text is written to a temporary file alongside the target, which is then
    renamed over it. This means:
    - A reader sees either the old file or the new one, never a half-written one
    - An interrupted or failed write leaves the original file intact
    - Writing a file that is also being read from (in-place editing) is safe

    The temporary file is created in the target's directory so that the rename
    stays on one filesystem (`os.replace` is only atomic within a filesystem).
    An existing target's permissions are carried over to the replacement.
    """

    fd, temp_name = tempfile.mkstemp(dir=path.parent, prefix=f'.{path.name}.', suffix='.tmp')
    temp_path     = Path(temp_name)

    try:
        with os.fdopen(fd, 'w', encoding=encoding) as f:
            f.write(text)

        if path.exists():
            shutil.copymode(path, temp_path) # mkstemp creates 0600, so restore the original's mode
        else:
            os.chmod(temp_path, 0o666 & ~_umask())

        os.replace(temp_path, path)

    except BaseException:
        temp_path.unlink(missing_ok=True)
        raise



def _umask() -> int:
    """Read the current umask (which can only be read by setting it, so set it straight back)."""

    mask = os.umask(0)
    os.umask(mask)

    return mask
