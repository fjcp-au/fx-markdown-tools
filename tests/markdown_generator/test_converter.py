# mypy: ignore-errors
# pylint: skip-file
"""
Tests for markdown_generator/converter.py: plain HTML -> Markdown conversion.
"""
from __future__ import annotations

from fx_markdown_tools.markdown_generator.converter import html_text_to_markdown


def md(html: str) -> str:
    markdown, _ = html_text_to_markdown(html)
    return markdown


def test_empty_input_returns_empty() -> None:
    assert html_text_to_markdown('') == ('', [])
    assert html_text_to_markdown('   \n\t  ') == ('', [])


def test_simple_paragraph() -> None:
    assert md('<p>Hello, world!</p>') == 'Hello, world!'


def test_multiple_paragraphs_spacing() -> None:
    result = md('<p>First</p><p>Second</p>')
    assert result == 'First\n\nSecond'


def test_heading_levels() -> None:
    for level in range(1, 7):
        result = md(f'<h{level}>Heading {level}</h{level}>')
        assert f'{"#" * level} Heading {level}' == result


def test_empty_heading_produces_nothing() -> None:
    assert md('<h1></h1>') == ''


def test_bold_text() -> None:
    assert md('<p><strong>bold</strong></p>') == '**bold**'
    assert md('<p><b>bold</b></p>') == '**bold**'


def test_empty_bold_returns_content_unwrapped() -> None:
    assert md('<strong>   </strong>') == ''


def test_italic_text() -> None:
    assert md('<p><em>italic</em></p>') == '*italic*'
    assert md('<p><i>italic</i></p>') == '*italic*'


def test_underline() -> None:
    assert md('<p><u>underlined</u></p>') == '_underlined_'


def test_strikethrough() -> None:
    assert md('<p><s>deleted</s></p>')      == '~~deleted~~'
    assert md('<p><strike>deleted</strike>') == '~~deleted~~'
    assert md('<p><del>deleted</del></p>')  == '~~deleted~~'


def test_code_inline() -> None:
    assert md('<p><code>code</code></p>') == '`code`'


def test_empty_code_returns_empty_content() -> None:
    assert md('<code></code>') == ''


def test_line_break() -> None:
    # Trailing spaces from the `<br>` hard-break are trimmed by the final
    # whitespace cleanup pass, leaving a plain line break.
    result = md('<p>Line 1<br/>Line 2</p>')
    assert result == 'Line 1\nLine 2'


def test_nested_formatting() -> None:
    assert md('<p><strong><em>bold and italic</em></strong></p>') == '**_bold and italic_**'.replace('_', '*')


def test_link_with_text() -> None:
    assert md('<p><a href="https://example.com">Example</a></p>') == '[Example](https://example.com)'


def test_link_without_href_returns_bare_text() -> None:
    assert md('<a>bare text</a>') == 'bare text'


def test_empty_link_with_real_href_kept() -> None:
    assert md('<a href="https://example.com"></a>') == '[](https://example.com)'


def test_empty_link_with_anchor_href_dropped() -> None:
    assert md('<a href="#section"></a>') == ''


def test_empty_link_without_href_dropped() -> None:
    assert md('<a></a>') == ''


def test_image_with_alt() -> None:
    markdown, image_refs = html_text_to_markdown('<img src="pic.png" alt="A pic">')
    assert markdown == '![A pic](pic.png)'
    assert image_refs == ['pic.png']


def test_image_without_src_returns_empty() -> None:
    markdown, image_refs = html_text_to_markdown('<img alt="no src">')
    assert markdown == ''
    assert image_refs == []


def test_checkbox_checked() -> None:
    assert md('<input type="checkbox" checked>') == '[x]'


def test_checkbox_unchecked() -> None:
    assert md('<input type="checkbox">') == '[ ]'


def test_non_checkbox_input_is_dropped() -> None:
    assert md('<p>x<input type="text"></p>') == 'x'


def test_unordered_list() -> None:
    result = md('<ul><li>Item 1</li><li>Item 2</li></ul>')
    assert result == '- Item 1\n- Item 2'


def test_ordered_list() -> None:
    result = md('<ol><li>First</li><li>Second</li></ol>')
    assert result == '1. First\n2. Second'


def test_nested_list() -> None:
    result = md('''
    <ul>
        <li>Top
            <ul>
                <li>Nested</li>
            </ul>
        </li>
    </ul>
    ''')
    assert '- Top' in result
    assert '    - Nested' in result


def test_stray_li_outside_list() -> None:
    assert 'stray' in md('<li>stray</li>')


def test_non_li_child_in_list_is_skipped() -> None:
    result = md('<ul><span>skip</span><li>keep</li></ul>')
    assert result == '- keep'


def test_list_item_with_block_child_and_tail_text() -> None:
    result = md('<ul><li>Label<em>x</em> tail<p>Block</p></li></ul>')
    assert '- Label*x* tail' in result
    assert '    Block' in result


def test_list_item_skips_comment_child() -> None:
    result = md('<ul><li>Item<!-- comment --></li></ul>')
    assert result == '- Item'


def test_blockquote() -> None:
    assert md('<blockquote><p>Quote text</p></blockquote>') == '> Quote text'


def test_multiline_blockquote() -> None:
    result = md('<blockquote><p>Line one</p><p>Line two</p></blockquote>')
    assert result == '> Line one\n>\n> Line two'


def test_horizontal_rule() -> None:
    assert md('<hr/>') == '---'


def test_span_passthrough() -> None:
    assert md('<p><span style="color: red;">Red text</span></p>') == 'Red text'


def test_div_passthrough() -> None:
    assert md('<div><p>Content in div</p></div>') == 'Content in div'


def test_pre_without_code_child() -> None:
    assert md('<pre>raw text</pre>') == '```\nraw text\n```'


def test_pre_with_language_from_code_class() -> None:
    assert md('<pre><code class="language-python">print(1)</code></pre>') == '```python\nprint(1)\n```'


def test_preformatted_code_block_without_language() -> None:
    assert md('<pre><code>code block</code></pre>') == '```\ncode block\n```'


def test_table_with_header() -> None:
    result = md('''
    <table>
        <thead>
            <tr><th>Header 1</th><th>Header 2</th></tr>
        </thead>
        <tbody>
            <tr><td>Cell 1</td><td>Cell 2</td></tr>
        </tbody>
    </table>
    ''')
    assert '| Header 1 | Header 2 |' in result
    assert '| --- | --- |'           in result
    assert '| Cell 1 | Cell 2 |'     in result


def test_table_without_thead() -> None:
    result = md('<table><tr><td>A</td><td>B</td></tr></table>')
    assert '|  |  |' in result
    assert '| A | B |' in result


def test_table_with_uneven_rows_padded() -> None:
    result = md('<table><tr><td>A</td><td>B</td></tr><tr><td>C</td></tr></table>')
    assert '| C |  |' in result


def test_table_cell_with_newline_becomes_br() -> None:
    result = md('<table><tr><td><p>one</p><p>two</p></td></tr></table>')
    assert '<br>' in result


def test_empty_table_returns_empty() -> None:
    assert md('<table></table>') == ''


def test_admonition_div_with_known_type_uses_emoji() -> None:
    result = md('<div class="admonition warning"><p>Careful</p></div>')
    assert result == '> ⚠️ Careful'


def test_admonition_div_with_unknown_type_has_no_emoji() -> None:
    result = md('<div class="admonition mystery"><p>Body</p></div>')
    assert result == '> Body'


def test_admonition_div_with_no_type_has_no_emoji() -> None:
    result = md('<div class="admonition"><p>Body</p></div>')
    assert result == '> Body'


def test_html_comment_is_skipped() -> None:
    assert md('<p>a</p><!-- ignore me --><p>b</p>') == 'a\n\nb'


def test_preserves_text_content_in_unknown_elements() -> None:
    assert md('<unknown-element>Some text</unknown-element>') == 'Some text'


def test_empty_elements_handled() -> None:
    assert md('<p></p>') == ''


def test_escapes_markdown_special_characters() -> None:
    result = md('<p>a*b_c`d[e]f\\g</p>')
    assert result == r'a\*b_c\`d\[e\]f\\g' # intraword underscore is not escaped


def test_intraword_underscore_not_escaped() -> None:
    assert md('<p>fx_markdown-tools</p>') == 'fx_markdown-tools'


def test_boundary_underscore_escaped() -> None:
    assert md('<p>_italic_ and word_ and _word</p>') == r'\_italic\_ and word\_ and \_word'


def test_escapes_leading_hash_greater_dash_and_ordinal() -> None:
    assert md('<p># not a heading</p>')    == r'\# not a heading'
    assert md('<p>&gt; not a quote</p>')   == r'\> not a quote'
    assert md('<p>- not a list</p>')       == r'\- not a list'
    assert md('<p>1. not a list</p>')      == r'1\. not a list'


def test_whitespace_preserved_between_inline_elements() -> None:
    result = md('<p><em>a</em> <strong>b</strong></p>')
    assert result == '*a* **b**'


def test_html_entities_are_unescaped_then_reescaped() -> None:
    assert md('<p>&amp;</p>') == '&'


def test_malformed_html_recovers_via_parser() -> None:
    assert 'Unclosed paragraph' in md('<p>Unclosed paragraph')
