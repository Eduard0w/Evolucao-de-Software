"""Small helpers shared by the inline parsing modules."""
from __future__ import absolute_import, unicode_literals, division

import sys

from commonmark.node import Node

if sys.version_info >= (3, 0):
    if sys.version_info >= (3, 4):
        import html
        HTMLunescape = html.unescape
    else:
        from .entitytrans import _unescape
        HTMLunescape = _unescape
else:
    from commonmark import entitytrans
    HTMLunescape = entitytrans._unescape


def text(s):
    node = Node('text', None)
    node.literal = s
    return node


def smart_dashes(chars):
    en_count = 0
    em_count = 0
    if len(chars) % 3 == 0:
        # If divisible by 3, use all em dashes
        em_count = len(chars) // 3
    elif len(chars) % 2 == 0:
        # If divisble by 2, use all en dashes
        en_count = len(chars) // 2
    elif len(chars) % 3 == 2:
        # if 2 extra dashes, use en dashfor last 2;
        # em dashes for rest
        en_count = 1
        em_count = (len(chars) - 2) // 3
    else:
        # Use en dashes for last 4 hyphens; em dashes for rest
        en_count = 2
        em_count = (len(chars) - 4) // 3
    return ('\u2014' * em_count) + ('\u2013' * en_count)


def _move_nodes_between(first, last, parent):
    """Move the siblings strictly between ``first`` and ``last`` into
    ``parent``, keeping their order. With ``last=None``, every sibling
    after ``first`` is moved."""
    node = first.nxt
    while node and node != last:
        following = node.nxt
        node.unlink()
        parent.append_child(node)
        node = following
