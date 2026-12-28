# type: ignore

from __future__ import annotations

import pytest

from fx_markdown_tools.preprocessor import _convert_emoji_shortcodes, Preprocessor
from fx_markdown_tools.options      import PreprocessOptions


def _pp_opts(**overrides: object) -> PreprocessOptions:
    """Build a PreprocessOptions with all flags off; override as needed."""
    defaults: dict = dict(
        md_file                     = None,
        mdpp_file                   = None,
        variables_file              = None,
        do_expand_references        = False,
        do_strip_frontmatter        = False,
        do_strip_comments           = False,
        do_strip_horizontal_rules   = False,
        do_collapse_blank_lines     = False,
        do_convert_emoji_shortcodes = False,
    )
    defaults.update(overrides)
    return PreprocessOptions(**defaults)



class TestConvertEmojiShortcodes:

    def test_known_shortcode(self) -> None:
        assert _convert_emoji_shortcodes(':rocket:') == '🚀'

    def test_github_alias(self) -> None:
        assert _convert_emoji_shortcodes(':white_check_mark:') == '✅'

    def test_attaches_variation_selector_where_needed(self) -> None:
        assert _convert_emoji_shortcodes(':warning:') == '⚠\uFE0F'

    def test_custom_alias_tick(self) -> None:
        assert _convert_emoji_shortcodes(':tick:') == '✔\uFE0F'

    def test_custom_alias_cross(self) -> None:
        assert _convert_emoji_shortcodes(':cross:') == '❌'

    def test_unknown_shortcode_left_intact(self) -> None:
        assert _convert_emoji_shortcodes(':not_a_real_emoji:') == ':not_a_real_emoji:'

    def test_multiple_shortcodes_in_text(self) -> None:
        result = _convert_emoji_shortcodes('hello :rocket: world :tick: end')
        assert result == 'hello 🚀 world ✔\uFE0F end'

    def test_text_without_shortcodes_unchanged(self) -> None:
        assert _convert_emoji_shortcodes('plain text :: with colons') == 'plain text :: with colons'



class TestPreprocessMarkdownTextEmojiToggle:

    @pytest.fixture
    def text(self) -> str:
        return ':rocket: :tick:'

    def test_disabled_by_default(self, text: str) -> None:
        result, _ = Preprocessor(_pp_opts()).process_markdown_text(text)
        assert result == text

    def test_enabled(self, text: str) -> None:
        result, _ = Preprocessor(_pp_opts(do_convert_emoji_shortcodes=True)).process_markdown_text(text)
        assert result == '🚀 ✔\uFE0F'
