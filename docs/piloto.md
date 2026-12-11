# Piloto

- **Data:** 2026-12-10
- **Objetivo:** confirmar que o modelo local processa o maior contexto do corpus
  sem cortar a entrada, verificar a memória e medir o tempo por chamada
  (seção 6.3 do protocolo).
- **Caso:** *Mind your privacy: Privacy leakage through BCI applications using
  machine learning methods*, o de maior contexto completo. Parágrafo removido
  com 56 palavras.

## Ambiente

| Item | Valor |
|---|---|
| Máquina | MacBook Pro 14" (nov. 2024), Apple M4 Pro, 24 GB de memória unificada |
| Ollama | 0.40.21 |
| Modelo | `qwen3:14b` (digest `bdbd181c33f2…`, 9,3 GB) |
| Parâmetros | temperatura 0, seed 42, `num_ctx` 32768, `num_predict` 1024, `think` desativado |

## Resultados

9 de 9 respostas válidas, todas na primeira tentativa.

| Contexto | Prompt | Tokens de entrada | Tokens de saída | Leitura da entrada (s) | Geração (s) | Tempo de resposta (s)* | Razão de tamanho |
|---|---|---|---|---|---|---|---|
| Vizinhos | simples | 312 | 94 | 1,8 | 3,8 | 5,7 | 1,41 |
| Vizinhos | estruturado | 365 | 143 | 1,9 | 5,7 | 7,7 | 2,05 |
| Vizinhos | detalhado | 909 | 63 | 4,7 | 2,5 | 7,3 | 0,95 |
| Metodologia | simples | 4.771 | 122 | 26,4 | 5,3 | 31,8 | 1,82 |
| Metodologia | estruturado | 4.824 | 91 | 27,5 | 4,0 | 32,1 | 1,38 |
| Metodologia | detalhado | 5.368 | 91 | 29,4 | 4,3 | 34,6 | 1,36 |
| Artigo completo | simples | 16.275 | 116 | 121,5 | 7,9 | 129,6 | 1,71 |
| Artigo completo | estruturado | 16.328 | 97 | 128,9 | 6,1 | 135,5 | 1,43 |
| Artigo completo | detalhado | 16.872 | 108 | 134,9 | 7,1 | 142,6 | 1,68 |

\* Duração total menos o tempo de carga do modelo. A primeira chamada incluiu
19,9 s de carregamento.

## Conclusões

1. **Memória e contexto:** a maior entrada teve 16.872 tokens, abaixo da
   estimativa por caracteres (~20 mil). Somada à margem da resposta (1.024),
   fica bem abaixo de `num_ctx` = 32768. Não houve corte nem erro de memória.
2. **Tempo:** dominado pela leitura da entrada (~130 a 180 tokens/s); a geração
   é quase constante (~15 tokens/s, ~100 tokens). O artigo completo custa cerca
   de 20 vezes o contexto de vizinhos.
3. **Carregamento do modelo:** a primeira chamada inclui ~20 s de carga. O tempo
   de resposta passou a excluí-la (seção 7.3 do protocolo).
4. **Tamanho:** sem tamanho-alvo, as reconstruções tiveram de 0,95 a 2,05 vezes o
   tamanho do original.
5. **Estimativa da rodada final:** este é o caso mais pesado (~9 min para as 9
   combinações); os 10 casos devem levar de 60 a 90 minutos.

Os arquivos brutos do piloto não são versionados; os números acima foram
extraídos de `calls.jsonl` e `reconstructions.jsonl` da execução
`20261211T013520Z_pilot`.
