# Equipe 05 — Fase 2

**Integrantes:** 
- Arthur Fernandes Vieira - 123110808
- Heitor de Souza Alves - 123110811
- João Victor da Silva Limeira - 123110431
- Maria Luiza Galdino Medeiros - 123110614


**ID:** equipe_05

## Fórmula da fusão

Foi utilizado o Reciprocal Rank Fusion (RRF) para combinar os rankings da busca léxica (BM25) e da busca semântica densa:

$$
RRF(d) = \sum_{r \in \{lexical, dense\}} \frac{1}{k + pos_r(d)}
$$

Em que `k = 60` e as posições começam em 1. Documentos ausentes de um ranking não recebem contribuição daquele ranking. A fusão independe da escala dos scores originais, desconsidera duplicatas dentro de cada ranking e retorna até 100 documentos em ordem decrescente de score, com desempate pelo identificador do documento.

## Uso do reranker

O CrossEncoder avalia pares formados pela consulta e pelo conteúdo de cada documento recuperado pela fusão RRF. Na configuração final, são avaliados apenas os 30 primeiros candidatos, utilizando a concatenação do título com o texto do documento. Os demais candidatos mantêm sua ordem original, recebendo scores inferiores ao menor score do grupo reranqueado. Dessa forma, são preservados até 100 candidatos no resultado final.

## Alteração própria e comparação antes/depois

Foram avaliadas duas modificações na função `rerank_candidates`, mantendo seu contrato de entrada e saída: inclusão explícita do título junto ao texto e limitação do reranking aos 30 primeiros candidatos. As modificações foram avaliadas individualmente e em conjunto nos mesmos 10 mil documentos e 30 consultas públicas de desenvolvimento.

### Comparação das estratégias de recuperação

A tabela apresenta o baseline léxico da Fase 1 e os resultados das estratégias da Fase 2 no experimento final (`semantico_v4`).

| Método | NDCG@10 | Recall@100 | MRR@10 |
|---|---:|---:|---:|
| Léxico (lexico_v1) | 0.851269 | 0.966667 | 0.825556 |
| Dense | 0.823085 | 0.900000 | 0.808333 |
| RRF | 0.842062 | 1.000000 | 0.833333 |
| Reranking | 0.975395 | 1.000000 | 0.966667 |

A busca densa isolada apresentou desempenho inferior ao baseline léxico nas três métricas. A fusão RRF aumentou o Recall@100 para 1.0, embora seu NDCG@10 tenha permanecido inferior ao baseline. O reranking apresentou os melhores resultados de NDCG@10 e MRR@10, preservando o Recall@100 da fusão.

### Comparação das modificações no reranking

| Experimento | Alteração | NDCG@10 | Recall@100 | MRR@10 |
|---|---|---:|---:|---:|
| semantico_v1 | Baseline de reranking | 0.966238 | 1.000000 | 0.955556 |
| semantico_v2 | Título + texto | 0.953936 | 1.000000 | 0.938889 |
| semantico_v3 | Reranking top-30 | 0.975395 | 1.000000 | 0.966667 |
| semantico_v4 | Reranking top-30 com título + texto | 0.975395 | 1.000000 | 0.966667 |

A inclusão do título isoladamente apresentou uma redução de 0.012302 no NDCG@10 em relação ao baseline de reranking. A limitação aos 30 primeiros candidatos apresentou um aumento de 0.009157. A combinação das duas modificações apresentou as mesmas métricas da V3, sem ganho adicional observado.

Os resultados completos das execuções estão registrados em `resultados_dev/comparison.csv`.

## Configuração final e justificativa

Foi selecionado o experimento `semantico_v4` como configuração final para o teste.

| Parâmetro | Valor |
|---|---|
| mode | reranked |
| analyzer | portuguese |
| bm25_k1 | 1.2 |
| bm25_b | 0.75 |
| title_boost | 1.0 |
| candidate_k | 100 |
| rrf_k | 60 |
| RERANK_POOL | 30 |
| USE_TITLE | True |

A configuração foi escolhida por atingir o maior NDCG@10 observado, empatando com a V3, mantendo o Recall@100 em 1.0 e o MRR@10 em 0.966667. A limitação do reranking reduz em até 70% a quantidade de pares avaliados pelo CrossEncoder em relação à avaliação de um pool completo de 100 candidatos, sem perda de recall observada. Não foi medido o ganho de tempo de execução. A inclusão do título foi mantida na configuração final, embora não tenha produzido ganho adicional sobre a V3.

Em relação ao baseline léxico, a configuração final apresentou um ganho absoluto de 0.124127 no NDCG@10, equivalente a aproximadamente 14.58% de melhoria relativa. Esses resultados se referem exclusivamente à base pública de desenvolvimento e não ao teste reservado da Fase 2.

## Comando de reprodução

A partir da raiz do pacote:

```bash
python entregas/equipe_05_phase2_solution/run.py \
    --data data/dev \
    --out resultados/check_fase2 \
    --index ri-equipe_05-check-fase2
```

A execução requer o OpenSearch ativo e as dependências e modelos previstos no pacote original. O índice deve ser novo e o diretório de saída deve estar vazio ou não existir. São gerados `run.csv` e `run.meta.json`.

## Dificuldades conhecidas

Foram observadas variações nas métricas das etapas dense e RRF entre execuções, inclusive nas duas execuções identificadas como `semantico_v1`. A causa dessas diferenças não foi isolada, o que limita a atribuição causal dos ganhos exclusivamente às alterações no reranking. Os resultados foram preservados conforme registrados. A reprodução isolada da entrega não foi verificada nesta revisão; caso `os_retrieval.py` seja distribuído junto ao `config.json` enviado, os parâmetros de modelos e versão do OpenSearch exigidos pelo módulo precisam estar disponíveis na configuração.
