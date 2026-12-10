# Dados

Os artigos usados no experimento **não são versionados**, pois são protegidos
por direitos autorais. Para reproduzir o experimento:

1. Obtenha os PDFs listados em `manifest.csv` (pelo DOI).
2. Coloque-os em `data/raw/` com exatamente o nome indicado no manifesto.
3. Rode `make verify-data` para conferir os hashes SHA-256.

| Pasta / arquivo | Conteúdo | Versionado |
|---|---|---|
| `manifest.csv` | arquivo, DOI, licença e SHA-256 de cada artigo | sim |
| `cases.json` | casos sorteados: artigo, parágrafo removido, hash do trecho, seed | sim |
| `raw/` | PDFs originais | não |
| `interim/` | saída bruta da extração (GROBID) | não |
| `processed/` | artigos normalizados e contextos de cada caso | não |

O conteúdo de `interim/` e `processed/` é regenerado com `make prepare`.
