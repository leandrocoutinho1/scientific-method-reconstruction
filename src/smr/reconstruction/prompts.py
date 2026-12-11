"""Templates de reconstrução e montagem do prompt de cada combinação contexto x prompt.

Cada template tem um único campo, $context, que recebe uma das três formas de
contexto do caso. O texto do template é o mesmo nas três formas.
"""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from string import Template

from smr.corpus.render import MARKER

PROMPT_NAMES = ("simple", "structured", "detailed")
CONTEXT_NAMES = ("neighbors", "methods", "full")
PLACEHOLDER = re.compile(r"\$(?:\{(\w+)\}|(\w+))")


@dataclass(frozen=True)
class PromptTemplate:
    name: str
    text: str

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.text.encode("utf-8")).hexdigest()

    def render(self, context: str) -> str:
        if context.count(MARKER) != 1:
            raise ValueError(f"O contexto deve conter o marcador {MARKER} exatamente uma vez")
        return Template(self.text).substitute(context=context)


def _placeholders(text: str) -> set[str]:
    return {a or b for a, b in PLACEHOLDER.findall(text)}


def load_prompts(folder: Path) -> dict[str, PromptTemplate]:
    prompts = {}
    for name in PROMPT_NAMES:
        text = (folder / f"{name}.txt").read_text(encoding="utf-8")
        found = _placeholders(text)
        if found != {"context"}:
            raise ValueError(
                f"{name}.txt deve ter só o campo $context, encontrado: {sorted(found)}"
            )
        prompts[name] = PromptTemplate(name, text)
    return prompts


def load_system_prompt(folder: Path) -> PromptTemplate:
    return PromptTemplate("system", (folder / "system.txt").read_text(encoding="utf-8").strip())


def combinations() -> list[tuple[str, str]]:
    """As 9 combinações (contexto, prompt), em ordem fixa."""
    return [(context, prompt) for context in CONTEXT_NAMES for prompt in PROMPT_NAMES]
