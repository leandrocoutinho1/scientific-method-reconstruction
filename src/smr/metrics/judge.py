"""Agregação das notas do juiz e consistência entre as duas ordens (seções 7.1 e 8)."""

from smr.judge.prompt import CRITERIA


def scores_by_combination(judgments: list[dict]) -> dict[tuple, dict[str, dict]]:
    """{(caso, contexto, prompt): {ordem: notas}}."""
    result: dict[tuple, dict[str, dict]] = {}
    for judgment in judgments:
        for score in judgment["scores"]:
            key = (judgment["case_id"], score["context"], score["prompt"])
            result.setdefault(key, {})[judgment["order"]] = score
    return result


def final_scores(orders: dict[str, dict] | None) -> dict:
    """Nota final por critério: média das ordens disponíveis; sem avaliação, nota 0."""
    if not orders:
        values = {c: 0.0 for c in CRITERIA}
        return values | {"judge_total": 0.0, "judge_orders": 0}
    values = {c: sum(o[c] for o in orders.values()) / len(orders) for c in CRITERIA}
    return values | {"judge_total": sum(values.values()), "judge_orders": len(orders)}


def best_counts(judgments: list[dict]) -> dict[tuple, int]:
    counts: dict[tuple, int] = {}
    for judgment in judgments:
        key = (judgment["case_id"], judgment["best"]["context"], judgment["best"]["prompt"])
        counts[key] = counts.get(key, 0) + 1
    return counts


def consistency(judgments: list[dict]) -> dict:
    """Concordância entre a ordem sorteada e a inversa."""
    pairs = [
        orders
        for orders in scores_by_combination(judgments).values()
        if {"forward", "reverse"} <= set(orders)
    ]
    per_criterion = {}
    for c in CRITERIA:
        diffs = [abs(o["forward"][c] - o["reverse"][c]) for o in pairs]
        per_criterion[c] = {
            "identical": sum(d == 0 for d in diffs),
            "identical_rate": sum(d == 0 for d in diffs) / len(diffs) if diffs else None,
            "mean_abs_diff": sum(diffs) / len(diffs) if diffs else None,
        }
    best = {}
    for judgment in judgments:
        best.setdefault(judgment["case_id"], {})[judgment["order"]] = judgment["best"]
    complete = [b for b in best.values() if {"forward", "reverse"} <= set(b)]
    agree = sum(b["forward"] == b["reverse"] for b in complete)
    return {
        "pairs": len(pairs),
        "criteria": per_criterion,
        "best_agreement": agree,
        "best_agreement_cases": len(complete),
        "best_agreement_rate": agree / len(complete) if complete else None,
    }
