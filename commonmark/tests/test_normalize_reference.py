# -*- coding: utf-8 -*-
from __future__ import unicode_literals

import pytest

from commonmark.normalize_reference import (
    XLAT, _parse_table, normalize_reference)


def test_parse_table_valid():
    result = _parse_table('1t:p:-w')
    assert len(result) == 26
    assert result[65] == 'a'
    assert result[66] == 'b'
    assert result[90] == 'z'

    multi = _parse_table('1t:p:-w;37:-kn;1:2:60:2,37')
    assert isinstance(multi, dict)
    assert len(multi) > 26


def test_parse_table_empty():
    with pytest.raises(ValueError):
        _parse_table('')


@pytest.mark.parametrize('malformed', [
    'invalid_base36_$$',
    '1t',
    '1t:1:2:3:4',
    '1t:-1:1',
    '1t:0:1:0',
    '1t:0:0',
    '1:0:1;1:0:1',
])
def test_parse_table_malformed(malformed):
    with pytest.raises((ValueError, AssertionError)):
        _parse_table(malformed)


def test_normalize_reference_repeated_and_special_chars():
    assert normalize_reference('[Foo   Bar]') == \
        normalize_reference('[foo bar]')
    assert normalize_reference('[\t\n  FOO\r\nBAR  ]') == 'foo bar'
    assert normalize_reference('[Straße]') == 'strasse'
    assert normalize_reference('[A & B | *C*]') == 'a & b | *c*'
    assert normalize_reference('[&amp; &#39; "test"]') == '&amp; &#39; "test"'
    assert len(XLAT) > 0

def test_commonmark_reference_definitions_and_duplicates():
    import commonmark

    markdown = (
        "[FOO   BAR]: /url-um \"Título 1\"\n"
        "[foo\n  bar]: /url-dois \"Título 2\"\n\n"
        "Referência repetida: [Foo Bar].\n\n"
        "Acento e entidade: [Café &amp; Churros].\n\n"
        "[café &amp; churros]: /cafe\n\n"
        "Sem correspondência: [Nao Existe].\n"
    )

    html = commonmark.commonmark(markdown, format="html")

    assert 'href="/url-um"' in html
    assert 'href="/url-dois"' not in html
    assert 'href="/cafe"' in html
    assert "[Nao Existe]" in html
