from __future__ import annotations

__all__ = ['Options', 'PreprocessOptions', 'ConvertOptions', 'FormatOptions', 'InputFormat', 'HTMLOptions', 'MarkdownOptions']

import sys

from argparse    import Namespace
from dataclasses import dataclass
from enum        import Enum
from pathlib     import Path
from typing      import Self



class Command(Enum):
    PREPROC = 'preproc'
    CONVERT = 'convert'
    FORMAT  = 'format'



class InputFormat(Enum):
    MARKDOWN = 'markdown'
    HTML     = 'html'


MARKDOWN_SUFFIXES = {'.md', '.markdown', '.mdown', '.mkd', '.mdpp'}
HTML_SUFFIXES     = {'.html', '.htm'}

DEFAULT_VARIABLES_FILE = Path('variables.yaml')


def _default_variables_file() -> Path | None:
    """The shared variables file to use when none was asked for: `variables.yaml` if it happens to be there, otherwise none."""

    return DEFAULT_VARIABLES_FILE if DEFAULT_VARIABLES_FILE.is_file() else None


def _resolve_variables_file(variables_file: Path | None) -> Path | None:
    """
    Work out which shared variables file (if any) to use for `{{reference}}` expansion.
    - Given explicitly: it must exist
    - Not given: fall back to the default
    """

    if variables_file is None:
        return _default_variables_file()

    if not variables_file.is_file():
        print(f'ERROR: Variables file not found: {variables_file}', file=sys.stderr)
        sys.exit(1) # TODO: Raise an exception

    return variables_file


def _companion_css_file(md_file: Path | None) -> Path | None:
    """The CSS file sitting next to the input file, with the same name but a `.css` extension, if there is one."""

    if md_file is None:
        return None # stdin: nothing to sit next to

    css_file = md_file.with_suffix('.css')

    return css_file if css_file.is_file() else None


def _resolve_css_file(css_file: Path | None, md_file: Path | None) -> Path | None:
    """
    Work out which CSS file (if any) to embed in the generated HTML.
    - Given explicitly: it must exist
    - Not given: fall back to the companion `.css` file next to the input, or None for the built-in CSS
    """

    if css_file is None:
        return _companion_css_file(md_file)

    if not css_file.is_file():
        print(f'ERROR: CSS file not found: {css_file}', file=sys.stderr)
        sys.exit(1) # TODO: Raise an exception

    return css_file


def _detect_input_format(args: Namespace) -> InputFormat:
    if args.input_format is not None:
        return InputFormat(args.input_format)

    if args.input is not None:
        suffix = Path(args.input).suffix.lower()
        if suffix in HTML_SUFFIXES:
            return InputFormat.HTML
        if suffix in MARKDOWN_SUFFIXES:
            return InputFormat.MARKDOWN

    return InputFormat.MARKDOWN # Default when direction can't be guessed (e.g. stdin)



@dataclass
class Options:
    cmd:      Command
    preproc:  PreprocessOptions | None
    convert:  ConvertOptions    | None
    format:   FormatOptions     | None

    @classmethod
    def from_args(cls, args: Namespace) -> Self:
        cmd = Command(args.cmd)
        return cls(
            cmd     = cmd,
            preproc = PreprocessOptions.from_args(args) if cmd == Command.PREPROC else None,
            convert = ConvertOptions   .from_args(args) if cmd == Command.CONVERT else None,
            format  = FormatOptions    .from_args(args) if cmd == Command.FORMAT  else None,
        )



@dataclass
class ConvertOptions:
    input_format: InputFormat
    html:         HTMLOptions     | None
    markdown:     MarkdownOptions | None

    @classmethod
    def from_args(cls, args: Namespace) -> Self:
        input_format = _detect_input_format(args)

        if input_format == InputFormat.MARKDOWN:
            html_args = Namespace(
                md_file        = args.input,
                css_file       = args.css_file,
                js_file        = args.js_file,
                html_file      = args.output,
                strip_hr       = args.strip_hr,
                no_preproc     = args.no_preproc,
                keep_md_links  = args.keep_md_links,
                skip_unchanged = args.skip_unchanged,
            )
            return cls(input_format=input_format, html=HTMLOptions.from_args(html_args), markdown=None)

        md_args = Namespace(
            html_file = args.input,
            md_file   = args.output,
        )
        return cls(input_format=input_format, html=None, markdown=MarkdownOptions.from_args(md_args))



@dataclass
class FormatOptions:
    md_file:          Path | None
    out_file:         Path | None
    do_format_tables: bool

    @classmethod
    def from_args(cls, args: Namespace) -> Self:
        if args.md_file is None:
            pass                # stdin
        elif str(args.md_file) == '-':
            args.md_file = None # stdin

        if args.out_file is None:
            pass                 # stdout
        elif str(args.out_file) == '-':
            args.out_file = None # stdout

        if args.in_place:
            if args.md_file is None:
                print('ERROR: --in-place needs an input file (-i), as there is nothing to write back to', file=sys.stderr)
                sys.exit(1) # TODO: Raise an exception
            args.out_file = args.md_file

        # Table formatting is currently the only kind of formatting, so it's also
        # what happens when no formatting option is given
        do_format_tables = True

        return cls(
            md_file          = args.md_file,
            out_file         = args.out_file,
            do_format_tables = do_format_tables,
        )



@dataclass
class PreprocessOptions:
    md_file:                     Path | None
    mdpp_file:                   Path | None
    variables_file:              Path | None
    do_expand_references:        bool
    do_strip_frontmatter:        bool
    do_strip_comments:           bool
    do_strip_horizontal_rules:   bool
    do_collapse_blank_lines:     bool
    do_convert_emoji_shortcodes: bool

    @classmethod
    def from_args(cls, args: Namespace) -> Self:
        if args.md_file is None:
            pass                # stdin
        elif str(args.md_file) == '-':
            args.md_file = None # stdin

        if args.mdpp_file is None:
            pass                     # stdout
        elif str(args.mdpp_file) == '-':
            args.mdpp_file = None    # stdout

        if args.all:
            args.expand_references        = True
            args.strip_frontmatter        = True
            args.strip_comments           = True
            args.strip_horizontal_rules   = True
            args.collapse_blank_lines     = True
            args.convert_emoji_shortcodes = True

        if not any([
            args.expand_references,
            args.strip_frontmatter,
            args.strip_comments,
            args.strip_horizontal_rules,
            args.collapse_blank_lines,
            args.convert_emoji_shortcodes
        ]):
            print('ERROR: At least one processing option (-r, -f, -c, -d, -b, -e, or -a) is required', file=sys.stderr)
            sys.exit(1) # TODO: Raise an exception

        return cls(
            md_file                     = args.md_file,
            mdpp_file                   = args.mdpp_file,
            variables_file              = _resolve_variables_file(args.variables_file),
            do_expand_references        = args.expand_references,
            do_strip_frontmatter        = args.strip_frontmatter,
            do_strip_comments           = args.strip_comments,
            do_strip_horizontal_rules   = args.strip_horizontal_rules,
            do_collapse_blank_lines     = args.collapse_blank_lines,
            do_convert_emoji_shortcodes = args.convert_emoji_shortcodes,
        )



@dataclass
class HTMLOptions:
    md_file:             Path | None
    variables_file:      Path | None
    css_file:            Path | None
    js_file:             Path | None
    html_file:           Path | None
    do_strip_hr:         bool
    do_preprocess:       bool
    do_rewrite_md_links: bool
    do_skip_unchanged:   bool

    @classmethod
    def from_args(cls, args: Namespace) -> Self:
        if args.md_file is None:
            pass                # stdin
        elif str(args.md_file) == '-':
            args.md_file = None # stdin

        if args.html_file is None:
            pass                    # stdout
        elif str(args.html_file) == '-':
            args.html_file = None   # stdout

        return cls(
            md_file             = args.md_file,
            variables_file      = _default_variables_file(), # `convert` always preprocesses with the default settings; use `preproc` for control over them
            css_file            = _resolve_css_file(args.css_file, args.md_file),
            js_file             = args.js_file,
            html_file           = args.html_file,
            do_strip_hr         = args.strip_hr,
            do_preprocess       = not args.no_preproc,
            do_rewrite_md_links = not args.keep_md_links,
            do_skip_unchanged   = args.skip_unchanged,
        )



@dataclass
class MarkdownOptions:
    html_file: Path | None
    md_file:   Path | None

    @classmethod
    def from_args(cls, args: Namespace) -> Self:
        if args.html_file is None:
            pass                  # stdin
        elif str(args.html_file) == '-':
            args.html_file = None # stdin

        if args.md_file is None:
            pass                   # stdout
        elif str(args.md_file) == '-':
            args.md_file = None    # stdout

        return cls(
            html_file = args.html_file,
            md_file   = args.md_file,
        )
