"""Validação da resposta do juiz."""

import json

from smr.judge.prompt import CRITERIA


def validate_judgment(text: str, labels: list[str]) -> tuple[dict | None, str | None]:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None, "JSON inválido"
    if not isinstance(data, dict):
        return None, "JSON fora do schema"

    evaluations = data.get("evaluations")
    if not isinstance(evaluations, list):
        return None, "campo evaluations ausente"
    seen = [e.get("label") for e in evaluations if isinstance(e, dict)]
    if sorted(seen) != sorted(labels):
        return None, f"rótulos avaliados {sorted(seen)} diferentes de {labels}"
    for evaluation in evaluations:
        for criterion in CRITERIA:
            if evaluation.get(criterion) not in (0, 1, 2) or isinstance(
                evaluation.get(criterion), bool
            ):
                return None, f"nota inválida em {evaluation.get('label')}.{criterion}"
    if data.get("best") not in labels:
        return None, "melhor reconstrução inválida"
    if not isinstance(data.get("justification"), str):
        return None, "justificativa ausente"
    return data, None
