from __future__ import annotations

__all__ = ['Preprocessor']

import re
import sys

from pathlib import Path
from typing  import Any

import emoji as pyemoji
import frontmatter  # type: ignore
import yaml

from .datatypes import MarkdownText, Metadata
from .fileio    import write_text_atomic
from .options   import PreprocessOptions


_EMOJI_CUSTOM_ALIASES: dict[str, str] = {
    ':tick:':  ':check_mark:',
    ':cross:': ':cross_mark:',
}



class Preprocessor:
    """
    Preprocess Markdown text/files: expand `{{references}}`, strip frontmatter,
    strip HTML comments, strip horizontal rules, collapse blank lines, and
    convert `:emoji:` shortcodes.

    TODO: It would be nice to implement this as an extension to markdown-it-py
    """

    def __init__(self, opts: PreprocessOptions) -> None:
        self.opts             = opts
        self.variables      = _load_variables(opts.variables_file) if opts.do_expand_references else {}

    def process_markdown_file(self) -> tuple[Path | None, Metadata]:
        if self.opts.md_file is None:
            md_text = sys.stdin.read()
        else:
            md_text = self.opts.md_file.read_text(encoding='utf-8')

        mdpp_text, metadata = self.process_markdown_text(md_text)

        if self.opts.mdpp_file is None:
            sys.stdout.write(mdpp_text)
        else:
            write_text_atomic(self.opts.mdpp_file, mdpp_text)

        return self.opts.mdpp_file, metadata

    def process_markdown_text(self, md_text: MarkdownText) -> tuple[MarkdownText, Metadata]:
        metadata  = dict(frontmatter.loads(md_text))
        mdpp_text = md_text

        if self.opts.do_expand_references:        mdpp_text = _expand_references        (mdpp_text, self.variables | metadata)
        if self.opts.do_strip_frontmatter:        mdpp_text = _strip_frontmatter        (mdpp_text)
        if self.opts.do_strip_comments:           mdpp_text = _strip_comments           (mdpp_text)
        if self.opts.do_strip_horizontal_rules:   mdpp_text = _strip_horizontal_rules   (mdpp_text)
        if self.opts.do_collapse_blank_lines:     mdpp_text = _collapse_blank_lines     (mdpp_text)
        if self.opts.do_convert_emoji_shortcodes: mdpp_text = _convert_emoji_shortcodes (mdpp_text)

        return mdpp_text, metadata



def _load_variables(variables_file: Path | None) -> Metadata:
    """
    Load the shared variables file: extra values available to `{{reference}}`
    expansion, as though they were in every document's frontmatter.

    Unlike frontmatter, these values are only ever substituted into the text —
    they are not part of the document's own metadata, so they don't reach the
    generated HTML's metadata comments.
    """

    if variables_file is None:
        return {}

    variables: Any = yaml.safe_load(variables_file.read_text(encoding='utf-8'))

    if variables is None: # Empty file
        return {}

    if not isinstance(variables, dict):
        raise ValueError(f'Variables file must hold a YAML mapping, not {type(variables).__name__}: {variables_file}')

    return variables # type: ignore[reportUnknownVariableType]



_REFERENCE_PATTERN = re.compile(r'\{\{([^{}]+)\}\}')



def _expand_references(md_text: MarkdownText, metadata: Metadata) -> str:
    """
    Expand `{{reference}}` placeholders, recursively: references in a
    substituted value are themselves expanded.
    """

    if not metadata:
        return md_text

    return _expand_references_recursively(md_text, metadata, ())



def _expand_references_recursively(text: str, metadata: Metadata, active_paths: tuple[str, ...]) -> str:
    """
    `active_paths` is the chain of references currently being expanded; a
    reference that reappears in its own expansion is a cycle, so it is left
    unexpanded rather than recursed into forever.
    """

    def expand_reference(match: re.Match[str]) -> str:
        metadata_path = match.group(1).strip()

        if metadata_path in active_paths:
            return match.group(0)

        value = _resolve_metadata_path(metadata, metadata_path)

        if value is None:
            return match.group(0)

        return _expand_references_recursively(value, metadata, active_paths + (metadata_path,))

    return _REFERENCE_PATTERN.sub(expand_reference, text)



def _resolve_metadata_path(metadata: Metadata, metadata_path: str) -> str | None:
    """
    Resolve a dot-separated path to a value in metadata.
    - Returns None if the path doesn't exist or the value isn't a string/number.
    """

    keys       = metadata_path.strip().split('.')
    value: Any = metadata

    # Walk the dotted path
    for key in keys:
        if isinstance(value, dict) and key in value:
            value = value[key] # type: ignore[reportUnknownVariableType]
        else:
            return None

    if not isinstance(value, (str, int, float, bool)):
        return None

    return str(value)



def _strip_frontmatter(text: MarkdownText) -> MarkdownText:
    # Remove YAML frontmatter block --- ... ---
    text = re.sub(r'\A---\n.*?^---\s*$\n?', '', text, flags=re.MULTILINE | re.DOTALL)

    # If text now starts with a horizontal rule (---), add a blank line before it
    # to prevent it from being mistaken as frontmatter by downstream processors
    if text.startswith('---'):
        text = '\n' + text

    return text



def _strip_comments(text: MarkdownText) -> MarkdownText:
    """
    Remove whole-line and inline HTML comments <!-- ... -->
    """

    text = re.sub(r'^[ \t]*<!--.*?-->[ \t]*\n?', '', text, flags=re.DOTALL | re.MULTILINE)
    text = re.sub(r'<!--.*?-->',                 '', text, flags=re.DOTALL)

    return text



def _strip_horizontal_rules(text: MarkdownText) -> MarkdownText:
    """
    Horizontal rules can be:
    - Three or more hyphens:     ---
    - Three or more asterisks:   ***
    - Three or more underscores: ___

    They must be on a line by themselves, optionally with leading and/or trailing spaces, and preceded by a blank line

    TODO: Handle horizontal rules that aren't preceded by a blank line, and in general comply better with Markdown
    """

    return re.sub(r'(^\n|\n\n)[ \t]*(---+|\*\*\*+|___+)[ \t]*\n', '\n', text)



def _collapse_blank_lines(text: MarkdownText) -> MarkdownText:
    """
    Collapse two or more contiguous blank lines into a single blank line
    - Note that one blank line = two newlines in a row
    - Also collapose multiple leading and trailing newlines
    """

    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'^\n+',   '\n',   text)
    text = re.sub(r'\n+$',   '\n',   text)

    return text



def _convert_emoji_shortcodes(text: MarkdownText) -> MarkdownText:
    """
    Convert emoji shortcodes like :white_check_mark: to actual emoji characters.

    Delegates to the emoji package (using `language='alias'` so common GitHub-
    style aliases like :white_check_mark: also work). A small custom-alias map
    handles project-specific shortcodes that the package doesn't know.
    """

    for alias, replacement in _EMOJI_CUSTOM_ALIASES.items():
        text = text.replace(alias, replacement)

    return pyemoji.emojize(text, language = 'alias')
