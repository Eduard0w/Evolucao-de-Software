"""Inline parser package.

Formerly the single module ``commonmark/inlines.py``. The public interface
is unchanged: ``from commonmark.inlines import InlineParser`` (and every
other name that module defined) keeps working.

* ``parser.py``: InlineParser, cursor helpers and the dispatch table
* ``delimiters.py``: emphasis/strong and smart quotes (delimiter stack)
* ``links.py``: links, images, bracket stack and reference definitions
* ``patterns.py``: regular expressions
* ``helpers.py``: small shared helpers
"""
from __future__ import absolute_import, unicode_literals

from commonmark.inlines.parser import (
    InlineParser,
)
from commonmark.inlines.helpers import (
    HTMLunescape,
    text,
    smart_dashes,
)
from commonmark.inlines.patterns import (
    ESCAPED_CHAR,
    rePunctuation,
    reLinkTitle,
    reLinkDestinationBraces,
    reEscapable,
    reEntityHere,
    reTicks,
    reTicksHere,
    reEllipses,
    reDash,
    reEmailAutolink,
    reAutolink,
    reSpnl,
    reWhitespaceChar,
    reWhitespace,
    reUnicodeWhitespaceChar,
    reFinalSpace,
    reInitialSpace,
    reSpaceAtEndOfLine,
    reLinkLabel,
    reMain,
)
from commonmark.inlines.delimiters import (
    QUOTE_CHARS,
    EMPHASIS_CHARS,
    DELIMITER_CHARS,
    SMART_QUOTES,
)

# Private helper imported by commonmark/tests/test_process_emphasis.py
# from the old single-module layout.
from commonmark.inlines.delimiters import _is_odd_match  # noqa: F401

__all__ = [
    'HTMLunescape',
    'ESCAPED_CHAR',
    'rePunctuation',
    'reLinkTitle',
    'reLinkDestinationBraces',
    'reEscapable',
    'reEntityHere',
    'reTicks',
    'reTicksHere',
    'reEllipses',
    'reDash',
    'reEmailAutolink',
    'reAutolink',
    'reSpnl',
    'reWhitespaceChar',
    'reWhitespace',
    'reUnicodeWhitespaceChar',
    'reFinalSpace',
    'reInitialSpace',
    'reSpaceAtEndOfLine',
    'reLinkLabel',
    'reMain',
    'text',
    'smart_dashes',
    'QUOTE_CHARS',
    'EMPHASIS_CHARS',
    'DELIMITER_CHARS',
    'SMART_QUOTES',
    'InlineParser',
]
