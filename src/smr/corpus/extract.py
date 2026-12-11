"""Extração: PDFs (data/raw) -> TEI (data/interim) -> JSON normalizado (data/processed).

Para cada artigo, data/interim guarda dois arquivos:
- <id>.tei.xml: saída bruta do GROBID;
- <id>.meta.json: hash do PDF, versão e parâmetros do GROBID, e resposta da
  Crossref. Serve de chave para o cache.
"""

import json
from pathlib import Path

from smr.corpus.crossref import CrossrefClient, CrossrefError
from smr.corpus.grobid import GrobidClient
from smr.corpus.inputs import PdfInput, list_pdfs
from smr.corpus.tei import article_text, parse_tei

CHARS_PER_TOKEN = 4  # estimativa grosseira; a contagem real vem do Ollama na reconstrução


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def extract_one(
    pdf: PdfInput, client: GrobidClient, grobid: dict, interim: Path
) -> tuple[str, dict]:
    """Devolve o TEI e o meta do artigo, reaproveitando o cache quando possível.

    O TEI é reaproveitado se o PDF, a versão e os parâmetros do GROBID não mudaram.
    A resposta da Crossref guardada no meta é mantida enquanto o PDF for o mesmo.
    """
    tei_path = interim / f"{pdf.article_id}.tei.xml"
    meta = _read_json(interim / f"{pdf.article_id}.meta.json") or {}
    same_pdf = meta.get("pdf_sha256") == pdf.sha256

    if tei_path.is_file() and same_pdf and meta.get("grobid") == grobid:
        return tei_path.read_text(encoding="utf-8"), meta

    tei = client.process_fulltext(pdf.path)
    tei_path.parent.mkdir(parents=True, exist_ok=True)
    tei_path.write_text(tei, encoding="utf-8")
    return tei, {
        "file": pdf.path.name,
        "pdf_sha256": pdf.sha256,
        "grobid": grobid,
        "crossref": meta.get("crossref") if same_pdf else None,
    }


def resolve_title(
    article: dict, meta: dict, crossref: CrossrefClient | None
) -> tuple[str | None, str | None]:
    """Escolhe o título: Crossref (pelo DOI) quando disponível; senão, o do GROBID.

    Atualiza meta["crossref"] quando faz uma consulta nova.
    """
    doi = article["doi"]
    cached = meta.get("crossref")
    record = cached if cached and cached.get("doi") == doi else None

    if record is None and crossref is not None and doi:
        try:
            found = crossref.lookup(doi)
        except CrossrefError as exc:
            print(f"    aviso: Crossref falhou para {doi}: {exc}", flush=True)
        else:
            if found is None:
                print(f"    aviso: DOI {doi} não encontrado na Crossref", flush=True)
            else:
                record = {"doi": doi, **found}
                meta["crossref"] = record

    if record and record.get("title"):
        return record["title"], "crossref"

    title = article["title"]
    journal = (record or {}).get("container_title")
    if title and journal and title.lower() == journal.lower():
        title = None
    return title, ("grobid" if title else None)


def summarize(article: dict) -> dict:
    text = article_text(article)
    paragraphs = sum(
        1 for s in article["sections"] for b in s["blocks"] if b["type"] == "paragraph"
    )
    return {
        "sections": len(article["sections"]),
        "paragraphs": paragraphs,
        "words": len(text.split()),
        "chars": len(text),
        "est_tokens": len(text) // CHARS_PER_TOKEN,
    }


def run_extraction(
    raw_dir: Path,
    interim: Path,
    processed: Path,
    client: GrobidClient,
    crossref: CrossrefClient | None = None,
) -> list:
    pdfs = list_pdfs(raw_dir)
    if not pdfs:
        raise FileNotFoundError(f"Nenhum PDF encontrado em {raw_dir}")

    client.check_alive()
    grobid = {"version": client.version(), "params": client.params}

    index = []
    for i, pdf in enumerate(pdfs, 1):
        print(f"[{i}/{len(pdfs)}] {pdf.path.name}", flush=True)
        tei, meta = extract_one(pdf, client, grobid, interim)
        article = parse_tei(tei)
        article["title"], title_source = resolve_title(article, meta, crossref)
        _write_json(interim / f"{pdf.article_id}.meta.json", meta)

        record = {
            "article_id": pdf.article_id,
            "file": pdf.path.name,
            "pdf_sha256": pdf.sha256,
            "grobid": grobid,
            "title_source": title_source,
            **article,
        }
        _write_json(processed / "articles" / f"{pdf.article_id}.json", record)
        index.append(
            {
                "article_id": pdf.article_id,
                "file": pdf.path.name,
                "pdf_sha256": pdf.sha256,
                "title_source": title_source,
                "captions_dropped": article["captions_dropped"],
                **summarize(article),
            }
        )

    _write_json(processed / "articles" / "index.json", {"grobid": grobid, "articles": index})
    return index


def format_index(index: list) -> str:
    header = (
        f"{'artigo':<45} {'título':>8} {'seções':>6} {'parágr.':>7} "
        f"{'leg.desc.':>9} {'palavras':>8} {'~tokens':>8}"
    )
    lines = [header, "-" * len(header)]
    for row in index:
        lines.append(
            f"{row['article_id'][:45]:<45} {row['title_source'] or '-':>8} "
            f"{row['sections']:>6} {row['paragraphs']:>7} {row['captions_dropped']:>9} "
            f"{row['words']:>8} {row['est_tokens']:>8}"
        )
    return "\n".join(lines)
