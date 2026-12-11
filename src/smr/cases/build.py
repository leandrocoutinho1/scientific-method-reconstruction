"""Elegibilidade, sorteio das lacunas e montagem das três formas de contexto."""

import hashlib
import random
import re
from dataclasses import dataclass

from smr.corpus.render import MARKER, estimate_tokens, render_article, section_heading


@dataclass(frozen=True)
class EligibilityRules:
    min_words: int = 40
    max_words: int = 250
    leakage_ngram: int = 10  # tamanho da sequência de palavras que caracteriza vazamento


@dataclass(frozen=True)
class Paragraph:
    position: int  # posição entre todos os parágrafos do artigo, em ordem
    section_index: int
    block_index: int
    text: str


def paragraphs(article: dict) -> list[Paragraph]:
    result = []
    for si, section in enumerate(article["sections"]):
        for bi, block in enumerate(section["blocks"]):
            if block["type"] == "paragraph":
                result.append(Paragraph(len(result), si, bi, block["text"]))
    return result


def _words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def longest_shared_run(text: str, other: str, limit: int) -> int:
    """Maior sequência de palavras consecutivas (até `limit`) de `text` presente em `other`."""
    words, other_words = _words(text), _words(other)
    for n in range(min(limit, len(words)), 0, -1):
        grams = {tuple(other_words[i : i + n]) for i in range(len(other_words) - n + 1)}
        if any(tuple(words[i : i + n]) in grams for i in range(len(words) - n + 1)):
            return n
    return 0


def full_context(article: dict, paragraph: Paragraph) -> str:
    return render_article(article, gap=(paragraph.section_index, paragraph.block_index))


def eligible_paragraphs(
    article: dict, methods: list[int], rules: EligibilityRules
) -> list[tuple[Paragraph, int]]:
    """Parágrafos elegíveis, com a maior sequência de palavras compartilhada com o resto."""
    allp = paragraphs(article)
    methods_set = set(methods)
    result = []
    for p in allp:
        if p.section_index not in methods_set:
            continue
        if not rules.min_words <= len(p.text.split()) <= rules.max_words:
            continue
        if p.position == 0 or p.position == len(allp) - 1:
            continue
        shared = longest_shared_run(p.text, full_context(article, p), rules.leakage_ngram)
        if shared >= rules.leakage_ngram:
            continue
        result.append((p, shared))
    return result


def build_contexts(article: dict, methods: list[int], paragraph: Paragraph) -> dict:
    allp = paragraphs(article)
    before, after = allp[paragraph.position - 1], allp[paragraph.position + 1]
    gap = (paragraph.section_index, paragraph.block_index)
    texts = {
        "neighbors": f"{before.text}\n\n{MARKER}\n\n{after.text}",
        "methods": render_article(article, section_indexes=methods, gap=gap, front_matter=False),
        "full": render_article(article, gap=gap),
    }
    return {
        name: {"text": text, "words": len(text.split()), "est_tokens": estimate_tokens(text)}
        for name, text in texts.items()
    }


def article_order(article_ids: list[str], seed: int) -> list[str]:
    order = sorted(article_ids)
    random.Random(seed).shuffle(order)
    return order


def choose_paragraph(candidates: list, seed: int, article_id: str):
    """Sorteio por artigo: depende só da seed e do artigo, não dos demais PDFs da pasta."""
    return random.Random(f"{seed}:{article_id}").choice(candidates)


def build_cases(
    articles: dict[str, dict],
    methods_by_article: dict[str, list[int]],
    seed: int,
    limit: int | None,
    rules: EligibilityRules,
) -> tuple[list[dict], list[dict]]:
    """Devolve (casos, artigos descartados)."""
    cases, discarded = [], []
    for article_id in article_order(list(articles), seed):
        if limit is not None and len(cases) >= limit:
            break
        article = articles[article_id]
        methods = methods_by_article[article_id]
        if not methods:
            discarded.append({"article_id": article_id, "reason": "metodologia não identificada"})
            continue
        candidates = eligible_paragraphs(article, methods, rules)
        if not candidates:
            discarded.append({"article_id": article_id, "reason": "nenhum parágrafo elegível"})
            continue

        paragraph, shared = choose_paragraph(candidates, seed, article_id)
        top_titles = [
            section_heading(article["sections"][i])
            for i in methods
            if article["sections"][i]["level"] == 1
        ]
        cases.append(
            {
                "case_id": article_id,
                "article_id": article_id,
                "pdf_sha256": article["pdf_sha256"],
                "seed": seed,
                "methods_sections": top_titles,
                "eligible_paragraphs": len(candidates),
                "gap": {
                    "paragraph_position": paragraph.position,
                    "section": section_heading(article["sections"][paragraph.section_index]),
                    "section_index": paragraph.section_index,
                    "block_index": paragraph.block_index,
                    "words": len(paragraph.text.split()),
                    "sha256": hashlib.sha256(paragraph.text.encode("utf-8")).hexdigest(),
                    "longest_shared_run": shared,
                },
                "removed_text": paragraph.text,
                "contexts": build_contexts(article, methods, paragraph),
            }
        )
    return cases, discarded
