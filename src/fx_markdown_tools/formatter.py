from __future__ import annotations

__all__ = ['Formatter']

import re
import sys
import unicodedata

from dataclasses import dataclass
from enum        import Enum
from pathlib     import Path

from .datatypes import MarkdownText
from .fileio    import write_text_atomic
from .options   import FormatOptions


_FENCE_RE     = re.compile(r'^[ \t]*(```+|~~~+)')
_DELIMITER_RE = re.compile(r'^[ \t]*\|?[ \t]*:?-+:?[ \t]*(\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*$')

_MIN_DELIMITER_WIDTH = 3



class Alignment(Enum):
    DEFAULT = 'default' # No alignment markers in the delimiter row (renders left-aligned)
    LEFT    = 'left'
    CENTER  = 'center'
    RIGHT   = 'right'



class Formatter:
    """
    Tidy up the formatting of Markdown text/files.

    Currently only tables are formatted: the columns of each GFM pipe table are
    padded so that the cells line up, and the delimiter row is rebuilt to match
    (preserving each column's alignment markers).
    """

    def __init__(self, opts: FormatOptions) -> None:
        self.opts = opts

    def format_markdown_file(self) -> Path | None:
        if self.opts.md_file is None:
            md_text = sys.stdin.read()
        else:
            md_text = self.opts.md_file.read_text(encoding='utf-8')

        formatted_text = self.format_markdown_text(md_text)

        if self.opts.out_file is None:
            sys.stdout.write(formatted_text)
        elif self._is_in_place() and formatted_text == md_text:
            pass # Nothing changed, so leave the file (and its timestamp) alone
        else:
            write_text_atomic(self.opts.out_file, formatted_text)

        return self.opts.out_file

    def _is_in_place(self) -> bool:
        """Are we writing back to the same file we read from?"""

        return self.opts.md_file is not None and self.opts.out_file == self.opts.md_file

    def format_markdown_text(self, md_text: MarkdownText) -> MarkdownText:
        formatted_text = md_text

        if self.opts.do_format_tables: formatted_text = _format_tables(formatted_text)

        return formatted_text



@dataclass
class _Table:
    """A parsed pipe table: the header cells, the column alignments, and the body rows."""

    indent:     str
    header:     list[str]
    alignments: list[Alignment]
    body:       list[list[str]]



def _format_tables(text: MarkdownText) -> MarkdownText:
    """
    Reformat every GFM pipe table in `text` so that its columns line up.

    Lines inside fenced code blocks are left untouched, as are any tables whose
    delimiter row doesn't have the same number of cells as the header row (GFM
    doesn't treat those as tables either).
    """

    lines                  = text.split('\n')
    formatted: list[str]   = []
    open_fence: str | None = None
    i                      = 0

    while i < len(lines):
        line = lines[i]

        if open_fence is not None:
            formatted.append(line)
            if _closes_fence(line, open_fence):
                open_fence = None
            i += 1
            continue

        fence_match = _FENCE_RE.match(line)
        if fence_match:
            formatted.append(line)
            open_fence = fence_match.group(1)
            i += 1
            continue

        table, next_i = _parse_table(lines, i)
        if table is None:
            formatted.append(line)
            i += 1
            continue

        formatted.extend(_render_table(table))
        i = next_i

    return '\n'.join(formatted)



def _closes_fence(line: str, open_fence: str) -> bool:
    match = _FENCE_RE.match(line)
    return match is not None and match.group(1)[0] == open_fence[0] and len(match.group(1)) >= len(open_fence)



def _parse_table(lines: list[str], start: int) -> tuple[_Table | None, int]:
    """
    Try to parse a pipe table starting at `lines[start]`.
    - Returns the table (or None if there isn't one) and the index of the first line after it.
    """

    if start + 1 >= len(lines):
        return None, start

    header_line    = lines[start]
    delimiter_line = lines[start + 1]

    if '|' not in header_line or not _DELIMITER_RE.match(delimiter_line):
        return None, start

    header     = _split_row(header_line)
    alignments = [_cell_alignment(cell) for cell in _split_row(delimiter_line)]

    if not header or len(header) != len(alignments):
        return None, start

    body: list[list[str]] = []
    i = start + 2
    while i < len(lines) and '|' in lines[i] and lines[i].strip():
        body.append(_split_row(lines[i]))
        i += 1

    indent = re.match(r'[ \t]*', header_line).group(0) # type: ignore[union-attr]

    return _Table(indent=indent, header=header, alignments=alignments, body=body), i



def _split_row(line: str) -> list[str]:
    """
    Split a table row into its cells, ignoring escaped (`\\|`) pipes and the
    optional leading and trailing pipes.
    """

    row = line.strip()
    if row.startswith('|'):
        row = row[1:]
    if row.endswith('|') and not row.endswith(r'\|'):
        row = row[:-1]

    cells:   list[str] = []
    current: list[str] = []
    escaped  = False

    for char in row:
        if escaped:
            current.append(char)
            escaped = False
        elif char == '\\':
            current.append(char)
            escaped = True
        elif char == '|':
            cells.append(''.join(current).strip())
            current = []
        else:
            current.append(char)

    cells.append(''.join(current).strip())

    return cells



def _cell_alignment(delimiter_cell: str) -> Alignment:
    cell = delimiter_cell.strip()

    if cell.startswith(':') and cell.endswith(':'): return Alignment.CENTER
    if cell.endswith(':'):                          return Alignment.RIGHT
    if cell.startswith(':'):                        return Alignment.LEFT

    return Alignment.DEFAULT



def _render_table(table: _Table) -> list[str]:
    columns = len(table.header)
    rows    = [table.header] + table.body

    # Normalise every row to the header's column count (GFM pads/truncates the same way)
    rows = [(row + [''] * columns)[:columns] for row in rows]

    widths = [
        max(
            _MIN_DELIMITER_WIDTH,
            max(_display_width(row[column]) for row in rows),
        )
        for column in range(columns)
    ]

    header, *body = rows

    lines = [_render_row(table.indent, header, widths, table.alignments)]
    lines.append(_render_delimiter_row(table.indent, widths, table.alignments))
    lines.extend(_render_row(table.indent, row, widths, table.alignments) for row in body)

    return lines



def _render_row(indent: str, cells: list[str], widths: list[int], alignments: list[Alignment]) -> str:
    padded = [_pad(cell, width, alignment) for cell, width, alignment in zip(cells, widths, alignments)]

    return f'{indent}| ' + ' | '.join(padded) + ' |'



def _render_delimiter_row(indent: str, widths: list[int], alignments: list[Alignment]) -> str:
    cells: list[str] = []

    for width, alignment in zip(widths, alignments):
        match alignment:
            case Alignment.DEFAULT: cells.append('-' * width)
            case Alignment.LEFT:    cells.append(':' + '-' * (width - 1))
            case Alignment.RIGHT:   cells.append('-' * (width - 1) + ':')
            case Alignment.CENTER:  cells.append(':' + '-' * (width - 2) + ':')

    return f'{indent}| ' + ' | '.join(cells) + ' |'



def _pad(cell: str, width: int, alignment: Alignment) -> str:
    padding = width - _display_width(cell)

    match alignment:
        case Alignment.RIGHT:  return ' ' * padding + cell
        case Alignment.CENTER: return ' ' * (padding // 2) + cell + ' ' * (padding - padding // 2)
        case _:                return cell + ' ' * padding



def _display_width(text: str) -> int:
    """
    Width of `text` in terminal columns.
    - Wide/fullwidth characters (CJK, most emoji) count as two columns
    - Combining marks and format characters (e.g. the emoji variation selector) count as none
    """

    width = 0

    for char in text:
        if unicodedata.combining(char) or unicodedata.category(char) in {'Me', 'Cf'}:
            continue
        width += 2 if unicodedata.east_asian_width(char) in {'W', 'F'} else 1

    return width
