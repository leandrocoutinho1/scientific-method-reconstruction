# Resultados, discussão e limitações

Texto-base para os capítulos de resultados e discussão do TCC. Todos os números
vêm da rodada final (`runs/20261211T021905Z_run`) e das tabelas geradas por
`make analyze` (`analysis/tables/resultados.md`). Trata-se de um **estudo
exploratório**: 10 casos, um por artigo, cada um reconstruído nas 9
combinações. Os testes estatísticos indicam tendências e não comprovam efeitos.

## 1. Resumo

- Fornecer mais contexto que os parágrafos vizinhos melhorou a reconstrução,
  mas o artigo completo **não** superou a seção de metodologia, e custou cerca
  de três vezes mais tempo.
- O prompt praticamente não alterou as métricas objetivas. Só o juiz percebeu
  diferença entre prompts, favorecendo o detalhado.
- O juiz acompanhou as métricas objetivas (correlação moderada), mas foi pouco
  consistente entre as duas ordens de apresentação.
- Quase todas as reconstruções acrescentaram algum detalhe ausente do original.

## 2. O que foi executado

| Item | Valor |
|---|---|
| Corpus | 10 artigos do periódico *Knowledge-Based Systems* (`data/README.md`) |
| Casos | 1 parágrafo de metodologia sorteado por artigo (40 a 250 palavras; seed 20261210) |
| Contextos | Vizinhos (parágrafo anterior e seguinte), metodologia, artigo completo |
| Prompts | Simples, estruturado, detalhado (`prompts/reconstruction/`) |
| Reconstrução | `qwen3:14b` no Ollama local, temperatura 0, seed 42, contexto de 32.768 tokens |
| Juiz | `gemini-3.5-flash-lite`, duas ordens por caso (sorteada e inversa) |
| Métricas | Nota do juiz (0–8), token F1, ROUGE-L, razão de tamanho, tempo; exploratórias: semelhança aproximada e similaridade semântica |
| Máquina | MacBook Pro 14", Apple M4 Pro, 24 GB de memória unificada |

O protocolo foi congelado antes da rodada (tag `protocolo-v1`). As alterações
posteriores estão na seção 10 do `PROTOCOLO.md`: correção do limite de tokens
do juiz, substituição do juiz pela regra pré-registrada e métricas
exploratórias. A linha do tempo completa está em `docs/rodada-final.md`.

## 3. Execução

- **Validade:** 90 de 90 reconstruções válidas, todas na primeira tentativa.
  Nenhuma entrada foi cortada; a maior teve 17.492 tokens, bem abaixo do limite
  de 32.768.
- **Tamanho da entrada** (média de tokens): vizinhos 548, metodologia 4.676,
  artigo completo 12.973.
- **Tempo de resposta** (média, sem o carregamento do modelo): vizinhos 7,9 s,
  metodologia 38,6 s, artigo completo 114,1 s. O tempo vem quase todo da
  leitura da entrada; a geração é curta e parecida em todos os contextos
  (`docs/piloto.md`).
- **Juiz:** o `gemini-4-hydrogen`, juiz principal, concluiu 2 de 20 avaliações
  antes de atingir a cota diária da camada gratuita. O raciocínio interno do
  modelo consumia todo o limite de saída configurado (4.096 tokens) e cortava a
  resposta, e o serviço estava sobrecarregado (erros 503/504). Pela regra
  pré-registrada, suas avaliações foram arquivadas sem análise e a avaliação
  inteira foi refeita com o `gemini-3.5-flash-lite`, que concluiu as 20.

## 4. Resultados por hipótese

### H1 — mais contexto produz reconstruções melhores

**Confirmada em parte.** Médias por contexto (somando os três prompts):

| Contexto | Juiz (0–8) | Token F1 | ROUGE-L | Similaridade semântica | Tempo (s) |
|---|---|---|---|---|---|
| Vizinhos | 3,05 | 0,214 | 0,129 | 0,612 | 7,9 |
| Metodologia | **4,32** | **0,283** | **0,163** | **0,723** | 38,6 |
| Artigo completo | 3,55 | 0,280 | 0,153 | 0,702 | 114,1 |

- Os vizinhos foram o contexto mais fraco em todas as medidas. O teste de
  Friedman indicou diferença entre contextos na nota do juiz (χ² = 6,82;
  p = 0,033) e na similaridade semântica (χ² = 10,40; p = 0,0055). No token F1
  a diferença ficou no limite (χ² = 5,40; p = 0,067).
- A metodologia teve as maiores médias, e o artigo completo ficou no meio. Caso
  a caso, a metodologia foi o melhor contexto em 7 dos 10 casos pela
  similaridade semântica e em 6 dos 10 pelo juiz.
- **Onde está o ganho:** a precisão de tokens é quase igual nos três contextos
  (0,25 a 0,26), mas a revocação sobe de 0,22 (vizinhos) para 0,38
  (metodologia) e 0,36 (artigo completo). Com mais contexto, o modelo recupera
  mais do conteúdo do original sem ficar menos preciso.
- **Por que o artigo completo não ganhou da metodologia:** uma explicação
  provável é que o trecho removido é metodológico, e a seção de metodologia
  concentra a informação relevante; no artigo completo, essa informação divide
  espaço com introdução, trabalhos relacionados e resultados. Um caso ilustra o
  efeito: no artigo sobre lógica fuzzy
  para desempenho acadêmico, as notas do juiz foram de 6,0 a 6,5 com vizinhos ou
  metodologia e caíram para 3,0 com o artigo completo, nos três prompts.
- **Por que os vizinhos não bastam:** no artigo sobre seções de choque de
  reações (n,p), as três reconstruções com vizinhos tiveram nota 0, contra 6,0 a
  7,0 com metodologia ou artigo completo. Nesse caso, os dois parágrafos
  vizinhos não continham a informação necessária para reconstruir o trecho, e
  ela estava disponível no restante do artigo.

### H2 — o prompt pesa menos que o contexto

**Sustentada pelas métricas objetivas, não pelo juiz.** Médias por prompt
(somando os três contextos):

| Prompt | Juiz (0–8) | Token F1 | ROUGE-L | Similaridade semântica |
|---|---|---|---|---|
| Simples | 3,28 | 0,263 | 0,150 | 0,676 |
| Estruturado | 3,68 | 0,261 | 0,147 | 0,684 |
| Detalhado | **3,95** | 0,253 | 0,149 | 0,678 |

- Nas métricas objetivas, os três prompts praticamente empatam, e o teste de
  Friedman não indicou diferença (token F1: p = 0,50; ROUGE-L: p = 0,74;
  similaridade semântica: p = 0,27). A variação entre prompts é bem menor que
  entre contextos, como previa a hipótese.
- O juiz, porém, indicou diferença entre prompts (χ² = 9,14; p = 0,010), a
  favor do detalhado, que também somou mais vitórias (9 de 20, contra 8 do
  estruturado e 3 do simples). Como as métricas objetivas não acompanham essa
  diferença, uma explicação provável é que o juiz reage ao estilo do texto: o
  prompt detalhado produz reconstruções mais cautelosas e mais curtas (razão de
  tamanho 1,28 em média, contra 1,76 do simples), que o juiz pune menos no
  critério de invenção (1,07 contra 0,80).
- O resultado repete o do projeto anterior, em que quatro prompts testados com
  contexto local também não mostraram diferença consistente.

### H3 — o tempo de resposta cresce com o contexto

**Confirmada.** O tempo médio foi de 7,9 s (vizinhos), 38,6 s (metodologia) e
114,1 s (artigo completo), acompanhando o tamanho da entrada. Somado à H1, o
resultado tem uma implicação prática: **a metodologia oferece o melhor
equilíbrio entre qualidade e custo**. O artigo completo custa cerca de três
vezes mais que a metodologia sem melhorar a reconstrução.

## 5. O juiz

- **Consistência entre as duas ordens:** notas idênticas em 68% das
  reconstruções na cobertura, 64% na fidelidade, 46% na invenção e 72% na
  função local. A mesma melhor reconstrução foi escolhida nas duas ordens em
  apenas 2 dos 10 casos. A ordem de apresentação alterou as notas com
  frequência, sobretudo no critério de invenção.
- **Concordância com as métricas objetivas:** correlação de Spearman da nota do
  juiz com a similaridade semântica de ρ = 0,61 e com o token F1 de ρ = 0,55
  (90 reconstruções; p < 0,0001 nos dois casos). O juiz é ruidoso, mas aponta
  na mesma direção das medidas automáticas.
- **Leitura recomendada:** as conclusões sobre contexto se apoiam no juiz *e*
  na similaridade semântica, que concordam. Conclusões que dependem só do juiz,
  como a diferença entre prompts, devem ser lidas com cautela.
- A inconsistência provavelmente foi agravada pela substituição do juiz
  principal por um modelo menor, feita por limite de cota e prazo.

## 6. Invenção de detalhes

A taxa de invenção (reconstruções com nota final de invenção abaixo de 2) ficou
entre 80% e 100% em todas as combinações. Ou seja, o modelo quase sempre
acrescentou algum detalhe específico (número, nome, método, conjunto de dados)
que não estava no trecho original. Duas ressalvas:

1. O juiz não recebe o artigo: um detalhe correto, inferido de outra seção, mas
   ausente do parágrafo removido, também conta como invenção.
2. Sem tamanho-alvo, as reconstruções foram em média mais longas que o original
   (razão de tamanho de 0,81 a 2,44 por combinação), o que abre espaço para
   detalhes adicionais.

Mesmo com essas ressalvas, o resultado indica que a reconstrução não é uma
recuperação fiel do texto original: o modelo produz um parágrafo plausível, que
precisa de verificação humana antes de qualquer uso.

## 7. Métricas exploratórias

Acrescentadas depois do congelamento do protocolo, por sugestão do orientador e
pela limitação das métricas lexicais, que só reconhecem palavras idênticas.

- **Semelhança aproximada** (`fuzzy_ratio`, RapidFuzz): ficou praticamente
  igual em todas as combinações (0,40 a 0,43) e não distinguiu contextos nem
  prompts (Friedman: p = 0,50 e p = 0,74). Comparar caractere a caractere dá
  notas parecidas para quaisquer dois parágrafos sobre o mesmo assunto.
- **Similaridade semântica** (embeddings `bge-m3`): separou os contextos
  (vizinhos 0,61; metodologia 0,72; artigo completo 0,70; p = 0,0055) e teve a
  maior correlação com o juiz (ρ = 0,61). É a medida automática que melhor
  captura a proximidade de sentido, inclusive com sinônimos.

O contraste entre as duas reforça que a avaliação de reconstruções precisa
medir sentido, e não forma.

## 8. Limitações

- **Amostra pequena:** 10 casos, um por artigo, de um único periódico. Os
  testes são exploratórios, sem correção para comparações múltiplas.
- **Um único modelo de reconstrução** (`qwen3:14b`, local). Os resultados não se
  generalizam a modelos maiores ou comerciais.
- **Uma execução por combinação**, com temperatura 0: não mede a variação entre
  execuções.
- **Avaliação sem revisão humana:** o juiz é um LLM, pouco consistente entre as
  ordens e substituído por um modelo menor durante a rodada.
- **O juiz não recebe o artigo**, então não avalia se um detalhe está apoiado no
  restante do texto.
- **Métricas lexicais** só reconhecem palavras idênticas; os valores absolutos
  (token F1 de 0,21 a 0,29) servem para comparar combinações, não como medida de
  acerto.
- **Possível contaminação:** os artigos, publicados entre 2019 e 2026, podem
  estar no pré-treinamento do modelo.
- **Dados enviados ao serviço gratuito do Gemini:** trechos curtos e as
  reconstruções (nunca o artigo completo) podem ser usados pelo Google para
  melhorar seus produtos.
- **Alterações após o congelamento:** correção do limite de tokens do juiz,
  substituição do juiz e métricas exploratórias, todas registradas com data e
  motivo.

## 9. Conclusões e trabalhos futuros

Neste estudo exploratório, a forma de contexto importou mais que o prompt. Dar
ao modelo a seção de metodologia, em vez de apenas os parágrafos vizinhos,
melhorou a reconstrução em todas as medidas. Ir além, para o artigo completo,
não trouxe ganho e triplicou o tempo de resposta. As reconstruções, porém,
quase sempre incluíram detalhes ausentes do original, o que as torna sugestões
a verificar, e não recuperações do texto.

Trabalhos futuros:

- ampliar o corpus (mais artigos e mais lacunas por artigo) para dar poder
  estatístico às comparações;
- repetir com outros modelos de reconstrução, inclusive maiores;
- incluir revisão humana de uma amostra, para calibrar o juiz;
- dar o artigo ao juiz, para distinguir invenção de inferência correta;
- testar contextos intermediários, como a metodologia somada ao resumo.

## 10. Onde encontrar cada número

| Conteúdo | Arquivo |
|---|---|
| Médias por combinação, critérios, efeitos, testes, consistência, correlações | `analysis/tables/resultados.md` (e os CSVs da mesma pasta) |
| Gráficos | `analysis/figures/` |
| Valores por reconstrução | `runs/20261211T021905Z_run/metrics.csv` |
| Execução, commits e modelos | `docs/rodada-final.md` e os manifestos da execução |
| Piloto (memória e tempo) | `docs/piloto.md` |
| Desenho e alterações | `PROTOCOLO.md` |
