# 0003 - Avaliação por LLM juiz sem revisão humana

- Data: 2026-12-10
- Status: aceita

## Contexto
Métricas lexicais medem sobreposição de palavras, não se a reconstrução recupera
a ideia ou inventa detalhes. Não há revisão humana disponível.

## Decisão
Um modelo de família diferente da do modelo avaliado recebe o trecho original,
os parágrafos vizinhos e as 9 reconstruções do caso, anônimas e em ordem
sorteada, e dá notas de 0 a 2 em cobertura, fidelidade, invenção e função local.
Cada caso é avaliado duas vezes, com a ordem invertida, para medir a
consistência do juiz.

## Consequências
São 20 chamadas no total, compatíveis com a camada gratuita. Como o juiz não
recebe o artigo, detalhes corretos ausentes do original contam como invenção.
