"""Métricas lexicais entre a reconstrução e o trecho original (seção 7.2 do protocolo).

Texto em minúsculas, tokenização por palavras (\\w+), sem stemming.
"""

import re
from collections import Counter

from rapidfuzz import fuzz, utils


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def _prf(overlap: int, n_candidate: int, n_reference: int) -> dict[str, float]:
    precision = overlap / n_candidate if n_candidate else 0.0
    recall = overlap / n_reference if n_reference else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": precision, "recall": recall, "f1": f1}


def token_f1(candidate: str, reference: str) -> dict[str, float]:
    """Precisão, revocação e F1 sobre os tokens em comum (contagem com repetição)."""
    cand, ref = Counter(tokenize(candidate)), Counter(tokenize(reference))
    overlap = sum((cand & ref).values())
    return _prf(overlap, sum(cand.values()), sum(ref.values()))


def lcs_length(a: list[str], b: list[str]) -> int:
    previous = [0] * (len(b) + 1)
    for x in a:
        current = [0]
        for j, y in enumerate(b, 1):
            current.append(previous[j - 1] + 1 if x == y else max(previous[j], current[j - 1]))
        previous = current
    return previous[-1]


def rouge_l(candidate: str, reference: str) -> dict[str, float]:
    """ROUGE-L: F1 da maior subsequência comum de tokens."""
    cand, ref = tokenize(candidate), tokenize(reference)
    return _prf(lcs_length(cand, ref), len(cand), len(ref))


def fuzzy_ratio(candidate: str, reference: str) -> float:
    """Semelhança aproximada (0 a 1) pela distância de edição entre os textos inteiros.

    Usa fuzz.ratio da RapidFuzz (Levenshtein normalizado), após minúsculas e
    remoção de pontuação. Não usa token_set_ratio, que dá nota máxima quando um
    texto contém o outro e favoreceria reconstruções mais longas.
    """
    return fuzz.ratio(candidate, reference, processor=utils.default_process) / 100


def length_ratio(candidate: str, reference: str) -> float:
    """Palavras da reconstrução ÷ palavras do original."""
    n_ref = len(reference.split())
    return len(candidate.split()) / n_ref if n_ref else 0.0
