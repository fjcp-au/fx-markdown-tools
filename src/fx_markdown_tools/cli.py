from __future__ import annotations

__all__ = ['main']

import sys

from argparse  import ArgumentParser, Namespace, _SubParsersAction # type: ignore[reportPrivateUsage]
from pathlib   import Path

from ._version import __version__

from .formatter          import Formatter
from .html_generator    import HTMLGenerator
from .markdown_generator import MarkdownGenerator
from .options            import Command, InputFormat, Options
from .preprocessor       import Preprocessor



def main() -> None:
    args = _parse_args()
    opts = Options.from_args(args)

    try:
        match opts.cmd:
            case Command.PREPROC:
                assert opts.preproc is not None
                Preprocessor(opts.preproc).process_markdown_file()

            case Command.CONVERT:
                assert opts.convert is not None
                if opts.convert.input_format == InputFormat.MARKDOWN:
                    assert opts.convert.html is not None
                    HTMLGenerator(opts.convert.html).generate()
                else:
                    assert opts.convert.markdown is not None
                    MarkdownGenerator(opts.convert.markdown).generate()

            case Command.FORMAT:
                assert opts.format is not None
                Formatter(opts.format).format_markdown_file()

    except Exception as e:
        print(f'ERROR: {e}', file=sys.stderr)
        sys.exit(2)



def _parse_args() -> Namespace:
    main_parser = ArgumentParser(
        prog        = 'fx-markdown-tools',
        description = 'fx-markdown-tools — tools for working with Markdown documents',
    )
    main_parser.add_argument(
        '-V', '--version',
        action  = 'version',
        version = f'%(prog)s {__version__}',
    )
    subparsers = main_parser.add_subparsers(
        dest     = 'cmd',
        title    = 'command',
        required = True,
    )

    _add_preprocess_subparser(subparsers)
    _add_convert_subparser   (subparsers)
    _add_format_subparser    (subparsers)

    return main_parser.parse_args()



def _add_preprocess_subparser(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    p = subparsers.add_parser(
        'preproc',
        help        = 'Preprocess a Markdown file',
        description = 'Expand references, strip frontmatter/comments, convert emoji shortcodes, etc',
    )
    p.add_argument(
        '-i', '--input',
        dest     = 'md_file',
        metavar  = '<markdown-file>',
        type     = Path,
        help     = "Input Markdown file (omit or '-' for stdin)"
    )
    p.add_argument(
        '-o', '--output',
        dest    = 'mdpp_file',
        metavar = '<mdpp-file>',
        type    = Path,
        help    = "Output .mdpp file (omit or '-' for stdout)"
    )
    p.add_argument(
        '-y', '--variables',
        dest    = 'variables_file',
        metavar = '<variables-file>',
        type    = Path,
        help    = 'YAML file of extra values for {{key}} expansion, as though they were in every document\'s frontmatter (default: variables.yaml if present)'
    )
    p.add_argument('-r', '--expand-references',        action='store_true', help='Expand {{key}} references from YAML frontmatter')
    p.add_argument('-f', '--strip-frontmatter',        action='store_true', help='Remove YAML frontmatter block'                  )
    p.add_argument('-c', '--strip-comments',           action='store_true', help='Remove HTML comments'                           )
    p.add_argument('-d', '--strip-horizontal-rules',   action='store_true', help='Remove horizontal rules (---, ***, ___)'        )
    p.add_argument('-b', '--collapse-blank-lines',     action='store_true', help='Collapse consecutive blank lines'               )
    p.add_argument('-e', '--convert-emoji-shortcodes', action='store_true', help='Convert :shortcode: to emoji'                   )
    p.add_argument('-a', '--all',                      action='store_true', help='Enable all processing options'                  )



def _add_convert_subparser(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    p = subparsers.add_parser(
        'convert',
        help        = 'Convert between Markdown and HTML',
        description = (
            'Convert a Markdown file to a styled HTML page, or an HTML fragment to Markdown. '
            'The direction is guessed from the input file extension, or set explicitly with '
            '--input-format. When the direction cannot be guessed (e.g. reading from stdin '
            'with no --input-format), the input is assumed to be Markdown.'
        ),
    )
    p.add_argument(
        '-i', '--input',
        dest     = 'input',
        metavar  = '<input-file>',
        type     = Path,
        help     = "Input Markdown or HTML file (omit or '-' for stdin)"
    )
    p.add_argument(
        '-f', '--input-format',
        dest    = 'input_format',
        choices = ['markdown', 'html'],
        help    = "Format of the input file, overriding extension-based detection (default: guessed from <input-file>, or 'markdown')"
    )
    p.add_argument(
        '-s', '--skip-unchanged',
        action = 'store_true',
        help   = 'When converting to HTML with -o, skip the conversion if the output file already records a matching hash of the input Markdown'
    )
    p.add_argument(
        '-o', '--output',
        dest     = 'output',
        metavar  = '<output-file>',
        type     = Path,
        help     = "Output file (omit or '-' for stdout)"
    )
    p.add_argument(
        '-c', '--css',
        dest    = 'css_file',
        metavar = '<css-file>',
        type    = Path,
        help    = 'CSS file to embed when converting to HTML (default: a .css file next to the input file with the same name, if present, otherwise built-in)'
    )
    p.add_argument(
        '-j', '--js',
        dest    = 'js_file',
        metavar = '<js-file>',
        type    = Path,
        help    = 'JavaScript file to embed when converting to HTML (default: none)'
    )
    p.add_argument('-r', '--strip-hr',      action='store_true', help='Strip horizontal rules from Markdown when converting to HTML')
    p.add_argument('-n', '--no-preproc',    action='store_true', help='Skip preprocessing (reference expansion, frontmatter/comment stripping, emoji conversion, etc.) when converting to HTML')
    p.add_argument('-k', '--keep-md-links', action='store_true', help='Keep links to Markdown files as they are, instead of rewriting them to point at the corresponding .html file')



def _add_format_subparser(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    p = subparsers.add_parser(
        'format',
        help        = 'Tidy up the formatting of a Markdown file',
        description = (
            'Reformat a Markdown file, leaving its content unchanged. Currently only tables '
            'are formatted: the columns of each pipe table are padded so that they line up, '
            'with each column\'s alignment markers preserved.'
        ),
    )
    p.add_argument(
        '-i', '--input',
        dest    = 'md_file',
        metavar = '<markdown-file>',
        type    = Path,
        help    = "Input Markdown file (omit or '-' for stdin)"
    )
    output = p.add_mutually_exclusive_group()
    output.add_argument(
        '-o', '--output',
        dest    = 'out_file',
        metavar = '<markdown-file>',
        type    = Path,
        help    = "Output Markdown file (omit or '-' for stdout)"
    )
    output.add_argument(
        '-w', '--in-place',
        dest   = 'in_place',
        action = 'store_true',
        help   = 'Write the result back to the input file'
    )



if __name__ == '__main__':  # pragma: no cover
    main()
