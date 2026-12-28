from __future__ import annotations

__all__ = ['make_html_page', 'format_html_page']

import re

from pathlib       import Path
from typing        import Any

from bs4         import BeautifulSoup, Doctype, Tag, Comment
from bs4.element import NavigableString
from bs4.dammit  import EntitySubstitution

from ..datatypes import HTMLText, PageTitle, Metadata



HTML_TEMPLATE    = Path(__file__).parent / 'template.html'
DEFAULT_CSS_FILE = Path(__file__).parent / 'default.css'



def make_html_page(
    metadata:   Metadata,
    html_body:  HTMLText,
    page_title: PageTitle,
    css_file:   Path | None = None,
    js_file:    Path | None = None
) -> HTMLText:
    html_template = HTML_TEMPLATE.read_text(encoding='utf-8')

    return html_template.format(
        metadata   = _format_metadata(metadata),
        page_title = page_title,
        css        = _get_css(css_file),
        body       = html_body,
        js         = _get_js(js_file),
    )



def _format_metadata(metadata: Metadata) -> HTMLText:
    return ''.join(
        f'<!-- {k}: {_sanitise_comment_text(str(v or ""))} -->\n'
        for k, v in metadata.items()
    )



def _sanitise_comment_text(text: str) -> str:
    return text.replace('-->', '--&gt;').replace('\n', ' ')



def _get_css(css_file: Path | None) -> HTMLText:
    if css_file is None:
        css_file = DEFAULT_CSS_FILE

    css_text = css_file.read_text(encoding='utf-8')

    css_indented = '\n'.join(
        f'            {line}' if line.strip() else ''
        for line in css_text.splitlines()
    )

    return css_indented.lstrip()



def _get_js(js_file: Path | None) -> HTMLText:
    if js_file is None:
        return ''

    js_text = js_file.read_text(encoding='utf-8')

    js_indented = '\n'.join(
        f'            {line}' if line.strip() else ''
        for line in js_text.splitlines()
    )

    return js_indented.lstrip()



# TODO: Split this out into a separate format_html package.
def format_html_page(html_page: HTMLText) -> HTMLText:
    # This is all because BS .prettify() is such BS,
    # and it's better to serialise from BS ourselves than fix its text output with regexes

    return _bs_to_html(
        BeautifulSoup(html_page, 'html.parser')
    )



# Tags that must always be rendered multi-line, regardless of their content.
# These are top-level document structure and block containers whose contents
# should always be indented children, not flattened onto a single line.
_ALWAYS_MULTILINE_TAGS = {
    # Document structure
    'html', 'head', 'body',
    # Block containers
    'ul', 'ol', 'div', 'section', 'article', 'aside', 'nav', 'header',
    'footer', 'main', 'figure', 'blockquote', 'table', 'thead', 'tbody',
    'tfoot', 'tr', 'form', 'fieldset', 'details', 'dl',
}

# Block-flow tags: appear in normal flow on their own line. A tag is rendered
# multi-line if any of its descendants is one of these. Such a tag itself, if
# it contains only inline content, may still be rendered single-line.
# Note: `hr` is omitted here because it appears in `_SELF_CLOSING_TAGS` and is
# dispatched there before this set is consulted.
_BLOCK_FLOW_TAGS = {
    'p', 'li', 'td', 'th', 'dt', 'dd',
    'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'caption', 'figcaption', 'summary', 'legend',
}

# Tags whose presence as a descendant forces multi-line rendering.
_BLOCK_LEVEL_TAGS = _ALWAYS_MULTILINE_TAGS | _BLOCK_FLOW_TAGS

_SELF_CLOSING_TAGS = {
    'meta', 'link', 'br', 'hr', 'img'
}

_RAW_TEXT_TAGS = {
    'style', 'script'
}

# Tags whose whitespace is significant and must be preserved verbatim (no
# whitespace collapsing, no re-indentation of their content).
_PREFORMATTED_TAGS = {
    'pre'
}

_bs_encode_text = EntitySubstitution.substitute_html



def _bs_to_html(parent: BeautifulSoup | Tag, indent_level: int = 0) -> HTMLText:
    lines: list[HTMLText] = [] # Technically each 'line' could be multiple lines
    indent            = '    ' * indent_level

    def add_line(line: HTMLText, do_indent: bool = True) -> None:
        if do_indent: line = indent + line
        lines.append(line)

    for child in parent.children:
        match child:
            case Doctype():
                add_line(f'<!DOCTYPE {child}>', do_indent=False)

            case Comment():
                add_line(f'<!-- {child.strip()} -->')

            case NavigableString():
                if text := child.strip():
                    add_line(f'{_bs_encode_text(text)}')

            case Tag():
                attrs = _bs_attrs_to_str(child)

                if child.name in _SELF_CLOSING_TAGS:
                    add_line(f'<{child.name}{attrs}/>')

                elif child.name in _PREFORMATTED_TAGS:
                    inner = _bs_preformatted_to_html(child)
                    add_line(f'<{child.name}{attrs}>{inner}</{child.name}>')

                elif (
                    child.name not in _RAW_TEXT_TAGS
                    and child.name not in _ALWAYS_MULTILINE_TAGS
                    and not _has_block_descendant(child)
                ):
                    # Pure inline content → render this tag (and all its
                    # content) on a single line.
                    inner = _bs_tag_to_line(child)
                    add_line(f'<{child.name}{attrs}>{inner}</{child.name}>')

                else:
                    if child.name in _RAW_TEXT_TAGS:
                        content = child.get_text() # Don't HTML-encode content of style/script tags
                    else:
                        content = _bs_to_html(child, indent_level + 1)

                    add_line(f'<{child.name}{attrs}>')
                    add_line(content, do_indent=False)
                    add_line(f'</{child.name}>')

            case _:  # pragma: no cover
                raise TypeError(f'Unexpected BeautifulSoup node type: {type(child).__name__}')

    return '\n'.join(l for l in lines if l)



def _has_block_descendant(tag: Tag) -> bool:
    """True if `tag` contains any descendant element that is block-level."""
    return any(d.name in _BLOCK_LEVEL_TAGS for d in tag.find_all(True))



def _bs_preformatted_to_html(tag: Tag) -> HTMLText:
    """Serialise the contents of a preformatted tag (e.g. `<pre>`) verbatim:
    whitespace/newlines are preserved exactly, and content is not re-indented."""
    parts: list[HTMLText] = []

    for child in tag.children:
        match child:
            case NavigableString():
                parts.append(_bs_encode_text(str(child)))

            case Tag():
                attrs = _bs_attrs_to_str(child)

                if child.name in _SELF_CLOSING_TAGS:
                    parts.append(f'<{child.name}{attrs}/>')
                else:
                    inner = _bs_preformatted_to_html(child)
                    parts.append(f'<{child.name}{attrs}>{inner}</{child.name}>')

            case _:  # pragma: no cover
                raise TypeError(f'Unexpected BeautifulSoup node type in preformatted content: {type(child).__name__}')

    return ''.join(parts)



def _bs_attrs_to_str(tag: Tag) -> str:
    if not tag.attrs: return ''

    def attr_value(v: Any) -> Any:
        return ' '.join(v) if isinstance(v, list) else v # type: ignore[reportUnknownArgumentType]

    attrs = ' '.join(
        f'{k}="{attr_value(v)}"'
        for k, v in tag.attrs.items()
    )

    return ' ' + attrs



def _bs_tag_to_line(tag: Tag, is_outermost: bool = True) -> HTMLText:
    """Serialise an inline tag's contents onto a single line.

    Runs of whitespace are collapsed to a single space, but whether whitespace
    exists at all between two nodes is preserved: `(<a>x</a>)` must not become
    `( <a>x</a> )`. Only the outermost tag's leading/trailing whitespace is
    dropped, since that is the whitespace the surrounding indentation replaces.
    """

    parts: list[HTMLText] = []

    def add_part(part: HTMLText) -> None:
        parts.append(part)

    for child in tag.children:
        match child:
            case NavigableString():
                # Normalize runs of whitespace to single space, but preserve non-breaking spaces (\u00a0)
                add_part(_bs_encode_text(re.sub('[ \t\n\r\f\v]+', ' ', child)))

            case Tag():
                attrs = _bs_attrs_to_str(child)

                if child.name in _SELF_CLOSING_TAGS:
                    add_part(f'<{child.name}{attrs}/>')

                else:
                    inner = _bs_tag_to_line(child, is_outermost=False)
                    add_part(f'<{child.name}{attrs}>{inner}</{child.name}>')

            case _:  # pragma: no cover
                raise TypeError(f'Unexpected BeautifulSoup node type in inline content: {type(child).__name__}')

    result = ''.join(parts)

    return result.strip(' \t\n\r\f\v') if is_outermost else result
