# 0004 - Artigos e textos derivados fora do git

- Data: 2026-12-10
- Status: substituída em parte por 0006 (manifesto manual e `verify-data` removidos)

## Contexto
Dos 10 artigos, apenas 3 têm licença aberta; os demais são protegidos por
direitos autorais. O texto extraído e os contextos completos reproduzem o artigo.

## Decisão
PDFs, saídas do GROBID e textos processados ficam apenas na máquina local. O git
guarda o manifesto (arquivo, DOI, licença, SHA-256) e a definição dos casos com
hashes. Os logs guardam o hash do prompt, não o prompt com o artigo.

## Consequências
Quem clona o repositório precisa obter os PDFs pelo DOI; `make verify-data`
garante que são os mesmos arquivos.
