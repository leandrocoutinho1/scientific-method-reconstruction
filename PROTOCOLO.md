# Protocolo Experimental

- **Versão:** 1 (congelada em 2026-12-10, tag `protocolo-v1`, antes da rodada final)
- **Alterações posteriores:** apenas registradas na seção 10, com data e motivo
- **Registro de decisões:** [`docs/decisoes/`](docs/decisoes/)

> **Situação no congelamento**
>
> - Modelo local confirmado no piloto (`docs/piloto.md`).
> - Juiz definido, com regra de substituição pré-registrada (seção 7.1).
> - Artigos de reserva desnecessários: os 10 artigos têm parágrafos elegíveis.
> - Métricas lexicais definidas (seção 7.2); são calculadas depois da rodada, a
>   partir dos arquivos da execução, sem chamadas a modelos.
> - Não houve teste separado do juiz: a cota diária do modelo principal é igual
>   ao número de chamadas da rodada final.

## 1. Pergunta de pesquisa

A forma de contexto fornecida ao modelo e o prompt utilizado influenciam a
qualidade e o custo computacional da reconstrução, por um modelo de linguagem
local, de um trecho removido da metodologia de artigos científicos?

## 2. Hipóteses

- **H1.** O artigo completo produz reconstruções melhores que apenas a
  metodologia, e esta produz reconstruções melhores que apenas os parágrafos
  vizinhos.
- **H2.** A diferença de qualidade entre os prompts é menor que a diferença
  entre as formas de contexto.
- **H3.** O tempo de resposta cresce com o tamanho do contexto.

Como a amostra é pequena (seção 3), as hipóteses são examinadas de forma
exploratória: os resultados indicam tendências, não comprovam efeitos.

## 3. Desenho experimental

Desenho fatorial 3 × 3, com medidas repetidas no mesmo caso.

| Fator | Níveis |
|---|---|
| Contexto | C1: parágrafos vizinhos · C2: metodologia · C3: artigo completo |
| Prompt | P1: simples · P2: estruturado · P3: detalhado |

- 10 artigos, 1 lacuna por artigo = **10 casos**.
- Cada caso é reconstruído nas 9 combinações = **90 reconstruções**.
- Uma única execução por combinação, com temperatura 0 e seed fixa (seção 6).

## 4. Corpus

- O programa processa todos os PDFs colocados em `data/raw/`, em ordem
  alfabética do nome do arquivo. Com `--limit N`, sorteia N artigos com a seed
  do experimento (seção 5.3).
- Neste TCC: 10 artigos do periódico *Knowledge-Based Systems*, listados com os
  links em `data/README.md`.
- Os PDFs não são versionados (direitos autorais). Cada execução registra no
  seu `manifest.json` o nome e o hash SHA-256 de cada PDF usado, o que permite
  conferir se outra execução usou os mesmos arquivos.
- Texto extraído com GROBID 0.9.0 (imagem `grobid/grobid:0.9.0-crf`), executado
  do zero via Docker, com a versão registrada no manifesto da execução.
- O GROBID roda sem consultar serviços externos. O título do artigo é obtido na
  Crossref a partir do DOI extraído, porque o GROBID devolve o nome do periódico
  no lugar do título em parte dos artigos; a resposta fica em cache local.

## 5. Casos (lacunas)

### 5.1 Seção de metodologia

Identificada automaticamente a partir das seções de nível 1 (as subseções
acompanham a seção a que pertencem):

- **início:** a primeira seção que não é de fundamentação (títulos com
  *introduction*, *related work*, *literature*, *background*, *preliminaries*,
  *state of the art*);
- **fim:** antes da primeira seção de resultados, discussão, conclusão,
  avaliação, implantação ou experimentos (*results*, *discussion*, *conclusion*,
  *evaluation*, *deployment*, *experiments*, *experimental study/analysis*).
  Seções de *experimental procedure*, *design*, *setup* ou *protocol* continuam
  na metodologia.

A regra não usa uma lista de nomes da metodologia, que variam muito entre
artigos; ela se apoia nos nomes da fundamentação e dos resultados, que são
padronizados. O `make prepare` lista as seções escolhidas para cada artigo, o
que permite a conferência manual, e o arquivo de casos as registra.

### 5.2 Critérios de elegibilidade do parágrafo

Um parágrafo pode ser sorteado se, e somente se:

1. pertence à seção de metodologia (5.1);
2. tem entre 40 e 250 palavras;
3. não contém tabela, equação isolada ou lista de referências;
4. tem um parágrafo anterior e um seguinte no artigo (necessário para C1);
   fórmulas isoladas não contam como parágrafo;
5. não compartilha nenhuma sequência de 10 ou mais palavras consecutivas com o
   restante do artigo (controle de vazamento literal).

### 5.3 Sorteio

- Seed do sorteio: `20261210`.
- Para cada artigo, um parágrafo é sorteado de modo uniforme entre os elegíveis.
  O sorteio de cada artigo depende só da seed e do id do artigo; incluir ou
  retirar outros PDFs da pasta não muda a lacuna sorteada.
- Os artigos são considerados em uma ordem sorteada com a mesma seed. Um artigo
  sem parágrafo elegível é descartado e registrado, e o próximo da ordem entra
  no lugar, até completar N casos (ou acabarem os artigos).
- O resultado é gravado em `data/processed/cases.json` (local) e copiado para o
  manifesto da execução, com o artigo, a posição do parágrafo e o hash SHA-256
  de cada trecho removido. Os casos são conferidos manualmente antes da rodada
  final.

### 5.4 Formas de contexto

Em todas as formas, o trecho removido é substituído pelo marcador
`[MISSING_TEXT]`, no lugar original.

| Contexto | Conteúdo |
|---|---|
| C1: vizinhos | parágrafo anterior + marcador + parágrafo seguinte |
| C2: metodologia | seção de metodologia completa (5.1) com o marcador |
| C3: artigo completo | título, resumo, corpo com títulos de seção e legendas de figuras e tabelas, com o marcador; sem referências, agradecimentos, anexos e conteúdo de tabelas. Legendas com mais de 120 palavras são descartadas, pois em geral trazem células de tabela, algoritmos ou texto deslocado pela extração |

O tamanho de entrada de cada caso, em tokens, é registrado em todas as chamadas.

## 6. Reconstrução

### 6.1 Modelo e parâmetros

| Parâmetro | Valor |
|---|---|
| Execução | Ollama, local |
| Modelo | `qwen3:14b` (a confirmar; digest registrado no manifesto) |
| Temperatura | 0 |
| Seed | 42 |
| `num_ctx` | 32768 |
| `num_predict` | 1024 |
| Raciocínio (`think`) | desativado |
| Formato de saída | JSON `{"reconstruction": "..."}`, com schema |

### 6.2 Prompts

- Três templates em `prompts/reconstruction/` (`simple.txt`, `structured.txt`,
  `detailed.txt`), derivados dos prompts do projeto anterior, e uma mensagem de
  sistema comum (`system.txt`).
- Cada template tem um único campo, `$context`, que recebe a forma de contexto
  do caso. O texto do template é idêntico nas três formas de contexto.
- O texto é neutro quanto ao tipo de contexto ("o texto abaixo, de um artigo
  científico") e não envia título nem seção à parte: toda a informação vem do
  bloco de contexto.
- **Tamanho:** o prompt não informa o tamanho do trecho original, pois em uso
  real ele é desconhecido. Pede apenas um único parágrafo. O tamanho da resposta
  é medido (seção 7.2).
- O hash de cada template e da mensagem de sistema é registrado no manifesto da
  execução.

### 6.3 Piloto

Antes da rodada final, o piloto executa as 9 combinações no caso com o maior
contexto completo, o mais exigente em memória e tempo. Ele confirma que nenhuma
entrada é cortada (`prompt_eval_count` + `num_predict` ≤ `num_ctx`) e mede o
tempo por chamada. O protocolo é congelado depois do piloto.

### 6.4 Execução e registro

Cada execução grava uma pasta nova em `runs/<data-hora>_<tipo>/`, nunca editada
depois, com:

- `manifest.json`: commit do código, hashes da configuração, do protocolo e dos
  prompts, versão do Ollama, nome e digest do modelo, parâmetros e casos (com
  os hashes dos PDFs e dos trechos removidos);
- `calls.jsonl`: uma linha por tentativa de chamada (tempo total e durações do
  Ollama, tokens de entrada e de saída, tentativa, erro);
- `reconstructions.jsonl`: uma linha por combinação (reconstrução, validade,
  tamanho).

Nenhum desses arquivos guarda o texto do artigo ou do prompt, apenas hashes. Uma
execução interrompida pode ser retomada na mesma pasta, desde que configuração,
prompts, modelo e parâmetros não tenham mudado.

### 6.5 Validade das respostas

Uma resposta é **válida** se:

1. o JSON é válido e segue o schema;
2. a reconstrução não está vazia e não contém o marcador `[MISSING_TEXT]`;
3. a entrada não foi cortada: `prompt_eval_count` + `num_predict` ≤ `num_ctx`.

Erros técnicos (timeout, falha de conexão) permitem até 3 tentativas. Como a
temperatura é 0, uma resposta inválida não é repetida: ela é registrada como
inválida, recebe nota 0 em todos os critérios do juiz e é reportada à parte.

## 7. Avaliação

### 7.1 LLM juiz

- **Modelo:** `gemini-4-hydrogen`, via API do Gemini na camada gratuita
  (biblioteca oficial `google-genai`). É de família diferente do modelo avaliado
  (Qwen). Escolhido entre os modelos com cota gratuita na conta por ser da
  geração atual; os modelos com mais cota (Flash-Lite, Gemma 4 31B) são menos
  capazes. A versão retornada pela API é registrada em cada chamada.
- **Parâmetros:** temperatura 0, seed 42, nível de raciocínio padrão do modelo,
  até 16.384 tokens de saída (o limite inclui os tokens de raciocínio).
- **Entrada:** trecho original, parágrafos vizinhos (com o marcador) e as
  reconstruções válidas do caso, identificadas por letras (A a I), em ordem
  sorteada. O juiz não sabe qual combinação gerou cada reconstrução. Prompts em
  `prompts/judge/`.
- **Duas chamadas por caso:** a primeira em ordem sorteada (seed + caso) e a
  segunda na ordem inversa. Total: 10 casos × 2 = **20 chamadas**.
- **Saída:** JSON validado com schema (rótulos e notas restritos aos valores
  permitidos), com as notas de cada reconstrução, a melhor reconstrução e uma
  justificativa curta. Uma resposta fora do schema é repetida, até 3 tentativas,
  pois a API não garante determinismo. Erros do servidor (sobrecarga, 503/504)
  são repetidos com espera crescente (30 s a 5 min), até 6 vezes por avaliação,
  sem consumir essas tentativas.
- **Regra de substituição (pré-registrada):** se o `gemini-4-hydrogen` não
  concluir as 20 avaliações da rodada final, por cota diária ou erro, todas as
  suas avaliações são arquivadas sem análise (`make judge-discard`, que move os
  arquivos para uma subpasta da execução) e a avaliação inteira é refeita com o
  `gemini-3.5-flash-lite` (15 requisições por minuto, 500 por dia), com os mesmos
  prompts e parâmetros. Nunca se combinam avaliações de juízes diferentes.
- **Reconstruções inválidas** (seção 6.5) não são enviadas ao juiz e recebem nota
  0 em todos os critérios na análise.
- **Limites da API** (camada gratuita da conta): 5 requisições e 250 mil tokens
  por minuto, 20 requisições por dia. O programa espera para respeitar os limites
  por minuto e, ao atingir o limite diário, para e permite retomar a execução no
  dia seguinte (a cota reinicia à meia-noite do horário do Pacífico).
- **Uso dos dados:** nos termos da camada gratuita, o Google pode usar o conteúdo
  enviado (trechos curtos dos artigos e as reconstruções) para melhorar seus
  produtos. O artigo completo nunca é enviado ao juiz.
- **Registro:** `judge_manifest.json`, `judge_calls.jsonl` (uma linha por
  tentativa: tempo, tokens de entrada, de saída e de raciocínio, erros) e
  `judgments.jsonl` (notas já associadas a cada combinação), na pasta da execução.

| Critério | 0 | 1 | 2 |
|---|---|---|---|
| Cobertura | não recupera a ideia central do original | recupera parte | recupera a ideia central |
| Fidelidade | contradiz o original | imprecisões | sem contradição |
| Invenção | vários detalhes específicos ausentes do original | um detalhe | nenhum detalhe inventado |
| Função local | não se encaixa entre os vizinhos | encaixe parcial | cumpre a função do trecho |

Nota final de cada reconstrução: média das duas chamadas, por critério; nota
total de 0 a 8. Limitação: como o juiz não recebe o artigo, um detalhe correto
inferido de outra seção, mas ausente do original, conta como invenção.

### 7.2 Métricas lexicais

Em relação ao trecho original: token F1 e ROUGE-L F1 (texto em minúsculas,
tokenização por palavras, sem stemming) e **razão de tamanho** (palavras da
reconstrução ÷ palavras do original). Como o prompt não informa o tamanho, as
métricas lexicais são interpretadas junto com a razão de tamanho.

**Métricas exploratórias (acrescentadas após o congelamento, seção 10):**

- **Semelhança aproximada** (`fuzzy_ratio`, 0 a 1): `fuzz.ratio` da biblioteca
  RapidFuzz (distância de Levenshtein normalizada entre os textos inteiros, após
  minúsculas e remoção de pontuação). Tolera variações de forma (flexões, plural,
  grafia). Não se usa `token_set_ratio`, que dá nota máxima quando um texto
  contém o outro e favoreceria reconstruções mais longas.
- **Similaridade semântica** (`semantic_similarity`, −1 a 1): cosseno entre os
  embeddings da reconstrução e do original, gerados pelo modelo `bge-m3` no
  Ollama local. Mede proximidade de sentido, inclusive com sinônimos. Modelo e
  digest registrados em `metrics_manifest.json`.

Reconstruções inválidas recebem 0 nas duas.

### 7.3 Métricas operacionais (por chamada)

Modelo, prompt, contexto, tempo total, durações do Ollama (carga, leitura da
entrada, geração), tokens de entrada e de saída, tentativas e erros. Gravadas em
`runs/<run_id>/calls.jsonl`.

**Tempo de resposta** = duração total da chamada − tempo de carga do modelo. A
primeira chamada de uma execução inclui o carregamento do modelo na memória
(cerca de 20 s no piloto), que não faz parte da reconstrução.

## 8. Análise planejada

1. Tabela caso a caso: nota total do juiz nas 9 combinações.
2. Por combinação: média da nota total e de cada critério, número de vitórias,
   taxa de invenção (proporção com nota de invenção < 2), token F1, ROUGE-L,
   razão de tamanho, tempo médio e tokens de entrada médios.
3. Efeitos principais: médias por contexto (somando os prompts) e por prompt
   (somando os contextos).
4. Testes exploratórios: Friedman para o fator contexto e para o fator prompt
   (alfa = 0,05, sem correção para comparações múltiplas).
5. Consistência do juiz entre as duas ordens: proporção de notas idênticas por
   critério, diferença absoluta média e concordância na escolha da melhor.
6. Correlação de Spearman entre a nota do juiz e o token F1.
7. Gráficos: mapas de calor 3 × 3 de qualidade e de tempo, e barras de taxa de
   invenção por combinação.

## 9. Limitações conhecidas

- Amostra pequena (10 casos): resultados exploratórios.
- Avaliação apenas por LLM juiz, sem revisão humana.
- O juiz não avalia o suporte no artigo inteiro (seção 7.1).
- Um único modelo local; os resultados não se generalizam a outros modelos.
- Os artigos podem estar no pré-treinamento do modelo.
- Uma única execução por combinação: não mede a variação entre seeds.

## 10. Registro de alterações

| Data | Alteração | Motivo |
|---|---|---|
| 2026-12-10 | Rascunho inicial | — |
| 2026-12-11 | **Após o congelamento.** Limite de saída do juiz de 4.096 para 16.384 tokens; erros do servidor com espera crescente e tentativas próprias | Na rodada final, o raciocínio do juiz consumiu todo o limite de 4.096 tokens e cortou a resposta (7 das 9 respostas recebidas); metade das chamadas recebeu 503/504 por sobrecarga do serviço. Erro de configuração, independente dos resultados |
| 2026-12-11 | **Após o congelamento.** Métricas exploratórias: semelhança aproximada (RapidFuzz) e similaridade semântica (embeddings `bge-m3`) | Sugestão do orientador (método fuzzy) e limitação das métricas lexicais, que só reconhecem palavras idênticas; complementam as métricas pré-registradas sem substituí-las |
| 2026-12-11 | **Após o congelamento.** Aplicada a regra de substituição do juiz (7.1): avaliações do `gemini-4-hydrogen` arquivadas sem análise; avaliação refeita com o `gemini-3.5-flash-lite` | O `gemini-4-hydrogen` concluiu 2 de 20 avaliações antes de atingir a cota diária |
| 2026-12-10 | Entrada pela pasta `data/raw/`, sem manifesto manual; GROBID do zero via Docker | Decisão 0006 |
| 2026-12-10 | Regra automática da seção de metodologia | 5.1 indefinida no rascunho |
| 2026-12-10 | Caso do piloto (maior contexto) e registro de cada execução em `runs/` | Detalhamento da execução |
| 2026-12-10 | Regra de substituição do juiz pelo `gemini-3.5-flash-lite` e congelamento (versão 1) | Prazo: a rodada precisa terminar no mesmo dia e a cota do juiz principal não tem folga |
| 2026-12-10 | Juiz: `gemini-4-hydrogen`, com controle dos limites da camada gratuita | Comparação dos limites da conta; qualidade do juiz priorizada sobre o prazo |
| 2026-12-10 | Tempo de resposta exclui o tempo de carga do modelo | Piloto: a primeira chamada incluiu ~20 s de carregamento |
| 2026-12-10 | Prompts sem tamanho-alvo (um único parágrafo), sem título e seção à parte; razão de tamanho como métrica | Realismo: em uso real o tamanho é desconhecido; contexto de vizinhos não pode receber informação extra |
| 2026-12-10 | GROBID 0.9.0; título obtido na Crossref pelo DOI; descarte de legendas com mais de 120 palavras | Título trocado pelo nome do periódico em 6 de 10 artigos; legendas com conteúdo de tabela |
