# scientific-method-reconstruction

Trabalho de Conclusão de Curso: reconstrução de trechos removidos da
metodologia de artigos científicos com um modelo de linguagem local.

O modelo recebe o artigo com um trecho removido e marcado, e deve reconstruir
esse trecho. O experimento compara **3 formas de contexto** (parágrafos
vizinhos, metodologia, artigo completo) com **3 prompts**, e as reconstruções
são avaliadas por um LLM juiz e por métricas lexicais. O desenho completo está
em [`PROTOCOLO.md`](PROTOCOLO.md).

## Requisitos

- Python 3.12 ou superior
- [Ollama](https://ollama.com) com o modelo definido em `config/experiment.yaml`
- Docker (para o GROBID)
- Acesso à internet (o título dos artigos é obtido na Crossref). Em redes que
  inspecionam HTTPS, o programa usa os certificados do sistema operacional
  (pacote `truststore`)
- Chave da API do juiz (ver `.env.example`)

## Como rodar

```bash
make setup          # cria .venv e instala o projeto
cp .env.example .env
# coloque os PDFs em data/raw/ (ver data/README.md)
# o GROBID roda via Docker: é preciso ter o Docker instalado
make all            # prepare + run + analyze
```

`make help` lista todas as etapas.

## Estrutura

```text
config/      parâmetros do experimento (fonte única)
data/        PDFs de entrada e dados derivados (apenas locais, fora do git)
prompts/     templates de reconstrução e do juiz
src/smr/     código (pacote Python)
tests/       testes
runs/        saídas de cada execução, nunca editadas depois de gravadas
analysis/    tabelas e gráficos gerados
docs/        arquitetura e registro de decisões
```

O histórico do projeto anterior está em `scientific-method-reconstruction-legacy`.
