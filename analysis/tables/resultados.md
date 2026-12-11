# Resultados — execução `20261211T021905Z_run`

Estudo exploratório com 10 casos (n = 10 por combinação). Gerado por `make analyze`.

## 1. Médias por combinação

| Contexto | Prompt | Juiz (0–8) | Vitórias | Taxa de invenção | Token F1 | ROUGE-L | Semântica* | Fuzzy* | Razão de tamanho | Tempo (s) | Tokens de entrada |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Vizinhos | Simples | 2,65 | 0,000 | 0,80 | 0,220 | 0,139 | 0,596 | 0,411 | 1,15 | 7,3 | 332 |
| Vizinhos | Estruturado | 3,00 | 2,000 | 1,00 | 0,211 | 0,121 | 0,614 | 0,409 | 1,19 | 7,3 | 385 |
| Vizinhos | Detalhado | 3,50 | 3,000 | 0,80 | 0,211 | 0,129 | 0,627 | 0,407 | 0,81 | 9,0 | 929 |
| Metodologia | Simples | 4,20 | 1,000 | 1,00 | 0,282 | 0,161 | 0,731 | 0,397 | 2,44 | 39,8 | 4459 |
| Metodologia | Estruturado | 4,40 | 4,000 | 1,00 | 0,281 | 0,163 | 0,729 | 0,409 | 2,06 | 39,1 | 4512 |
| Metodologia | Detalhado | 4,35 | 3,000 | 0,80 | 0,286 | 0,165 | 0,710 | 0,432 | 1,35 | 37,0 | 5056 |
| Artigo completo | Simples | 3,00 | 2,000 | 0,90 | 0,286 | 0,149 | 0,702 | 0,416 | 1,68 | 110,1 | 12756 |
| Artigo completo | Estruturado | 3,65 | 2,000 | 0,80 | 0,291 | 0,158 | 0,710 | 0,409 | 1,94 | 114,0 | 12809 |
| Artigo completo | Detalhado | 4,00 | 3,000 | 0,90 | 0,261 | 0,153 | 0,696 | 0,406 | 1,69 | 118,3 | 13353 |

\* Métricas exploratórias, acrescentadas após o congelamento do protocolo.
Vitórias: vezes em que a combinação foi a melhor do caso, somando as duas ordens (20 no total).
Taxa de invenção: proporção de reconstruções com nota final de invenção abaixo de 2.

## 2. Notas do juiz por critério (média, 0–2)

| Contexto | Prompt | Cobertura | Fidelidade | Invenção | Função local |
|---|---|---|---|---|---|
| Vizinhos | Simples | 0,30 | 1,05 | 0,90 | 0,40 |
| Vizinhos | Estruturado | 0,45 | 1,20 | 0,85 | 0,50 |
| Vizinhos | Detalhado | 0,40 | 1,50 | 1,05 | 0,55 |
| Metodologia | Simples | 0,85 | 1,65 | 0,80 | 0,90 |
| Metodologia | Estruturado | 0,95 | 1,60 | 0,90 | 0,95 |
| Metodologia | Detalhado | 0,70 | 1,65 | 1,20 | 0,80 |
| Artigo completo | Simples | 0,50 | 1,35 | 0,70 | 0,45 |
| Artigo completo | Estruturado | 0,65 | 1,45 | 0,95 | 0,60 |
| Artigo completo | Detalhado | 0,75 | 1,55 | 0,95 | 0,75 |

## 3. Efeitos principais

### Por contexto (média dos três prompts)

| Nível | Nota do juiz (0–8) | Token F1 | ROUGE-L F1 | Similaridade semântica | Semelhança aproximada | Tempo (s) |
|---|---|---|---|---|---|---|
| Vizinhos | 3,050 | 0,214 | 0,129 | 0,612 | 0,409 | 7,9 |
| Metodologia | 4,317 | 0,283 | 0,163 | 0,723 | 0,413 | 38,6 |
| Artigo completo | 3,550 | 0,280 | 0,153 | 0,702 | 0,410 | 114,1 |

### Por prompt (média dos três contextos)

| Nível | Nota do juiz (0–8) | Token F1 | ROUGE-L F1 | Similaridade semântica | Semelhança aproximada | Tempo (s) |
|---|---|---|---|---|---|---|
| Simples | 3,283 | 0,263 | 0,150 | 0,676 | 0,408 | 52,4 |
| Estruturado | 3,683 | 0,261 | 0,147 | 0,684 | 0,409 | 53,5 |
| Detalhado | 3,950 | 0,253 | 0,149 | 0,678 | 0,415 | 54,7 |

## 4. Testes de Friedman (exploratórios)

Por caso, média dos níveis do outro fator; alfa = 0,05, sem correção para comparações múltiplas.

| Métrica | Fator | Casos | χ² | p | p < 0,05 |
|---|---|---|---|---|---|
| Nota do juiz (0–8) | Contexto | 10 | 6,82 | 0,0330 | sim |
| Nota do juiz (0–8) | Prompt | 10 | 9,14 | 0,0104 | sim |
| Token F1 | Contexto | 10 | 5,40 | 0,0672 | não |
| Token F1 | Prompt | 10 | 1,40 | 0,4966 | não |
| ROUGE-L F1 | Contexto | 10 | 1,40 | 0,4966 | não |
| ROUGE-L F1 | Prompt | 10 | 0,60 | 0,7408 | não |
| Similaridade semântica | Contexto | 10 | 10,40 | 0,0055 | sim |
| Similaridade semântica | Prompt | 10 | 2,60 | 0,2725 | não |
| Semelhança aproximada | Contexto | 10 | 1,40 | 0,4966 | não |
| Semelhança aproximada | Prompt | 10 | 0,60 | 0,7408 | não |

## 5. Consistência do juiz entre as duas ordens

| Critério | Notas idênticas | Proporção | Diferença absoluta média |
|---|---|---|---|
| Cobertura | 61/90 | 0,68 | 0,32 |
| Fidelidade | 58/90 | 0,64 | 0,44 |
| Invenção | 41/90 | 0,46 | 0,69 |
| Função local | 65/90 | 0,72 | 0,29 |

Mesma melhor reconstrução nas duas ordens: 2 de 10 casos.

## 6. Correlação de Spearman com a nota do juiz

| Métrica | n | ρ | p |
|---|---|---|---|
| Token F1 | 90 | 0,554 | < 0,0001 |
| ROUGE-L F1 | 90 | 0,397 | 0,0001 |
| Similaridade semântica | 90 | 0,610 | < 0,0001 |
| Semelhança aproximada | 90 | 0,302 | 0,0038 |

## 7. Nota do juiz por caso

| Caso | Viz-S | Viz-E | Viz-D | Met-S | Met-E | Met-D | Art-S | Art-E | Art-D |
|---|---|---|---|---|---|---|---|---|---|
| a-fuzzy-logic-driven-machine-learning-fr | 6,0 | 6,5 | 6,0 | 6,0 | 6,5 | 6,0 | 3,0 | 3,0 | 3,0 |
| a-novel-method-for-the-modeling-of-the-s | 3,0 | 3,0 | 5,5 | 5,0 | 6,5 | 5,5 | 5,0 | 5,5 | 5,0 |
| a-recommender-system-for-component-based | 1,5 | 2,0 | 3,0 | 3,5 | 3,5 | 3,5 | 2,0 | 2,0 | 2,0 |
| hand-gesture-recognition-using-temporal- | 0,5 | 4,5 | 3,5 | 4,5 | 4,5 | 5,0 | 4,5 | 4,5 | 4,5 |
| interpretable-machine-learning-for-n-p-r | 0,0 | 0,0 | 0,0 | 6,0 | 7,0 | 6,0 | 6,0 | 6,0 | 6,0 |
| mind-your-privacy-privacy-leakage-throug | 3,5 | 2,5 | 5,0 | 4,0 | 4,0 | 5,0 | 2,5 | 4,0 | 3,5 |
| operating-condition-invariant-representa | 5,0 | 5,0 | 5,5 | 3,0 | 3,0 | 5,0 | 3,0 | 1,5 | 4,0 |
| uncertainty-guided-oversampling-a-classi | 1,5 | 1,5 | 1,5 | 2,0 | 2,5 | 2,0 | 2,5 | 2,5 | 2,5 |
| unveiling-user-activities-on-instant-mes | 3,0 | 2,5 | 2,5 | 4,5 | 4,0 | 2,0 | 0,0 | 4,0 | 4,5 |
| using-machine-learning-in-combinatorial- | 2,5 | 2,5 | 2,5 | 3,5 | 2,5 | 3,5 | 1,5 | 3,5 | 5,0 |

Viz = vizinhos, Met = metodologia, Art = artigo completo; S = simples, E = estruturado, D = detalhado.
