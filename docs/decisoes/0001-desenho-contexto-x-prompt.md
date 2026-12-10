# 0001 - Desenho 3 × 3: contexto × prompt

- Data: 2026-12-10
- Status: aceita

## Contexto
No projeto anterior, o modelo recebia apenas contexto local em torno da lacuna.
Quatro prompts foram comparados e nenhum foi claramente superior; a conclusão foi
que o limite estava na informação disponível no contexto, não no prompt.

## Decisão
Comparar 3 formas de contexto (parágrafos vizinhos, metodologia, artigo completo)
com 3 prompts (simples, estruturado, detalhado), em 10 artigos com 1 lacuna
cada, totalizando 90 reconstruções. Lacunas sorteadas do zero com seed.

## Consequências
Permite testar se mais contexto melhora a reconstrução e se o efeito depende do
prompt. Com 10 casos, o estudo é exploratório.
