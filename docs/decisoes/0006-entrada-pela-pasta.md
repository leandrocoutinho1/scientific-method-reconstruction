# 0006 - Entrada pelos PDFs da pasta, sem manifesto manual

- Data: 2026-12-10
- Status: aceita
- Substitui em parte: 0004

## Contexto
A decisão 0004 previa um manifesto mantido à mão (`data/manifest.csv`), com os
hashes dos artigos, e um comando `verify-data`. A premissa do programa, porém, é
que qualquer pessoa possa rodá-lo com os artigos que colocar na pasta.

## Decisão
- O programa processa todos os PDFs de `data/raw/`; com `--limit N`, sorteia N
  com a seed do experimento.
- Não há manifesto manual nem `verify-data`. Cada execução registra
  automaticamente, no seu `runs/<id>/manifest.json`, o nome e o hash SHA-256 de
  cada PDF usado e os casos sorteados.
- A extração é feita do zero com GROBID via Docker, em versão fixa, sem
  reaproveitar saídas do projeto anterior.
- A lista dos artigos usados no TCC fica em `data/README.md`, apenas como
  documentação.

## Consequências
Rodar com outros artigos não exige cadastro. A reprodutibilidade do TCC passa a
depender do registro automático de cada execução, que é versionado em `runs/`.
