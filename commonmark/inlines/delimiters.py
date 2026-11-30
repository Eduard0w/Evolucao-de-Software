"""Emphasis, strong emphasis and smart quotes: the delimiter stack.

DelimiterMixin holds the InlineParser methods that scan delimiter runs
(``*``, ``_``, quotes), keep the delimiter stack and resolve it into
emph/strong nodes (the "process emphasis" procedure of the spec).
"""
from __future__ import absolute_import, unicode_literals, division

from commonmark.node import Node
from commonmark.inlines.helpers import _move_nodes_between, text
from commonmark.inlines.patterns import rePunctuation, reUnicodeWhitespaceChar


# Helpers used by InlineParser.scanDelims to classify delimiter runs.

QUOTE_CHARS = ("'", '"')


def _is_whitespace(c):
    """Unicode whitespace, as defined by the CommonMark spec.

    In Python 3 ``\\s`` already includes the no-break space (U+00A0), so
    the extra check that existed for Python 2 is no longer needed.
    """
    return reUnicodeWhitespaceChar.search(c) is not None


def _is_punctuation(c):
    """ASCII or Unicode punctuation, as defined by the CommonMark spec."""
    return rePunctuation.search(c) is not None


def _flanking(before, after):
    """Return ``(left_flanking, right_flanking)`` for a delimiter run
    surrounded by the characters ``before`` and ``after``.

    A run is left-flanking when it is not followed by whitespace and,
    if it is followed by punctuation, it is preceded by whitespace or
    punctuation. Right-flanking is the mirror image.
    """
    left = not _is_whitespace(after) and (
        not _is_punctuation(after) or
        _is_whitespace(before) or _is_punctuation(before))
    right = not _is_whitespace(before) and (
        not _is_punctuation(before) or
        _is_whitespace(after) or _is_punctuation(after))
    return left, right


def _open_close_rules(c, left_flanking, right_flanking, before, after):
    """Return ``(can_open, can_close)`` for the delimiter character ``c``.

    * ``*``: opens if left-flanking, closes if right-flanking.
    * ``_``: same, but intraword runs (both flankings) can only open
      after punctuation and only close before punctuation.
    * quotes (smart punctuation): open only when not right-flanking.
    """
    if c == '_':
        can_open = left_flanking and (
            not right_flanking or _is_punctuation(before))
        can_close = right_flanking and (
            not left_flanking or _is_punctuation(after))
        return can_open, can_close
    if c in QUOTE_CHARS:
        return left_flanking and not right_flanking, right_flanking
    return left_flanking, right_flanking


# Helpers used by InlineParser.processEmphasis.

EMPHASIS_CHARS = ('*', '_')
DELIMITER_CHARS = EMPHASIS_CHARS + QUOTE_CHARS
# (opening, closing) typographic quotes for smart punctuation
SMART_QUOTES = {
    "'": ('\u2018', '\u2019'),
    '"': ('\u201C', '\u201D'),
}


def _is_odd_match(opener, closer):
    """CommonMark "rule of three".

    If one of the delimiters can both open and close emphasis, the sum of
    the lengths of the two runs must not be a multiple of 3, unless both
    lengths are multiples of 3. Example: in ``*foo**bar*`` the ``**`` does
    not close the first ``*``.
    """
    can_be_both = closer.get('can_open') or opener.get('can_close')
    return bool(can_be_both) and \
        closer['origdelims'] % 3 != 0 and \
        (opener['origdelims'] + closer['origdelims']) % 3 == 0


def _drop_last_chars(node, count):
    """Remove the last ``count`` characters of a text node."""
    node.literal = node.literal[:len(node.literal) - count]


def _apply_smart_quote(opener, closer):
    """Replace straight quotes by typographic ones; returns next closer."""
    opening, closing = SMART_QUOTES[closer['cc']]
    closer['node'].literal = closing
    if opener is not None:
        opener['node'].literal = opening
    return closer['next']


class DelimiterMixin(object):
    """InlineParser methods for the delimiter stack."""

    def scanDelims(self, c):
        """
        Scan a sequence of characters == c, and return information about
        the number of delimiters and whether they are positioned such that
        they can open and/or close emphasis or strong emphasis.  A utility
        function for strong/emph parsing.

        The scan does not move ``self.pos``.
        """
        numdelims = self._count_delims(c)
        if numdelims == 0:
            return None

        before = self._char_at(self.pos - 1)
        after = self._char_at(self.pos + numdelims)
        left_flanking, right_flanking = _flanking(before, after)
        can_open, can_close = _open_close_rules(
            c, left_flanking, right_flanking, before, after)

        return {
            'numdelims': numdelims,
            'can_open': can_open,
            'can_close': can_close,
        }

    def _count_delims(self, c):
        """Count how many consecutive ``c`` start at ``self.pos``.

        Quotes are always handled one at a time.
        """
        if c in QUOTE_CHARS:
            return 1
        end = self.pos
        while end < len(self.subject) and self.subject[end] == c:
            end += 1
        return end - self.pos

    def _char_at(self, index):
        """Character at ``index``; outside the subject counts as a newline,
        as the CommonMark spec requires for the start and end of a line."""
        if 0 <= index < len(self.subject):
            return self.subject[index]
        return '\n'

    def handleDelim(self, cc, block):
        """Handle a delimiter marker for emphasis or a quote."""
        res = self.scanDelims(cc)
        if not res:
            return False
        numdelims = res.get('numdelims')
        startpos = self.pos

        self.pos += numdelims
        if cc == "'":
            contents = '\u2019'
        elif cc == '"':
            contents = '\u201C'
        else:
            contents = self.subject[startpos:self.pos]
        node = text(contents)
        block.append_child(node)

        # Add entry to stack for this opener
        self.delimiters = {
            'cc': cc,
            'numdelims': numdelims,
            'origdelims': numdelims,
            'node': node,
            'previous': self.delimiters,
            'next': None,
            'can_open': res.get('can_open'),
            'can_close': res.get('can_close'),
        }
        if self.delimiters['previous'] is not None:
            self.delimiters['previous']['next'] = self.delimiters
        return True

    def removeDelimiter(self, delim):
        if delim.get('previous') is not None:
            delim['previous']['next'] = delim.get('next')
        if delim.get('next') is None:
            # Top of stack
            self.delimiters = delim.get('previous')
        else:
            delim['next']['previous'] = delim.get('previous')

    @staticmethod
    def removeDelimitersBetween(bottom, top):
        if bottom.get('next') != top:
            bottom['next'] = top
            top['previous'] = bottom

    def processEmphasis(self, stack_bottom):
        """Resolve the delimiter stack into emph/strong nodes and smart
        quotes, following the "process emphasis" procedure of the
        CommonMark spec.

        Closers are visited from bottom to top. For each closer the
        nearest compatible opener is searched; when found, the inline
        nodes between them become children of a new emphasis node.
        """
        openers_bottom = dict.fromkeys(DELIMITER_CHARS, stack_bottom)
        # Kept across closers on purpose: when no opener is examined for a
        # closer, the value from the previous closer is reused, exactly as in
        # the reference implementation (commonmark.js).
        odd_match = False

        closer = self._first_delimiter_above(stack_bottom)
        while closer is not None:
            if not closer.get('can_close'):
                closer = closer.get('next')
                continue

            opener, odd_match = self._find_opener(
                closer, stack_bottom, openers_bottom, odd_match)
            old_closer = closer

            if closer.get('cc') in EMPHASIS_CHARS:
                closer = self._apply_emphasis(opener, closer)
            else:
                closer = _apply_smart_quote(opener, closer)

            if opener is None and not odd_match:
                self._lower_openers_bottom(openers_bottom, old_closer)

        self._clear_delimiters(stack_bottom)

    def _first_delimiter_above(self, stack_bottom):
        """First delimiter on the stack whose previous is ``stack_bottom``."""
        delim = self.delimiters
        while delim is not None and delim.get('previous') != stack_bottom:
            delim = delim.get('previous')
        return delim

    @staticmethod
    def _find_opener(closer, stack_bottom, openers_bottom, odd_match):
        """Walk down from ``closer`` looking for a matching opener.

        Returns ``(opener, odd_match)``; ``opener`` is None when no match
        exists. ``odd_match`` is the "rule of three" result for the last
        opener examined (or the value received, if none was examined).
        """
        closercc = closer.get('cc')
        opener = closer.get('previous')
        while (opener is not None and opener != stack_bottom and
               opener != openers_bottom[closercc]):
            odd_match = _is_odd_match(opener, closer)
            if opener.get('cc') == closercc and \
               opener.get('can_open') and not odd_match:
                return opener, odd_match
            opener = opener.get('previous')
        return None, odd_match

    def _apply_emphasis(self, opener, closer):
        """Turn a matched ``*``/``_`` pair into an emph or strong node.

        Returns the next closer to visit. If ``closer`` still has unused
        delimiters (e.g. ``***``), it is returned to be processed again.
        """
        if opener is None:
            return closer.get('next')

        use_delims = 2 if (closer['numdelims'] >= 2 and
                           opener['numdelims'] >= 2) else 1
        opener_inl = opener.get('node')
        closer_inl = closer.get('node')

        # Remove used delimiters from stack elts and inlines
        opener['numdelims'] -= use_delims
        closer['numdelims'] -= use_delims
        _drop_last_chars(opener_inl, use_delims)
        _drop_last_chars(closer_inl, use_delims)

        emph = Node('emph' if use_delims == 1 else 'strong', None)
        _move_nodes_between(opener_inl, closer_inl, emph)
        opener_inl.insert_after(emph)

        # Delimiters between opener and closer can no longer match anything
        self.removeDelimitersBetween(opener, closer)

        if opener['numdelims'] == 0:
            opener_inl.unlink()
            self.removeDelimiter(opener)

        if closer['numdelims'] == 0:
            closer_inl.unlink()
            next_closer = closer['next']
            self.removeDelimiter(closer)
            return next_closer
        return closer

    def _lower_openers_bottom(self, openers_bottom, closer):
        """No opener exists for ``closer``: future searches for its
        character can stop here. A closer that cannot open is discarded.

        This is not done for an odd match, because a ``**`` that does not
        match an earlier ``*`` might still become an opener.
        """
        openers_bottom[closer['cc']] = closer['previous']
        if not closer['can_open']:
            self.removeDelimiter(closer)

    def _clear_delimiters(self, stack_bottom):
        """Remove every delimiter above ``stack_bottom``."""
        while self.delimiters is not None and \
                self.delimiters != stack_bottom:
            self.removeDelimiter(self.delimiters)
