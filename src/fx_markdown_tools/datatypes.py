"""
Semantic type aliases
"""

from __future__ import annotations

__all__ = ['MarkdownText', 'Metadata', 'HTMLText', 'PageTitle', 'ClassName', 'ImageRef']

from typing import Any



type MarkdownText    = str
type Metadata        = dict[str, Any]

type HTMLText        = str
type PageTitle       = str
type ClassName       = str
type ImageRef        = str
