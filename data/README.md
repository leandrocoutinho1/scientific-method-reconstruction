# Dados

Os artigos **não são versionados**, pois são protegidos por direitos autorais.

## Como usar

1. Coloque os PDFs dos artigos em `data/raw/`.
2. Rode o pipeline (`make all`). Todos os PDFs da pasta são processados; para
   usar só uma parte, passe um limite (ver `make help`).

Cada execução registra em `runs/<id>/manifest.json` o nome e o hash SHA-256 de
cada PDF usado, para que seja possível conferir se duas execuções usaram os
mesmos arquivos.

| Pasta | Conteúdo | Versionado |
|---|---|---|
| `raw/` | PDFs originais | não |
| `interim/` | saída bruta da extração (GROBID) | não |
| `processed/` | artigos normalizados, casos e contextos | não |

O conteúdo de `interim/` e `processed/` é regenerado pelo pipeline.

## Artigos usados no TCC

Periódico *Knowledge-Based Systems*. Alguns exigem acesso institucional (por
exemplo, Portal de Periódicos da CAPES).

| Título | Link |
|---|---|
| A fuzzy logic-driven machine learning framework for multi-class classification of students academic performance | https://doi.org/10.1016/j.knosys.2026.116158 |
| A novel method for the modeling of the state of health of lithium-ion cells using machine learning for practical applications | https://doi.org/10.1016/j.knosys.2021.106900 |
| A recommender system for component-based applications using machine learning techniques | https://doi.org/10.1016/j.knosys.2018.10.019 |
| Hand gesture recognition using temporal and spectral electromyography features and machine learning | https://doi.org/10.1016/j.knosys.2025.115256 |
| Interpretable machine learning for (n,p) reaction cross-sections: A bayesian-optimized neural network approach | https://doi.org/10.1016/j.knosys.2025.114773 |
| Mind your privacy: Privacy leakage through BCI applications using machine learning methods | https://doi.org/10.1016/j.knosys.2020.105932 |
| Operating condition invariant representation learning for machine prognostics | https://doi.org/10.1016/j.knosys.2025.114623 |
| Uncertainty guided oversampling: A classifier-specific approach for effective handling of class imbalance in machine learning | https://doi.org/10.1016/j.knosys.2026.115886 |
| Unveiling user activities on instant messaging platforms: A study of activity fingerprinting through traffic analysis and machine learning techniques | https://doi.org/10.1016/j.knosys.2026.115893 |
| Using machine learning in combinatorial optimization: Extraction of graph features for travelling salesman problem | https://doi.org/10.1016/j.knosys.2025.113216 |
