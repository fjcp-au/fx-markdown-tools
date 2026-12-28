"""
Convert plain HTML into Markdown.

Operates on ordinary HTML fragments only.
"""

from __future__ import annotations

__all__ = ['html_text_to_markdown']

import html
import re

from lxml       import html as lxml_html
from lxml.etree import _Element

from ..datatypes import HTMLText, ImageRef, MarkdownText



_PANEL_EMOJI = {
    'info':    'ℹ️',
    'note':    '📝',
    'warning': '⚠️',
    'tip':     '💡',
}

# Tags whose surrounding whitespace is significant (word gaps). Whitespace
# between block-level elements is just pretty-printing and is discarded.
_INLINE_TAGS = {
    'a', 'abbr', 'b', 'bdi', 'bdo', 'br', 'cite', 'code', 'data', 'del',
    'dfn', 'em', 'i', 'img', 'input', 'ins', 'kbd', 'mark', 'q', 's',
    'samp', 'small', 'span', 'strike', 'strong', 'sub', 'sup', 'time', 'u', 'var',
}



def html_text_to_markdown(html_text: HTMLText) -> tuple[MarkdownText, list[ImageRef]]:
    """
    Convert an HTML fragment to Markdown, returning the Markdown plus every
    image source (`<img src>`) encountered, in first-seen order.
    """

    if not html_text.strip():
        return '', []

    parser = lxml_html.HTMLParser(no_network=True)
    root   = lxml_html.fragment_fromstring(html_text, create_parent='div', parser=parser)

    image_refs: list[ImageRef] = []
    markdown = _element_to_markdown(root, image_refs)

    return _clean_whitespace(markdown), image_refs



def _element_to_markdown(elem: _Element, image_refs: list[ImageRef]) -> str:  # pylint: disable=too-many-return-statements,too-many-branches
    tag = _tag(elem)

    match tag:
        case 'div':
            return _convert_div(elem, image_refs)

        case 'p':
            content = _children(elem, image_refs).strip()
            return f'{content}\n\n' if content else ''

        case 'br':
            return '  \n'

        case 'h1' | 'h2' | 'h3' | 'h4' | 'h5' | 'h6':
            content = _children(elem, image_refs).strip()
            return f'{"#" * int(tag[1])} {content}\n\n' if content else ''

        case 'strong' | 'b':
            content = _children(elem, image_refs)
            return f'**{content}**' if content.strip() else content

        case 'em' | 'i':
            content = _children(elem, image_refs)
            return f'*{content}*' if content.strip() else content

        case 'u':
            content = _children(elem, image_refs)
            return f'_{content}_' if content.strip() else content

        case 's' | 'strike' | 'del':
            content = _children(elem, image_refs)
            return f'~~{content}~~' if content.strip() else content

        case 'code':
            content = _raw_text(elem)
            return f'`{content}`' if content.strip() else content

        case 'pre':
            return _convert_pre(elem)

        case 'a':
            return _convert_link(elem, image_refs)

        case 'ul':
            return _convert_list(elem, image_refs, ordered=False)

        case 'ol':
            return _convert_list(elem, image_refs, ordered=True)

        case 'li':
            return _children(elem, image_refs).strip()

        case 'table':
            return _convert_table(elem, image_refs)

        case 'blockquote':
            content = _children(elem, image_refs).strip()
            quoted  = '\n'.join(f'> {line}' for line in content.split('\n'))
            return f'{quoted}\n\n'

        case 'hr':
            return '---\n\n'

        case 'span':
            return _children(elem, image_refs)

        case 'img':
            return _convert_img(elem, image_refs)

        case 'input':
            return _convert_input(elem)

        case _:
            return _children(elem, image_refs)



def _children(elem: _Element, image_refs: list[ImageRef]) -> str:
    nodes: list[tuple[str, object]] = []

    if elem.text:
        nodes.append(('text', elem.text))

    for child in elem:
        if not _tag(child):
            continue  # comments / processing instructions
        nodes.append(('elem', child))
        if child.tail:
            nodes.append(('text', child.tail))

    parts: list[str] = []
    for i, (kind, value) in enumerate(nodes):
        if kind == 'elem':
            parts.append(_element_to_markdown(value, image_refs))  # type: ignore[arg-type]
            continue

        collapsed = _collapse_ws(value)  # type: ignore[arg-type]
        if collapsed.strip():
            parts.append(_escape_markdown(collapsed))
        elif _between_inline(nodes, i):
            parts.append(' ')

    return ''.join(parts)



def _between_inline(nodes: list[tuple[str, object]], i: int) -> bool:
    prev_inline = i > 0                and nodes[i - 1][0] == 'elem' and _is_inline(nodes[i - 1][1])  # type: ignore[arg-type]
    next_inline = i < len(nodes) - 1  and nodes[i + 1][0] == 'elem' and _is_inline(nodes[i + 1][1])  # type: ignore[arg-type]
    return prev_inline and next_inline



def _is_inline(elem: _Element) -> bool:
    return _tag(elem) in _INLINE_TAGS



def _convert_div(elem: _Element, image_refs: list[ImageRef]) -> str:
    classes = (elem.get('class') or '').split()
    if 'admonition' not in classes:
        return _children(elem, image_refs)

    types = [c for c in classes if c != 'admonition']
    emoji = _PANEL_EMOJI.get(types[0].lower(), '') if types else ''

    body = _children(elem, image_refs).strip()
    if emoji:
        body = f'{emoji} {body}'

    quoted = '\n'.join(f'> {line}' for line in body.split('\n'))
    return f'{quoted}\n\n'



def _convert_pre(elem: _Element) -> str:
    code     = elem.find('code')
    language = ''

    if code is not None:
        if match := re.match(r'language-(\S+)', code.get('class') or ''):
            language = match.group(1)
        content = _raw_text(code)
    else:
        content = _raw_text(elem)

    return f'```{language}\n{content}\n```\n\n'



def _convert_link(elem: _Element, image_refs: list[ImageRef]) -> str:
    href    = elem.get('href')
    content = _children(elem, image_refs).strip()

    if content:
        return f'[{content}]({href})' if href else content

    # Empty link text: keep genuine destinations, drop bare in-page anchors.
    if href and not href.startswith('#'):
        return f'[]({href})'

    return ''



def _convert_img(elem: _Element, image_refs: list[ImageRef]) -> str:
    src = elem.get('src', '')
    alt = elem.get('alt', '')
    if not src:
        return ''

    image_refs.append(src)
    return f'![{alt}]({src})'



def _convert_input(elem: _Element) -> str:
    if elem.get('type') != 'checkbox':
        return ''
    return '[x] ' if elem.get('checked') is not None else '[ ] '



def _convert_list(elem: _Element, image_refs: list[ImageRef], *, ordered: bool) -> str:
    lines:   list[str] = []
    counter            = 1

    for child in elem:
        if _tag(child) != 'li':
            continue
        marker = f'{counter}.' if ordered else '-'
        counter += 1
        lines.append(_render_list_item(child, image_refs, marker))

    return '\n'.join(lines) + '\n\n'



def _render_list_item(li: _Element, image_refs: list[ImageRef], marker: str) -> str:
    """
    Render a single `<li>`: its inline content becomes the item label, while
    block-level children (nested lists, paragraphs) are placed on their own
    lines, indented four spaces so they nest under the item.
    """

    label_parts: list[str] = []
    blocks:      list[str] = []

    if li.text and li.text.strip():
        label_parts.append(_escape_markdown(_collapse_ws(li.text)))

    for child in li:
        if not _tag(child):
            continue
        if _is_inline(child):
            label_parts.append(_element_to_markdown(child, image_refs))
            if child.tail and child.tail.strip():
                label_parts.append(_escape_markdown(_collapse_ws(child.tail)))
        elif block := _element_to_markdown(child, image_refs).strip():
            blocks.append(block)

    label = ''.join(label_parts).strip()
    out   = f'{marker} {label}' if label else marker

    for block in blocks:
        out += '\n' + '\n'.join(f'    {line}' for line in block.split('\n'))

    return out



def _convert_table(elem: _Element, image_refs: list[ImageRef]) -> str:
    rows:       list[list[str]] = []
    has_header                  = False

    for section_tag, tr in _direct_table_rows(elem):
        if section_tag == 'thead':
            has_header = True

        cells = [
            _children(cell, image_refs).strip().replace('\n', '<br>')
            for cell in tr
            if _tag(cell) in ('th', 'td')
        ]
        if cells:
            rows.append(cells)

    if not rows:
        return ''

    col_count = max(len(row) for row in rows)
    for row in rows:
        row.extend([''] * (col_count - len(row)))

    if has_header:
        header, data_rows = rows[0], rows[1:]
    else:
        header, data_rows = [''] * col_count, rows

    lines = [
        '| ' + ' | '.join(header)             + ' |',
        '| ' + ' | '.join(['---'] * col_count) + ' |',
    ]
    lines.extend('| ' + ' | '.join(row) + ' |' for row in data_rows)

    return '\n'.join(lines) + '\n\n'



def _direct_table_rows(table: _Element) -> list[tuple[str, _Element]]:
    out: list[tuple[str, _Element]] = []

    for child in table:
        ctag = _tag(child)
        if ctag == 'tr':
            out.append(('', child))
        elif ctag in ('thead', 'tbody', 'tfoot'):
            out.extend((ctag, tr) for tr in child if _tag(tr) == 'tr')

    return out



def _escape_markdown(text: str) -> str:
    text = html.unescape(text)

    for ch in ('\\', '`', '*', '[', ']'):
        text = text.replace(ch, '\\' + ch)

    # Escape underscores, except intraword ones (e.g. `fx_markdown`), which
    # CommonMark never treats as emphasis markers anyway.
    text = re.sub(r'(?<!\w)_|_(?!\w)', r'\\_', text)

    text = text.replace('<', '&lt;')

    text = re.sub(r'(^|\n)(\s*)(#)',          r'\1\2\\\3',   text)
    text = re.sub(r'(^|\n)(\s*)(>)',          r'\1\2\\\3',   text)
    text = re.sub(r'(^|\n)(\s*)(-)(\s)',      r'\1\2\\\3\4', text)
    text = re.sub(r'(^|\n)(\s*)(\d+)(\.)(\s)', r'\1\2\3\\\4\5', text)

    return text



def _raw_text(elem: _Element) -> str:
    return html.unescape(''.join(str(t) for t in elem.itertext()))



def _collapse_ws(text: str) -> str:
    """
    Collapse every run of whitespace to a single space, matching HTML's own
    treatment of insignificant whitespace outside preformatted content.
    """

    return re.sub(r'\s+', ' ', text)



def _clean_whitespace(text: str) -> str:
    """
    Collapse runs of blank lines outside fenced code blocks (whose internal
    blank lines and trailing spaces are significant).
    """

    segments = re.split(r'(```[^\n]*\n.*?\n```)', text, flags=re.DOTALL)
    cleaned:  list[str] = []
    for i, segment in enumerate(segments):
        if i % 2 == 1:
            cleaned.append(segment)
            continue
        segment = '\n'.join(line.rstrip() for line in segment.split('\n'))
        segment = re.sub(r'\n{3,}', '\n\n', segment)
        cleaned.append(segment)

    return ''.join(cleaned).strip()



def _tag(elem: _Element) -> str:
    return elem.tag if isinstance(elem.tag, str) else ''
