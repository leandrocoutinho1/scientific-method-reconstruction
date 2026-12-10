# 0002 - Reconstrução apenas com modelo local (Ollama)

- Data: 2026-12-10
- Status: aceita

## Contexto
O artigo completo tem de 5 mil a 19 mil tokens. A camada gratuita das APIs
externas tem limites diários baixos, não garante determinismo e pode usar o
conteúdo enviado para melhorar os produtos do provedor.

## Decisão
Todas as reconstruções são feitas por um único modelo local via Ollama. A
comparação com um LLM externo foi descartada.

## Consequências
Custo apenas computacional, reprodutibilidade com temperatura 0 e seed fixa, e
os artigos não saem da máquina. Os resultados não se generalizam a modelos
comerciais.
