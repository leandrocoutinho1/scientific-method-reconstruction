"""Montagem da entrada do juiz: trecho original, contexto local e reconstruções anônimas."""

import random
import string
from pathlib import Path
from string import Template

from smr.reconstruction.prompts import PromptTemplate

CRITERIA = ("coverage", "fidelity", "invention", "local_function")
ORDERS = ("forward", "reverse")


def load_judge_prompts(folder: Path) -> tuple[PromptTemplate, PromptTemplate]:
    judge = PromptTemplate("judge", (folder / "judge.txt").read_text(encoding="utf-8"))
    system = PromptTemplate(
        "judge_system", (folder / "system.txt").read_text(encoding="utf-8").strip()
    )
    return judge, system


def judge_order(combos: list[tuple[str, str]], seed: int, case_id: str, order: str) -> list:
    """Ordem sorteada (forward) ou a inversa dela (reverse); depende só da seed e do caso."""
    shuffled = sorted(combos)
    random.Random(f"{seed}:{case_id}:judge").shuffle(shuffled)
    return shuffled if order == "forward" else list(reversed(shuffled))


def labels_for(n: int) -> list[str]:
    return list(string.ascii_uppercase[:n])


def build_judge_input(
    template: PromptTemplate, original: str, local_context: str, texts: list[str]
) -> tuple[str, list[str]]:
    labels = labels_for(len(texts))
    block = "\n\n".join(
        f'<reconstruction label="{label}">\n{text}\n</reconstruction>'
        for label, text in zip(labels, texts, strict=True)
    )
    user = Template(template.text).substitute(
        original=original,
        local_context=local_context,
        reconstructions=block,
        labels=", ".join(labels),
    )
    return user, labels


def response_schema(labels: list[str]) -> dict:
    score = {"type": "integer", "enum": [0, 1, 2]}
    return {
        "type": "object",
        "properties": {
            "evaluations": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"label": {"type": "string", "enum": labels}}
                    | {c: score for c in CRITERIA},
                    "required": ["label", *CRITERIA],
                },
            },
            "best": {"type": "string", "enum": labels},
            "justification": {"type": "string"},
        },
        "required": ["evaluations", "best", "justification"],
    }
