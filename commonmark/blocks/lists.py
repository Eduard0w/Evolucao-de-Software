import re
from commonmark.blocks.utils import (
    is_space_or_tab, peek, reBulletListMarker, reOrderedListMarker, reNonSpace
)
def _parse_bullet_marker(rest):
    match = re.search(reBulletListMarker, rest)
    if match is None:
        return None, None
    return match, {
        'type': 'bullet',
        'bullet_char': match.group()[0],
    }


def _parse_ordered_marker(rest, container_t):
    match = re.search(reOrderedListMarker, rest)
    if match is None or (container_t == 'paragraph' and
                         match.group(1) != '1'):
        return None, None
    return match, {
        'type': 'ordered',
        'start': int(match.group(1)),
        'delimiter': match.group(2),
    }


def _has_space_after_marker(parser, marker_len):
    nextc = peek(parser.current_line, parser.next_nonspace + marker_len)
    return nextc is None or is_space_or_tab(nextc)


def _has_content_after_marker(parser, marker_len):
    return bool(re.search(
        reNonSpace,
        parser.current_line[parser.next_nonspace + marker_len:]))


def _is_padding_space(parser, spaces_start_col):
    return (
        parser.column - spaces_start_col < 5 and
        is_space_or_tab(peek(parser.current_line, parser.offset))
    )


def _use_default_padding(spaces_after_marker, blank_item):
    return spaces_after_marker >= 5 or spaces_after_marker < 1 or blank_item


def _calculate_padding(parser, marker_len, data):
    parser.advance_next_nonspace()
    parser.advance_offset(marker_len, True)
    spaces_start_col = parser.column
    spaces_start_offset = parser.offset

    parser.advance_offset(1, True)
    while _is_padding_space(parser, spaces_start_col):
        parser.advance_offset(1, True)

    blank_item = peek(parser.current_line, parser.offset) is None
    spaces_after_marker = parser.column - spaces_start_col
    if _use_default_padding(spaces_after_marker, blank_item):
        data['padding'] = marker_len + 1
        parser.column = spaces_start_col
        parser.offset = spaces_start_offset
        if is_space_or_tab(peek(parser.current_line, parser.offset)):
            parser.advance_offset(1, True)
    else:
        data['padding'] = marker_len + spaces_after_marker


def parse_list_marker(parser, container):
    """ Parse a list marker and return data on the marker (type,
    start, delimiter, bullet character, padding) or None."""
    if parser.indent >= 4:
        return None

    rest = parser.current_line[parser.next_nonspace:]
    match, marker_data = _parse_bullet_marker(rest)
    if match is None:
        match, marker_data = _parse_ordered_marker(rest, container.t)
    if match is None:
        return None

    marker_len = len(match.group())
    if not _has_space_after_marker(parser, marker_len):
        return None
    if container.t == 'paragraph' and \
       not _has_content_after_marker(parser, marker_len):
        return None

    data = {
        'type': marker_data['type'],
        'tight': True,  # lists are tight by default
        'bullet_char': marker_data.get('bullet_char'),
        'start': marker_data.get('start'),
        'delimiter': marker_data.get('delimiter'),
        'padding': None,
        'marker_offset': parser.indent,
    }
    _calculate_padding(parser, marker_len, data)

    return data



def lists_match(list_data, item_data):
    """
    Returns True if the two list items are of the same type,
    with the same delimiter and bullet character.  This is used
    in agglomerating list items into lists.
    """
    return list_data.get('type') == item_data.get('type') and \
        list_data.get('delimiter') == item_data.get('delimiter') and \
        list_data.get('bullet_char') == item_data.get('bullet_char')
