# Calendário de Provas com Coloração de Grafos

Trabalho desenvolvido para a disciplina de Complexidade de Algoritmos do curso de Ciência da Computação da Universidade do Estado de Santa Catarina.

## Descrição

Este repositório contém a implementação em Python 3 de heurísticas para o problema de montagem de calendário de provas universitárias modelado via coloração de grafos, considerando dias proibidos, capacidade máxima diária e penalidade para provas em dias consecutivos.

Os experimentos foram realizados em um subgrafo de 10.000 vértices extraído da rede social Douban (Network Repository), avaliando:

- **DSATUR:** construção do calendário inicial.
- **Algoritmo Genético (GA):** etapa de melhoria baseada em população.
- **Busca Tabu:** etapa de melhoria baseada em busca local, utilizada para comparação.

## Requisitos

- Python 3 (os algoritmos utilizam apenas a biblioteca padrão)
- `pandas` e `matplotlib` (para geração dos gráficos)

## Execução

```bash
pip install pandas matplotlib
python main.py
```
