from __future__ import annotations

__all__ = ['markdown_text_to_html_body']

import re

from pathlib      import PurePosixPath
from typing       import Any, TypeGuard
from urllib.parse import urlsplit, urlunsplit

from bs4                          import BeautifulSoup, Tag
from bs4.element                  import PageElement
from markdown_it                  import MarkdownIt
from mdit_py_plugins.admon        import admon_plugin
from mdit_py_plugins.anchors      import anchors_plugin
from mdit_py_plugins.attrs        import attrs_plugin, attrs_block_plugin
from mdit_py_plugins.front_matter import front_matter_plugin

from ..datatypes import MarkdownText, HTMLText, ClassName
from ..options   import MARKDOWN_SUFFIXES



_TOC_MARKER = '{{TOC}}'



def _is_tag(element: Any) -> TypeGuard[Tag]:
    """Type guard for BeautifulSoup Tag elements."""
    return isinstance(element, Tag)



def markdown_text_to_html_body(md_text: MarkdownText, do_rewrite_md_links: bool = True) -> HTMLText:
    mdit = (
        MarkdownIt('commonmark', {'typographer': True, 'html': True})
            .enable(['table', 'strikethrough', 'smartquotes', 'replacements'])
            .use(admon_plugin)
            .use(anchors_plugin, max_level=6, slug_func=_slugify, permalink=False)
            .use(attrs_plugin)
            .use(attrs_block_plugin)
            .use(front_matter_plugin)
    )

    html_text = mdit.render(md_text)

    soup = BeautifulSoup(html_text, 'html.parser')

    _mark_title_h1              (soup)
    _wrap_h1_sections           (soup)
    _insert_toc                 (soup)
    _add_table_column_classes   (soup)

    if do_rewrite_md_links:
        _rewrite_md_links       (soup)

    return soup.decode()



def _slugify(text: str) -> str:
    s = text.strip().lower()
    s = re.sub(r'\s+',        '-', s)
    s = re.sub(r'[^a-z0-9_-]', '', s)
    s = re.sub(r'-+',         '-', s).strip('-')
    return s



# ---------------------------------------------------------------------------
# Title-H1 marking: the first <h1> in the document corresponds to the page
# title (cf. `get_page_title`). Mark it with a `title` CSS class so downstream
# tools can identify and (e.g.) strip it before publishing — Confluence
# already shows the page title as a heading, so re-emitting it as an H1 in
# the body would duplicate it.
# ---------------------------------------------------------------------------

def _mark_title_h1(soup: BeautifulSoup) -> None:
    if (h1 := soup.find('h1')) and _is_tag(h1):
        _add_class(h1, 'title')



# ---------------------------------------------------------------------------
# Section wrapping: wrap each <h1> and its following siblings (up to the next
# <h1>) in a <section> element, and copy the h1's `id` attribute onto the section's `class` attribute.
#
# TODO: Consider doing this for all heading levels, not just h1.
# ---------------------------------------------------------------------------

def _wrap_h1_sections(soup: BeautifulSoup) -> None:
    children = list(soup.children)

    new_children:    list[PageElement] = []
    current_section: Tag | None        = None

    for child in children:
        if _is_tag(child) and child.name == 'h1':
            current_section = soup.new_tag('section')

            if section_id := child.get('id'):
                current_section['class'] = section_id

            new_children.append(current_section)
            current_section.append(child.extract())

        elif current_section is not None:
            current_section.append(child.extract())

        else:
            new_children.append(child)

    soup.clear()
    for child in new_children:
        soup.append(child)



# ---------------------------------------------------------------------------
# TOC: replace the placeholder paragraph with a `<div class="toc">` containing
# a nested `<ul>` of headings. The first heading is omitted (matching the old
# behaviour, which assumed the document starts with a single h1 title).
# ---------------------------------------------------------------------------

def _insert_toc(soup: BeautifulSoup) -> None:
    placeholder = _find_toc_placeholder(soup)
    if placeholder is None: return

    headings = [
        h for h in soup.find_all(re.compile(r'^h[1-6]$')) if _is_tag(h)
    ]
    if not headings:
        placeholder.decompose()
        return

    headings = headings[1:] # Drop the first heading (document title)

    toc_div = soup.new_tag('div', attrs={'class': 'toc'})
    toc_ul  = soup.new_tag('ul')
    toc_div.append(toc_ul)

    stack: list[tuple[int, Tag]] = [(0, toc_ul)] # (level, <ul>)

    for h in headings:
        level = int(h.name[1])

        while len(stack) > 1 and stack[-1][0] >= level:
            stack.pop()

        parent_ul = stack[-1][1]

        li       = soup.new_tag('li')
        a        = soup.new_tag('a', href = f'#{h.get("id", "")}')
        a.string = h.get_text()
        li.append(a)
        parent_ul.append(li)

        sub_ul = soup.new_tag('ul')
        li.append(sub_ul)
        stack.append((level, sub_ul))

    # Remove empty <ul>s left over from the stack
    for ul in toc_div.find_all('ul'):
        if _is_tag(ul) and not ul.contents:
            ul.decompose()

    placeholder.replace_with(toc_div)



def _find_toc_placeholder(soup: BeautifulSoup) -> Tag | None:
    """
    Find the element whose text content is exactly the `{{TOC}}` marker.
    The marker survives `preprocessor` (no frontmatter `TOC` key) and
    markdown-it (curly braces aren't markdown syntax), so it ends up as the
    text of a `<p>` (or similar) in the rendered HTML.
    """

    for el in soup.find_all(True):
        if _is_tag(el) and el.get_text(strip=True) == _TOC_MARKER:
            return el

    return None


# ---------------------------------------------------------------------------
# Markdown links: a link to a sibling Markdown document (`[text](other.md)`)
# would be dead in the generated page, since what gets published alongside it
# is `other.html`. Rewrite the suffix of relative links to Markdown files.
# Absolute URLs, protocol-relative URLs and bare fragments are left alone.
# ---------------------------------------------------------------------------

def _rewrite_md_links(soup: BeautifulSoup) -> None:
    for a in soup.find_all('a'):
        if not _is_tag(a): continue

        href = a.get('href')
        if not isinstance(href, str): continue

        rewritten = _rewrite_md_href(href)
        if rewritten is not None:
            a['href'] = rewritten



def _rewrite_md_href(href: str) -> str | None:
    """
    Return `href` with its Markdown suffix swapped for `.html`, or None if it
    isn't a relative link to a Markdown file.
    """

    scheme, netloc, path, query, fragment = urlsplit(href)

    if scheme or netloc: return None # Absolute or protocol-relative
    if not path:         return None # Bare fragment and/or query

    suffix = PurePosixPath(path).suffix
    if suffix.lower() not in MARKDOWN_SUFFIXES:
        return None

    path = path[:-len(suffix)] + '.html'

    return urlunsplit(('', '', path, query, fragment))



# ---------------------------------------------------------------------------
# Table column classes: add a class to each <th> derived from its text, and
# the same class to each <td> in that column.
# ---------------------------------------------------------------------------

def _add_table_column_classes(soup: BeautifulSoup) -> None:
    for table in soup.find_all('table'):
        if not _is_tag(table): continue
        _process_table(table)



def _process_table(table: Tag) -> None:
    thead = table.find('thead')
    if not _is_tag(thead): return

    thead_row = thead.find('tr')
    if not _is_tag(thead_row): return

    classes: list[ClassName] = []
    for c, th in enumerate(thead_row.find_all('th')):
        if not _is_tag(th): continue
        class_ = _make_table_class_name(th.get_text(), c)
        _add_class(th, class_)
        classes.append(class_)

    tbody = table.find('tbody')
    if not _is_tag(tbody): return

    for row in tbody.find_all('tr'):
        if not _is_tag(row): continue
        for c, td in enumerate(row.find_all('td')):
            if not _is_tag(td): continue
            if c < len(classes):
                _add_class(td, classes[c])



def _make_table_class_name(text: str, col_idx: int) -> ClassName:
    return _slugify(text) if text else f'col-{col_idx + 1}'



def _add_class(elem: Tag, class_: ClassName) -> None:
    existing = elem.get('class')
    classes: list[str]
    if existing is None:
        classes = []
    elif isinstance(existing, str):
        classes = existing.split()
    else:
        classes = list(existing)
    classes.append(class_)
    elem['class'] = ' '.join(classes)
