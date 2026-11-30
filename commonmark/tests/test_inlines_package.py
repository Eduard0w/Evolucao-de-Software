# -*- coding: utf-8 -*-
"""Testes da modularização de commonmark/inlines (card 11).

Garantem que transformar o módulo único ``commonmark/inlines.py`` no
pacote ``commonmark/inlines/`` preservou a interface pública: os mesmos
nomes importáveis, os mesmos métodos em InlineParser e nenhuma
dependência circular entre os novos módulos.

Executar a partir da raiz do projeto:
    python -m unittest commonmark.tests.test_inlines_package -v
"""
import importlib
import subprocess
import sys
import unittest

import commonmark
import commonmark.inlines as inlines
from commonmark.inlines.delimiters import DelimiterMixin
from commonmark.inlines.links import LinkMixin
from commonmark.inlines.parser import InlineParser as ParserFromModule

SUBMODULES = ['patterns', 'helpers', 'delimiters', 'links', 'parser']

# Todos os métodos e atributos que InlineParser tinha no módulo antigo.
OLD_METHODS = [
    '__init__', '_advance_in_bare_destination', '_apply_emphasis',
    '_build_link', '_char_at', '_clear_delimiters', '_count_delims',
    '_deactivate_link_openers', '_find_opener', '_first_delimiter_above',
    '_literal_close_bracket', '_lower_openers_bottom',
    '_parse_bare_destination', '_parse_emphasis_delim', '_parse_inline_link',
    '_parse_less_than', '_parse_reference_link', '_parse_smart_quote',
    'addBracket', 'handleDelim', 'match', 'parseAutolink', 'parseBackslash',
    'parseBackticks', 'parseBang', 'parseCloseBracket', 'parseEntity',
    'parseHtmlTag', 'parseInline', 'parseInlines', 'parseLinkDestination',
    'parseLinkLabel', 'parseLinkTitle', 'parseNewline', 'parseOpenBracket',
    'parseReference', 'parseString', 'peek', 'processEmphasis',
    'removeBracket', 'removeDelimiter', 'removeDelimitersBetween',
    'scanDelims', 'spnl', 'INLINE_HANDLERS', 'parse',
]


class TestInterfacePublica(unittest.TestCase):

    def test_import_antigo_continua_funcionando(self):
        from commonmark.inlines import InlineParser  # noqa: F401

    def test_inline_parser_e_o_mesmo_objeto(self):
        self.assertIs(inlines.InlineParser, ParserFromModule)

    def test_nomes_publicos_do_modulo_antigo(self):
        for name in ['InlineParser', 'text', 'smart_dashes', 'HTMLunescape',
                     'ESCAPED_CHAR', 'reMain', 'reLinkLabel',
                     'reLinkDestinationBraces', 'reWhitespaceChar']:
            self.assertTrue(hasattr(inlines, name), name)

    def test_all_lista_apenas_nomes_existentes(self):
        for name in inlines.__all__:
            self.assertTrue(hasattr(inlines, name), name)

    def test_helper_privado_usado_pelos_testes(self):
        from commonmark.inlines import _is_odd_match  # noqa: F401


class TestInlineParser(unittest.TestCase):

    def test_herda_dos_mixins(self):
        self.assertTrue(issubclass(inlines.InlineParser, DelimiterMixin))
        self.assertTrue(issubclass(inlines.InlineParser, LinkMixin))

    def test_todos_os_metodos_antigos_existem(self):
        for name in OLD_METHODS:
            self.assertTrue(hasattr(inlines.InlineParser, name), name)

    def test_mixins_nao_redefinem_o_mesmo_metodo(self):
        def proprios(cls):
            # ignora atributos internos do Python (__module__, __doc__...)
            return {n for n in vars(cls)
                    if not (n.startswith('__') and n.endswith('__'))}
        self.assertEqual(proprios(DelimiterMixin) & proprios(LinkMixin),
                         set())

    def test_parse_continua_sendo_alias(self):
        self.assertIs(inlines.InlineParser.parse,
                      inlines.InlineParser.parseInlines)


class TestImportacaoLimpa(unittest.TestCase):
    """Cada submódulo importado sozinho, num processo novo: detecta
    dependências circulares que um import já em cache esconderia."""

    def test_cada_submodulo_importa_sozinho(self):
        for sub in SUBMODULES:
            name = 'commonmark.inlines.' + sub
            result = subprocess.run(
                [sys.executable, '-c', 'import ' + name],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0,
                             name + ':\n' + result.stderr)

    def test_submodulos_importaveis_neste_processo(self):
        for sub in SUBMODULES:
            importlib.import_module('commonmark.inlines.' + sub)


class TestFuncionamento(unittest.TestCase):

    def test_documento_com_todos_os_tipos_inline(self):
        md = ('*em* **strong** `code` [link](/u "t") ![img](i.png) '
              '<http://a.b> &copy; \\* fim')
        self.assertEqual(
            commonmark.commonmark(md),
            '<p><em>em</em> <strong>strong</strong> <code>code</code> '
            '<a href="/u" title="t">link</a> <img src="i.png" alt="img" /> '
            '<a href="http://a.b">http://a.b</a> © * fim</p>\n')

    def test_referencia_definida_no_documento(self):
        self.assertEqual(commonmark.commonmark('[foo]\n\n[foo]: /url'),
                         '<p><a href="/url">foo</a></p>\n')


if __name__ == '__main__':
    unittest.main()
