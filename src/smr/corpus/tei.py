"""Conversão do TEI do GROBID para a representação normalizada do artigo.

Mantém: título, resumo, seções do corpo (títulos, parágrafos e fórmulas, na
ordem) e legendas de figuras e tabelas. Descarta: referências, agradecimentos,
anexos (tudo o que está em <back>) e o conteúdo das tabelas.
"""

import re
import xml.etree.ElementTree as ET

NS = {"t": "http://www.tei-c.org/ns/1.0"}

# Legendas maiores que isto costumam trazer conteúdo de tabela, algoritmos ou
# texto do corpo extraído por engano pelo GROBID; são descartadas.
MAX_CAPTION_WORDS = 120
T = "{http://www.tei-c.org/ns/1.0}"


def clean_text(element: ET.Element) -> str:
    return re.sub(r"\s+", " ", "".join(element.itertext())).strip()


def _compact(text: str) -> str:
    return re.sub(r"\s+", "", text).lower()


def _blocks(div: ET.Element) -> list[dict]:
    blocks = []
    for child in div:
        if child.tag == f"{T}p":
            text = clean_text(child)
            if text:
                blocks.append({"type": "paragraph", "text": text})
        elif child.tag == f"{T}formula":
            text = clean_text(child)
            if text:
                blocks.append({"type": "formula", "text": text})
    return blocks


def _level(number: str | None) -> int | None:
    if not number:
        return None
    return len([part for part in number.strip(".").split(".") if part])


def _title(root: ET.Element) -> str | None:
    title = root.find(".//t:fileDesc/t:titleStmt/t:title", NS)
    journal = root.find(".//t:sourceDesc//t:monogr/t:title", NS)
    text = clean_text(title) if title is not None else ""
    journal_text = clean_text(journal) if journal is not None else ""
    # O GROBID às vezes devolve o nome do periódico como título do artigo.
    if not text or (journal_text and text.lower() == journal_text.lower()):
        return None
    return text


def _captions(body: ET.Element) -> tuple[list[dict], int]:
    captions, dropped = [], 0
    for figure in body.iter(f"{T}figure"):
        head = figure.find("t:head", NS)
        label = figure.find("t:label", NS)
        desc = figure.find("t:figDesc", NS)
        # Figuras sem título nem rótulo costumam ser rodapés da página
        # (direitos autorais, datas), não legendas.
        if head is None and label is None:
            continue
        head_text = clean_text(head) if head is not None else ""
        desc_text = clean_text(desc) if desc is not None else ""
        # Muitas vezes a descrição já começa com o rótulo ("Fig. 1."); evita repetir.
        if head_text and _compact(desc_text).startswith(_compact(head_text)):
            head_text = ""
        text = " ".join(p for p in (head_text, desc_text) if p)
        if not text:
            continue
        if len(text.split()) > MAX_CAPTION_WORDS:
            dropped += 1
            continue
        kind = "table" if figure.get("type") == "table" else "figure"
        captions.append({"type": kind, "text": text})
    return captions, dropped


def _doi(root: ET.Element) -> str | None:
    idno = root.find(".//t:sourceDesc/t:biblStruct/t:idno[@type='DOI']", NS)
    text = clean_text(idno) if idno is not None else ""
    return text.lower() or None


def parse_tei(xml_text: str) -> dict:
    root = ET.fromstring(xml_text)
    abstract = root.find(".//t:profileDesc/t:abstract", NS)
    abstract_paragraphs = (
        [clean_text(p) for p in abstract.iter(f"{T}p") if clean_text(p)]
        if abstract is not None
        else []
    )

    body = root.find(".//t:text/t:body", NS)
    sections = []
    if body is not None:
        for div in body.findall("t:div", NS):
            head = div.find("t:head", NS)
            number = head.get("n") if head is not None else None
            sections.append(
                {
                    "number": number,
                    "level": _level(number),
                    "title": clean_text(head) if head is not None else None,
                    "blocks": _blocks(div),
                }
            )

    captions, dropped = _captions(body) if body is not None else ([], 0)
    return {
        "doi": _doi(root),
        "title": _title(root),
        "abstract": abstract_paragraphs,
        "sections": sections,
        "captions": captions,
        "captions_dropped": dropped,
    }


def article_text(article: dict) -> str:
    """Texto completo (forma C3 do protocolo), sem o marcador de lacuna."""
    parts = []
    if article["title"]:
        parts.append(article["title"])
    if article["abstract"]:
        parts.append("Abstract\n" + "\n\n".join(article["abstract"]))
    for section in article["sections"]:
        heading = " ".join(p for p in (section["number"], section["title"]) if p)
        body = "\n\n".join(block["text"] for block in section["blocks"])
        parts.append("\n".join(p for p in (heading, body) if p))
    if article["captions"]:
        parts.append("\n".join(c["text"] for c in article["captions"]))
    return "\n\n".join(p for p in parts if p)
