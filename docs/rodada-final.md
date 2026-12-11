# Rodada final

- **Execução:** `runs/20261211T021905Z_run/`
- **Data:** 2026-12-10 a 2026-12-11 (horário de Brasília)
- **Protocolo:** versão 1 (tag `protocolo-v1`), com as alterações pós-congelamento
  registradas na seção 10 do `PROTOCOLO.md`

## Linha do tempo

| Etapa | Commit | Resultado |
|---|---|---|
| Reconstrução (`make run`) | `3ebe469` (tag `protocolo-v1`, sem alterações locais) | 90/90 respostas válidas, todas na primeira tentativa |
| Juiz `gemini-4-hydrogen` | `3ebe469` | 2/20 avaliações antes da cota diária; arquivado sem análise (regra de substituição, PROTOCOLO 7.1) |
| Correção do limite de tokens do juiz | `a1f82f9` | Limite de saída de 4.096 para 16.384 tokens (o raciocínio do modelo cortava a resposta) |
| Juiz `gemini-3.5-flash-lite` (retomada) | `a1f82f9` | 20/20 avaliações válidas (1 erro do servidor repetido automaticamente) |
| Métricas (`make metrics`) | `1956681` | `metrics.csv`, `judge_consistency.json`, `metrics_manifest.json` |

## Ambiente e modelos

| Item | Valor |
|---|---|
| Máquina | MacBook Pro 14" (nov. 2024), Apple M4 Pro, 24 GB |
| Ollama | 0.40.21 |
| Reconstrução | `qwen3:14b` (digest `bdbd181c33f2…`), temperatura 0, seed 42, `num_ctx` 32768 |
| Juiz | `gemini-3.5-flash-lite` (camada gratuita), temperatura 0, seed 42 |
| Embeddings | `bge-m3` (digest `7907646426…`), no Ollama local |

## Arquivos da execução

| Arquivo | Conteúdo |
|---|---|
| `manifest.json` | Commit, hashes de configuração, protocolo e prompts, modelo, parâmetros, casos |
| `calls.jsonl` | Uma linha por chamada de reconstrução (tempos, tokens) |
| `reconstructions.jsonl` | As 90 reconstruções |
| `judge_manifest.json`, `judge_calls.jsonl`, `judgments.jsonl` | Avaliações do juiz (`gemini-3.5-flash-lite`) |
| `descartado_juiz_gemini-4-hydrogen_…/` | Tentativa arquivada do `gemini-4-hydrogen`, com `motivo.json` |
| `metrics.csv` | Uma linha por combinação: métricas lexicais, exploratórias, tempos e notas do juiz |
| `judge_consistency.json` | Concordância do juiz entre as duas ordens |
| `metrics_manifest.json` | Commit e modelo de embeddings usados nas métricas |

Nenhum arquivo contém o texto dos artigos: os trechos originais e os contextos
ficam apenas em `data/processed/` (fora do git) e são conferidos pelo hash.

## Observações

- **`dirty: true` no `judge_manifest.json`:** a verificação de alterações
  locais contava arquivos não versionados, e a própria pasta da execução ainda
  não estava no git. Não houve código alterado: o commit `a1f82f9` é o merge do
  PR #10. A verificação foi corrigida no PR #11 e passa a ignorar arquivos não
  versionados (o `metrics_manifest.json` registra `dirty: false`).
- **Consistência do juiz:** notas idênticas nas duas ordens em 41 a 65 de 90
  reconstruções, conforme o critério, e a mesma melhor reconstrução em 2 de 10
  casos. É uma limitação a discutir, provavelmente agravada pela substituição
  do juiz principal.
- **Métricas exploratórias:** `fuzzy_ratio` e `semantic_similarity` foram
  acrescentadas depois do congelamento (PROTOCOLO 7.2 e 10).

## Resumo dos resultados

Médias por combinação (10 casos; estudo exploratório):

| Contexto | Prompt | Juiz (0–8) | Token F1 | ROUGE-L | Fuzzy | Semântica | Razão de tamanho | Tempo (s) |
|---|---|---|---|---|---|---|---|---|
| Vizinhos | simples | 2,65 | 0,220 | 0,139 | 0,411 | 0,596 | 1,15 | 7,3 |
| Vizinhos | estruturado | 3,00 | 0,211 | 0,121 | 0,409 | 0,614 | 1,19 | 7,3 |
| Vizinhos | detalhado | 3,50 | 0,211 | 0,129 | 0,407 | 0,627 | 0,81 | 9,0 |
| Metodologia | simples | 4,20 | 0,282 | 0,161 | 0,397 | 0,731 | 2,44 | 39,8 |
| Metodologia | estruturado | 4,40 | 0,281 | 0,163 | 0,409 | 0,729 | 2,06 | 39,1 |
| Metodologia | detalhado | 4,35 | 0,286 | 0,165 | 0,432 | 0,710 | 1,35 | 37,0 |
| Artigo completo | simples | 3,00 | 0,286 | 0,149 | 0,416 | 0,702 | 1,68 | 110,1 |
| Artigo completo | estruturado | 3,65 | 0,291 | 0,158 | 0,409 | 0,710 | 1,94 | 114,0 |
| Artigo completo | detalhado | 4,00 | 0,261 | 0,153 | 0,406 | 0,696 | 1,69 | 118,3 |

A análise completa (efeitos por fator, testes exploratórios, gráficos) fica em
`analysis/`.
