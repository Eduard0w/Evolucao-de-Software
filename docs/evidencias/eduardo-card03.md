# Evidências de Refatoração — Eduardo
**Frente 1:** Processamento e Modularização de Blocos Markdown
**Card 03:** Modularizar `commonmark/blocks.py` em um pacote `commonmark/blocks/`

> Evidência específica do Card 03. O registro conjunto dos cards permanece em [`eduardo.md`](eduardo.md).

---

## 1. Contexto e Motivação
Após os Cards 01 e 02, o arquivo `commonmark/blocks.py` ainda concentrava **976 linhas** com responsabilidades distintas no mesmo módulo:

1. Constantes e expressões regulares de reconhecimento de blocos.
2. Funções utilitárias de leitura de linha (`peek`, `is_blank`, `is_space_or_tab`, `ends_with_blank_line`).
3. Identificação de marcadores de lista (`parse_list_marker` e auxiliares).
4. Definição dos tipos de bloco (`Document`, `List`, `BlockQuote`, `Item`, `Heading`, `ThematicBreak`, `CodeBlock`, `HtmlBlock`, `Paragraph`).
5. Funções de início de bloco (`BlockStarts`).
6. O `Parser` em si, que orquestra o processamento linha a linha.

O objetivo foi aplicar a técnica de **Mover Função / Extrair Módulo**, separando cada responsabilidade em um arquivo próprio dentro de um pacote. O comportamento do parser e a API pública (`from commonmark.blocks import Parser`) foram preservados.

---

## 2. Nova estrutura

```
commonmark/
├── blocks.py            ← removido
└── blocks/
    ├── __init__.py      API pública: Parser, parse_list_marker
    ├── utils.py         constantes, regex e funções utilitárias
    ├── lists.py         parse_list_marker, lists_match e auxiliares
    ├── block_types.py   Block e seus subtipos (continue_/finalize/can_contain)
    ├── starts.py        BlockStarts (detecção de início de blocos)
    └── parser.py        Parser e registro Parser.blocks
```

| Arquivo | Linhas | Responsabilidade |
| :--- | :---: | :--- |
| `__init__.py` | 4 | Reexporta `Parser` e `parse_list_marker`, mantendo os imports existentes |
| `utils.py` | 75 | `CODE_INDENT`, `reHtmlBlockOpen/Close`, demais regex, `is_blank`, `is_space_or_tab`, `peek`, `ends_with_blank_line` |
| `lists.py` | 114 | `parse_list_marker`, `lists_match` e as funções auxiliares extraídas no Card 02 |
| `block_types.py` | 257 | Classe base `Block` e os 9 tipos de bloco |
| `starts.py` | 178 | `BlockStarts` com os 8 métodos de início de bloco |
| `parser.py` | 365 | `Parser` e o mapeamento `Parser.blocks` (via `CAMEL_RE`) |

### Dependências entre módulos (sem ciclos)

```
utils  ←  lists  ←  starts  ←  parser
  ↑                              │
  └──────  block_types  ←────────┘
```

- `utils` depende apenas de `commonmark.common`.
- `lists` depende de `utils`.
- `block_types` depende de `utils` e `commonmark.common`.
- `starts` depende de `utils`, `lists` e `commonmark.node`.
- `parser` depende de `utils`, `starts`, `block_types`, `commonmark.inlines` e `commonmark.node`.

---

## 3. Código: Antes vs. Depois

### Antes (`commonmark/blocks.py` — módulo único, 976 linhas)
```python
# commonmark/blocks.py
import re
from commonmark import common
from commonmark.common import unescape_string
from commonmark.inlines import InlineParser
from commonmark.node import Node

CODE_INDENT = 4
reHtmlBlockOpen = [ ... ]
# ... demais regex ...

def is_blank(s): ...
def peek(ln, pos): ...
def ends_with_blank_line(block): ...

def parse_list_marker(parser, container): ...
def lists_match(list_data, item_data): ...

class Block(object): ...
class Document(Block): ...
# ... demais tipos de bloco ...

class BlockStarts(object): ...

class Parser(object): ...

CAMEL_RE = re.compile("(.)([A-Z](?:[a-z]+|(?<=[a-z0-9].)))")
Parser.blocks = dict(
    (CAMEL_RE.sub(r'\1_\2', cls.__name__).lower(), cls)
    for cls in Block.__subclasses__())
```

### Depois (pacote `commonmark/blocks/`)
```python
# commonmark/blocks/__init__.py
from commonmark.blocks.parser import Parser
from commonmark.blocks.lists import parse_list_marker

__all__ = ["Parser", "parse_list_marker"]
```

```python
# commonmark/blocks/parser.py
import re
from commonmark.inlines import InlineParser
from commonmark.node import Node
from commonmark.blocks.utils import (
    CODE_INDENT, reMaybeSpecial, reHtmlBlockClose, reLineEnding
)
from commonmark.blocks.starts import BlockStarts
from commonmark.blocks.block_types import Block

class Parser(object):
    ...

CAMEL_RE = re.compile("(.)([A-Z](?:[a-z]+|(?<=[a-z0-9].)))")
Parser.blocks = dict(
    (CAMEL_RE.sub(r'\1_\2', cls.__name__).lower(), cls)
    for cls in Block.__subclasses__())
```

```python
# commonmark/blocks/starts.py
from commonmark.node import Node
from commonmark.blocks.utils import (
    reATXHeadingMarker, reCodeFence, reHtmlBlockOpen, reSetextHeadingLine,
    reThematicBreak, peek, is_space_or_tab, CODE_INDENT
)
from commonmark.blocks.lists import parse_list_marker, lists_match
```

```python
# commonmark/blocks/block_types.py
from commonmark.common import unescape_string
from commonmark.blocks.utils import (
    reClosingCodeFence, is_space_or_tab, peek, is_blank,
    ends_with_blank_line, CODE_INDENT
)
```

O corpo das funções e classes foi movido sem alterações de lógica. A comparação textual da classe `Parser` entre a versão original e `parser.py` mostra como única diferença uma linha em branco.

### Compatibilidade da API
Os consumidores existentes continuam funcionando sem nenhuma alteração:

| Arquivo | Import |
| :--- | :--- |
| `commonmark/__init__.py` | `from commonmark.blocks import Parser` |
| `commonmark/main.py` | `from commonmark.blocks import Parser` |
| `commonmark/tests/unit_tests.py` | `from commonmark.blocks import Parser, parse_list_marker` |
| `commonmark/tests/test_process_emphasis.py` | `from commonmark.blocks import Parser` |
| `commonmark/tests/test_close_bracket.py` | `from commonmark.blocks import Parser` |

O empacotamento não precisou de ajuste: `pyproject.toml` usa `[tool.setuptools.packages.find]` com `include = ["commonmark", "commonmark.*"]`, que já inclui o novo subpacote.

---

## 4. Problemas encontrados durante a revisão e corrigidos

| Problema | Sintoma | Correção |
| :--- | :--- | :--- |
| `parser.py` importava `CAMEL_RE` de `utils.py`, onde ele não existe | `ImportError: cannot import name 'CAMEL_RE' from 'commonmark.blocks.utils'` ao executar `import commonmark` | Remoção de `CAMEL_RE` do import (a constante é definida no próprio `parser.py`) |
| `__init__.py` exportava apenas `Parser` | `unit_tests.py` falharia em `from commonmark.blocks import parse_list_marker` | Reexportação de `parse_list_marker` em `__init__.py` |
| Arquivo gerado `repomix-output.xml` dentro de `commonmark/blocks/` | Artefato sem relação com o código-fonte | Removido do pacote |

Com o pacote `commonmark/blocks/` e o arquivo `commonmark/blocks.py` presentes ao mesmo tempo, o Python sempre resolve `commonmark.blocks` para o pacote. Por isso o `blocks.py` foi removido só depois das correções acima e da confirmação de que todos os testes passam sem ele.

---

## 5. Métricas

Medição com `radon`; valores anteriores obtidos de `git show HEAD:commonmark/blocks.py` (commit `79776cf`).

### 5.1. Índice de Manutenibilidade (MI — `radon mi -s`)

| Arquivo | MI | Classificação |
| :--- | :---: | :---: |
| **`blocks.py` (antes)** | **5,67** | **C** |
| `blocks/utils.py` | 64,66 | A |
| `blocks/lists.py` | 55,94 | A |
| `blocks/starts.py` | 48,84 | A |
| `blocks/parser.py` | 38,00 | A |
| `blocks/block_types.py` | 37,63 | A |
| `blocks/__init__.py` | 100,00 | A |

O módulo único saiu da faixa **C** (baixa manutenibilidade) e todos os módulos resultantes ficaram na faixa **A**.

### 5.2. Complexidade Ciclomática (CC — `radon cc -s -a`)

| Medida | Antes | Depois |
| :--- | :---: | :---: |
| Blocos analisados (funções, métodos e classes) | 78 | 78 |
| Complexidade média | A (3,28) | A (3,28) |

A CC média não mudou, como esperado: o card move código entre arquivos e não altera a lógica de nenhuma função. As reduções de CC foram feitas nos Cards 01 e 02.

### 5.3. Tamanho

| Medida | Antes | Depois |
| :--- | :---: | :---: |
| Arquivos | 1 | 6 |
| Maior arquivo | 976 linhas (`blocks.py`) | 365 linhas (`parser.py`) |

---

## 6. Testes realizados

Executados no repositório original, já sem o arquivo `commonmark/blocks.py`:

- `python -m commonmark.tests.unit_tests`: **22 testes, OK**.
- `python -m commonmark.tests.run_spec_tests`: **649 testes passaram, 0 falhas**.
- `python -m pytest -q`: **123 testes passaram** (caracterização + `test_close_bracket`, `test_process_emphasis` e `test_scan_delims`).

---

## 7. Comparativo de Saídas (HTML e AST)

A árvore original foi extraída do commit `79776cf` com `git archive`, e as duas implementações rodaram sobre o mesmo corpus: os **649 exemplos de `spec.txt`** (com `→` convertido em tab, como na suíte oficial) e os **50 casos de caracterização** de `tests/characterization/cases/`. Para cada caso foram comparados o HTML gerado por `HtmlRenderer`, o dump da AST por `dumpAST` e a serialização por `dumpJSON`.

| Comparação | Casos | Divergências |
| :--- | :---: | :---: |
| HTML antes x depois | 699 | 0 |
| AST (`dumpAST`) antes x depois | 699 | 0 |
| JSON (`dumpJSON`) antes x depois | 699 | 0 |

- **HTML:** nenhuma alteração nas tags, nos atributos ou no texto renderizado.
- **AST (Árvore Sintática):** nenhuma alteração na tipagem dos nós, em `sourcepos`, em `list_data` ou nos demais atributos.
- **Divergências detectadas:** 0.

---

## 8. Resultado
O antigo `blocks.py`, com 976 linhas, virou um pacote de seis módulos, cada um com uma responsabilidade: utilitários, listas, tipos de bloco, inícios de bloco e o parser. A dependência entre os módulos é em uma só direção e não tem ciclos. A manutenibilidade passou de **C** para **A** em todos os arquivos. A API pública e o comportamento do parser continuam iguais: todas as suítes de teste passam e não há nenhuma divergência de HTML ou de AST.
