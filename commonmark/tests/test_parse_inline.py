# -*- coding: utf-8 -*-
"""Testes de InlineParser.parseInline e parseLinkDestination (card 10).

parseInline: cada caractere especial da tabela de despacho
(INLINE_HANDLERS) e o caminho padrão para texto comum.
parseLinkDestination: destinos entre <...>, destinos comuns, escapes e
parênteses balanceados/desbalanceados.

Executar a partir da raiz do projeto:
    python -m unittest commonmark.tests.test_parse_inline -v
"""
import unittest

import commonmark
from commonmark.blocks import Parser
from commonmark.inlines import InlineParser
from commonmark.render.html import HtmlRenderer


def html(markdown, smart=False):
    if not smart:
        return commonmark.commonmark(markdown)
    return HtmlRenderer().render(
        Parser(options={'smart': True}).parse(markdown))


class TestTabelaDeDespacho(unittest.TestCase):

    def test_todo_handler_existe(self):
        parser = InlineParser()
        for char, name in InlineParser.INLINE_HANDLERS.items():
            self.assertTrue(callable(getattr(parser, name, None)),
                            'handler ausente para %r: %s' % (char, name))

    def test_caracteres_especiais_cobertos(self):
        esperados = set('\n\\`*_\'"[!]<&')
        self.assertEqual(set(InlineParser.INLINE_HANDLERS), esperados)


class TestCaracteresEspeciais(unittest.TestCase):

    def test_texto_comum(self):
        self.assertEqual(html('hello world'), '<p>hello world</p>\n')

    def test_quebra_de_linha_suave(self):
        self.assertEqual(html('foo\nbar'), '<p>foo\nbar</p>\n')

    def test_quebra_de_linha_forcada(self):
        self.assertEqual(html('foo  \nbar'), '<p>foo<br />\nbar</p>\n')

    def test_barra_invertida_escapa(self):
        self.assertEqual(html('\\*not emphasized*'),
                         '<p>*not emphasized*</p>\n')

    def test_crase_codigo(self):
        self.assertEqual(html('`code`'), '<p><code>code</code></p>\n')

    def test_asterisco(self):
        self.assertEqual(html('*a*'), '<p><em>a</em></p>\n')

    def test_sublinhado(self):
        self.assertEqual(html('_a_'), '<p><em>a</em></p>\n')

    def test_aspas_sem_smart_ficam_literais(self):
        self.assertEqual(html("'foo'"), "<p>'foo'</p>\n")
        self.assertEqual(html('"foo"'), '<p>&quot;foo&quot;</p>\n')

    def test_aspas_com_smart(self):
        self.assertEqual(html("'foo'", smart=True),
                         '<p>‘foo’</p>\n')

    def test_exclamacao_sem_colchete_e_texto(self):
        self.assertEqual(html('!foo'), '<p>!foo</p>\n')

    def test_imagem(self):
        self.assertEqual(html('![a](b.png)'),
                         '<p><img src="b.png" alt="a" /></p>\n')

    def test_menor_que_autolink(self):
        self.assertEqual(html('<http://a.b>'),
                         '<p><a href="http://a.b">http://a.b</a></p>\n')

    def test_menor_que_html_inline(self):
        self.assertEqual(html('a <span>b</span>'),
                         '<p>a <span>b</span></p>\n')

    def test_menor_que_literal(self):
        self.assertEqual(html('a < b'), '<p>a &lt; b</p>\n')

    def test_entidade(self):
        self.assertEqual(html('&copy;'), '<p>©</p>\n')

    def test_e_comercial_sem_entidade(self):
        self.assertEqual(html('&foo'), '<p>&amp;foo</p>\n')


def destination(subject):
    """Roda parseLinkDestination no início de ``subject``."""
    parser = InlineParser()
    parser.subject = subject
    parser.pos = 0
    return parser.parseLinkDestination(), parser.pos


class TestDestinoDireto(unittest.TestCase):

    def test_destino_comum_para_no_espaco(self):
        self.assertEqual(destination('foo bar'), ('foo', 3))

    def test_destino_comum_com_parenteses_balanceados(self):
        self.assertEqual(destination('a(b)c)'), ('a(b)c', 5))

    def test_destino_vazio_antes_de_fecha_parentese(self):
        self.assertEqual(destination(')'), ('', 0))

    def test_espaco_no_inicio_nao_e_destino(self):
        self.assertEqual(destination(' x'), (None, 0))

    def test_texto_vazio_nao_e_destino(self):
        self.assertEqual(destination(''), (None, 0))

    def test_destino_angular_aceita_espaco(self):
        self.assertEqual(destination('<a b>rest'), ('a%20b', 5))

    def test_angular_sem_fechar_nao_e_destino(self):
        self.assertEqual(destination('<a b'), (None, 0))

    def test_barra_invertida_escapa_parentese(self):
        self.assertEqual(destination('a\\)b'), ('a)b', 4))


class TestDestinoNoHtml(unittest.TestCase):

    def test_angular_com_parentese_dentro(self):
        self.assertEqual(html('[a](<b)c>)'),
                         '<p><a href="b)c">a</a></p>\n')

    def test_angular_sem_fechar_nao_vira_link(self):
        self.assertEqual(html('[a](<b)c)'), '<p>[a](&lt;b)c)</p>\n')

    def test_parenteses_balanceados(self):
        self.assertEqual(html('[link](foo(and(bar)))'),
                         '<p><a href="foo(and(bar))">link</a></p>\n')

    def test_parenteses_desbalanceados(self):
        self.assertEqual(html('[link](foo(and(bar))'),
                         '<p>[link](foo(and(bar))</p>\n')

    def test_parenteses_escapados(self):
        self.assertEqual(html('[link](foo\\(and\\(bar\\))'),
                         '<p><a href="foo(and(bar)">link</a></p>\n')

    def test_escape_de_outros_caracteres(self):
        self.assertEqual(html('[link](foo\\)\\:)'),
                         '<p><a href="foo):">link</a></p>\n')


if __name__ == '__main__':
    unittest.main()
