"""Links, images and link reference definitions.

LinkMixin holds the InlineParser methods that handle ``[``, ``![`` and
``]``, link destinations, titles and labels, the bracket stack and the
parsing of reference definitions.
"""
from __future__ import absolute_import, unicode_literals, division

import re

from commonmark.common import normalize_uri, unescape_string
from commonmark.node import Node
from commonmark.normalize_reference import normalize_reference
from commonmark.inlines.helpers import _move_nodes_between, text
from commonmark.inlines.patterns import (
    reEscapable, reLinkDestinationBraces, reLinkLabel, reLinkTitle,
    reSpaceAtEndOfLine, reWhitespaceChar)


def _normalize_destination(raw):
    """Unescape and percent-encode a link destination."""
    return normalize_uri(unescape_string(raw))


class LinkMixin(object):
    """InlineParser methods for links, images and references."""

    def parseLinkTitle(self):
        """
        Attempt to parse link title (sans quotes), returning the string
        or None if no match.
        """
        title = self.match(reLinkTitle)
        if title is None:
            return None
        else:
            # chop off quotes from title and unescape:
            return unescape_string(title[1:-1])

    def parseLinkDestination(self):
        """
        Attempt to parse link destination, returning the string or
        None if no match.

        Two forms are accepted: ``<...>`` (may contain spaces) and a bare
        destination (no spaces, balanced parentheses).
        """
        res = self.match(reLinkDestinationBraces)
        if res is not None:
            # chop off surrounding <..>:
            return _normalize_destination(res[1:-1])
        if self.peek() == '<':
            # an unclosed '<' cannot start a bare destination
            return None
        return self._parse_bare_destination()

    def _parse_bare_destination(self):
        """Destination without angle brackets.

        It ends at whitespace, at the end of the subject or at a ``)``
        that closes no ``(`` opened inside it. Backslash escapes are kept
        for ``unescape_string``. An empty destination is only valid when
        followed directly by ``)``, as in ``[link]()``.
        """
        savepos = self.pos
        depth = 0
        c = self.peek()
        while c is not None:
            depth = self._advance_in_bare_destination(c, depth)
            if depth is None:
                break
            c = self.peek()

        if self.pos == savepos and c != ')':
            return None
        return _normalize_destination(self.subject[savepos:self.pos])

    def _advance_in_bare_destination(self, c, depth):
        """Consume one unit (char or escape) of a bare destination.

        Returns the new parenthesis depth, or None when the destination
        ends at ``c`` (which is then left unconsumed).
        """
        if c == '\\' and reEscapable.search(
                self.subject[self.pos + 1:self.pos + 2]):
            self.pos += 2
            return depth
        if c == '(':
            self.pos += 1
            return depth + 1
        if c == ')':
            if depth < 1:
                return None
            self.pos += 1
            return depth - 1
        if reWhitespaceChar.search(c):
            return None
        self.pos += 1
        return depth

    def parseLinkLabel(self):
        """
        Attempt to parse a link label, returning number of
        characters parsed.
        """
        # Note: our regex will allow something of form [..\];
        # we disallow it here rather than using lookahead in the regex:
        m = self.match(reLinkLabel)
        if m is None or len(m) > 1001:
            return 0
        else:
            return len(m)

    def parseOpenBracket(self, block):
        """
        Add open bracket to delimiter stack and add a text node to
        block's children.
        """
        startpos = self.pos
        self.pos += 1

        node = text('[')
        block.append_child(node)

        # Add entry to stack for this opener
        self.addBracket(node, startpos, False)
        return True

    def parseBang(self, block):
        """
        If next character is [, and ! delimiter to delimiter stack and
        add a text node to block's children. Otherwise just add a text
        node.
        """
        startpos = self.pos
        self.pos += 1
        if self.peek() == '[':
            self.pos += 1

            node = text('![')
            block.append_child(node)

            # Add entry to stack for this openeer
            self.addBracket(node, startpos + 1, True)
        else:
            block.append_child(text('!'))

        return True

    def parseCloseBracket(self, block):
        """
        Try to match close bracket against an opening in the delimiter
        stack. Add either a link or image, or a plain [ character,
        to block's children. If there is a matching delimiter,
        remove it from the delimiter stack.
        """
        self.pos += 1
        startpos = self.pos

        # get last [ or ![
        opener = self.brackets
        if opener is None:
            return self._literal_close_bracket(block)
        if not opener.get('active'):
            self.removeBracket()
            return self._literal_close_bracket(block)

        target = self._parse_inline_link()
        if target is None:
            target = self._parse_reference_link(opener, startpos)
        if target is None:
            self.removeBracket()
            self.pos = startpos
            return self._literal_close_bracket(block)

        destination, title = target
        self._build_link(block, opener, destination, title)
        return True

    @staticmethod
    def _literal_close_bracket(block):
        """No link here: keep the ``]`` as plain text."""
        block.append_child(text(']'))
        return True

    def _parse_inline_link(self):
        """Inline link: ``(destination "title")`` right after the ``]``.

        Returns ``(destination, title)`` or None.
        """
        if self.peek() != '(':
            return None
        savepos = self.pos
        self.pos += 1
        self.spnl()
        dest = self.parseLinkDestination()
        if dest is None:
            self.pos = savepos
            return None

        self.spnl()
        title = None
        # a title must be separated from the destination by whitespace
        if re.search(reWhitespaceChar, self.subject[self.pos - 1]):
            title = self.parseLinkTitle()
        self.spnl()
        if self.peek() == ')':
            self.pos += 1
            return dest, title
        # NOTE: unlike commonmark.js, the position is not rewound here.
        # Behaviour kept as in the original port; see card 09 notes.
        return None

    def _parse_reference_link(self, opener, startpos):
        """Full, collapsed or shortcut reference link (``[text][label]``,
        ``[label][]`` or ``[label]``).

        Returns ``(destination, title)`` from the reference map or None.
        """
        beforelabel = self.pos
        n = self.parseLinkLabel()
        reflabel = None
        if n > 2:
            # full reference: [text][label]
            reflabel = self.subject[beforelabel:beforelabel + n]
        elif not opener.get('bracket_after'):
            # collapsed/shortcut: the first label is the reference.
            # NOTE: addBracket stores this flag as 'bracketAfter', so this
            # key is never present; kept as in the original port.
            reflabel = self.subject[opener.get('index'):startpos]
        if n == 0:
            # shortcut reference link: rewind before spaces we skipped
            self.pos = startpos

        if not reflabel:
            return None
        link = self.refmap.get(normalize_reference(reflabel))
        if not link:
            return None
        return link['destination'], link['title']

    def _build_link(self, block, opener, destination, title):
        """Create the link/image node, wrapping everything that follows
        the opening bracket, and update both stacks."""
        is_image = opener.get('image')
        node = Node('image' if is_image else 'link', None)
        node.destination = destination
        node.title = title or ''
        _move_nodes_between(opener.get('node'), None, node)
        block.append_child(node)

        self.processEmphasis(opener.get('previousDelimiter'))
        self.removeBracket()
        opener.get('node').unlink()

        # processEmphasis already removed the later delimiters. For a link,
        # earlier link openers are deactivated too: no links inside links.
        if not is_image:
            self._deactivate_link_openers()

    def _deactivate_link_openers(self):
        opener = self.brackets
        while opener is not None:
            if not opener.get('image'):
                opener['active'] = False
            opener = opener.get('previous')

    def addBracket(self, node, index, image):
        if self.brackets is not None:
            self.brackets['bracketAfter'] = True

        self.brackets = {
            'node': node,
            'previous': self.brackets,
            'previousDelimiter': self.delimiters,
            'index': index,
            'image': image,
            'active': True,
        }

    def removeBracket(self):
        self.brackets = self.brackets.get('previous')

    def parseReference(self, s, refmap):
        """Attempt to parse a link reference, modifying refmap."""
        self.subject = s
        self.pos = 0
        startpos = self.pos

        # label:
        match_chars = self.parseLinkLabel()
        if match_chars == 0 or match_chars == 2:
            return 0
        else:
            rawlabel = self.subject[:match_chars]

        # colon:
        if (self.peek() == ':'):
            self.pos += 1
        else:
            self.pos = startpos
            return 0

        # link url
        self.spnl()

        dest = self.parseLinkDestination()
        if dest is None:
            self.pos = startpos
            return 0

        beforetitle = self.pos
        self.spnl()
        title = None
        if self.pos != beforetitle:
            title = self.parseLinkTitle()
        if title is None:
            title = ''
            # rewind before spaces
            self.pos = beforetitle

        # make sure we're at line end:
        at_line_end = True
        if self.match(reSpaceAtEndOfLine) is None:
            if title == '':
                at_line_end = False
            else:
                # the potential title we found is not at the line end,
                # but it could still be a legal link reference if we
                # discard the title
                title == ''
                # rewind before spaces
                self.pos = beforetitle
                # and instead check if the link URL is at the line end
                at_line_end = self.match(reSpaceAtEndOfLine) is not None

        if not at_line_end:
            self.pos = startpos
            return 0

        normlabel = normalize_reference(rawlabel)
        if normlabel == '':
            # label must contain non-whitespace characters
            self.pos = startpos
            return 0

        if not refmap.get(normlabel):
            refmap[normlabel] = {
                'destination': dest,
                'title': title
            }
        return (self.pos - startpos)
