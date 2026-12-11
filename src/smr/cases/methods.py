"""Identificação da seção de metodologia de um artigo normalizado.

Regra automática (só olha as seções de nível 1; as subseções acompanham a seção):
- início: a primeira seção que não é de fundamentação (introdução, trabalhos
  relacionados, revisão de literatura, background, preliminares);
- fim: antes da primeira seção de resultados, discussão, conclusão, avaliação,
  implantação ou experimentos/estudo experimental. Seções de procedimento,
  desenho ou configuração experimental continuam na metodologia.

As listas de palavras abaixo são o único ponto a ajustar se um artigo usar um
título de fundamentação ou de resultados que não esteja previsto.
"""

import re

BACKGROUND = re.compile(
    r"introduc|related work|literature|background|preliminar|state of the art", re.I
)
END = re.compile(
    r"result|discussion|conclusion|evaluation|deploy|\bexperiments\b"
    r"|experimental (study|studies|analysis|evaluation)",
    re.I,
)
EXPERIMENTAL_METHOD = re.compile(r"experimental (procedure|design|setup|protocol)", re.I)


def _is_end(title: str | None) -> bool:
    title = title or ""
    return bool(END.search(title)) and not EXPERIMENTAL_METHOD.search(title)


def _top_level(sections: list[dict]) -> list[int]:
    return [i for i, s in enumerate(sections) if s["level"] == 1]


def _expand(sections: list[dict], tops: list[int]) -> list[int]:
    """Índices das seções de nível 1 escolhidas e de tudo o que vem abaixo delas."""
    all_tops = _top_level(sections)
    indexes = []
    for top in tops:
        following = [t for t in all_tops if t > top]
        stop = following[0] if following else len(sections)
        indexes.extend(range(top, stop))
    return indexes


def auto_methods_sections(sections: list[dict]) -> list[int]:
    tops = _top_level(sections)
    start = next((i for i in tops if not BACKGROUND.search(sections[i]["title"] or "")), None)
    if start is None or _is_end(sections[start]["title"]):
        return []
    chosen = []
    for i in tops:
        if i < start:
            continue
        if i > start and _is_end(sections[i]["title"]):
            break
        chosen.append(i)
    return _expand(sections, chosen)


def methods_sections(article: dict) -> list[int]:
    """Índices das seções que formam a metodologia do artigo (vazio se não identificada)."""
    return auto_methods_sections(article["sections"])
