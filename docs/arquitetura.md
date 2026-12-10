# Arquitetura

```text
data/raw (PDFs)
  -> verify-data   confere hashes contra data/manifest.csv
  -> prepare       extração (data/interim) -> normalização e casos (data/processed, data/cases.json)
  -> run           reconstrução (9 combinações por caso) -> juiz -> métricas
  -> analyze       tabelas e gráficos (analysis/)
```

Cada execução de `run` grava em uma pasta nova `runs/<timestamp>_<nome>/`, que
não é editada depois de gravada. Todos os parâmetros vêm de
`config/experiment.yaml`, e o manifesto de cada execução registra os hashes da
configuração, dos prompts, dos casos e do protocolo.

| Módulo (`src/smr/`) | Responsabilidade |
|---|---|
| `corpus/` | verificação dos PDFs, extração e normalização dos artigos |
| `cases/` | elegibilidade, sorteio das lacunas, versões de contexto, vazamento |
| `llm/` | clientes de modelos, novas tentativas, log JSONL, schemas de resposta |
| `reconstruction/` | execução das combinações prompt x contexto |
| `judge/` | anonimização, ordens, chamada ao juiz e validação |
| `metrics/` | métricas lexicais (token F1, ROUGE-L) |
| `analysis/` | agregação, tabelas e gráficos |
