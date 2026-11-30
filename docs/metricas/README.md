# Medição de Cobertura de Testes (`pytest-cov`)

## Comando de execução
```bash
python3 -m pytest --cov=commonmark --cov-report=term-missing
```

## Resultados registrados:
### Antes (docs/metricas/cobertura-antes.txt)
71% de cobertura global (1867/2645 linhas) com 165 testes no pytest. commonmark/normalize_reference.py em 55% (45 linhas não cobertas, incluindo as linhas 22-29 e 133-180 referentes a shims de compatibilidade com Python 2 / builds UCS2).

### Depois (docs/metricas/cobertura-depois.txt)
71% de cobertura global (1875/2653 linhas) com 166 testes no pytest, ampliando a cobertura comportamental de referências, case-folding, repetição/idempotência e caracteres/entidades especiais em commonmark/tests/test_normalize_reference.py (34/34 linhas cobertas no arquivo de teste).

## Meta de cobertura e justificativa:
### Meta acordada
Manter 71% como piso mínimo global e evoluir de forma incremental para a faixa de 71%–75% à medida que novos testes comportamentais e de caracterização forem adicionados nos fluxos centrais do projeto.

### Justificativa
Não se impõe uma meta elevada que bloqueie o código legado sem decisão explícita da equipe, pois há shims inativos no Python 3 (normalize_reference.py) e módulos legados de CLI, tabelas ou formatos secundários com baixa cobertura histórica (cmark.py, entitytrans.py, render/rst.py, dump.py).