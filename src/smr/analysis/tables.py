"""Tabelas e testes da análise planejada (seção 8 do protocolo).

Tudo é calculado a partir de runs/<execução>/metrics.csv e judge_consistency.json.
"""

import csv
import json
from pathlib import Path
from statistics import mean

from scipy import stats

CONTEXTS = ("neighbors", "methods", "full")
PROMPTS = ("simple", "structured", "detailed")
CONTEXT_LABELS = {"neighbors": "Vizinhos", "methods": "Metodologia", "full": "Artigo completo"}
PROMPT_LABELS = {"simple": "Simples", "structured": "Estruturado", "detailed": "Detalhado"}
CRITERIA = ("coverage", "fidelity", "invention", "local_function")
CRITERIA_LABELS = {
    "coverage": "Cobertura",
    "fidelity": "Fidelidade",
    "invention": "Invenção",
    "local_function": "Função local",
}
NUMERIC = (
    "original_words",
    "reconstruction_words",
    "length_ratio",
    "token_precision",
    "token_recall",
    "token_f1",
    "rouge_l_f1",
    "fuzzy_ratio",
    "semantic_similarity",
    "input_tokens",
    "output_tokens",
    "response_time_s",
    *CRITERIA,
    "judge_total",
    "judge_orders",
    "best_count",
)
# Métricas comparadas entre os fatores (as duas últimas são exploratórias).
OUTCOMES = {
    "judge_total": "Nota do juiz (0–8)",
    "token_f1": "Token F1",
    "rouge_l_f1": "ROUGE-L F1",
    "semantic_similarity": "Similaridade semântica",
    "fuzzy_ratio": "Semelhança aproximada",
}


def load_rows(run_dir: Path) -> list[dict]:
    with (run_dir / "metrics.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for row in rows:
        for key in NUMERIC:
            value = row.get(key, "")
            row[key] = float(value) if value not in ("", None) else None
    return rows


def _mean(values) -> float | None:
    values = [v for v in values if v is not None]
    return mean(values) if values else None


def by_combination(rows: list[dict]) -> list[dict]:
    result = []
    for context in CONTEXTS:
        for prompt in PROMPTS:
            g = [r for r in rows if r["context"] == context and r["prompt"] == prompt]
            if not g:
                continue
            result.append(
                {
                    "context": context,
                    "prompt": prompt,
                    "n": len(g),
                    "valid": sum(r["status"] == "valid" for r in g),
                    "judge_total": _mean(r["judge_total"] for r in g),
                    **{c: _mean(r[c] for r in g) for c in CRITERIA},
                    "wins": int(sum(r["best_count"] for r in g)),
                    # Taxa de invenção: proporção com nota final de invenção < 2.
                    "invention_rate": sum(r["invention"] < 2 for r in g) / len(g),
                    "token_f1": _mean(r["token_f1"] for r in g),
                    "rouge_l_f1": _mean(r["rouge_l_f1"] for r in g),
                    "fuzzy_ratio": _mean(r["fuzzy_ratio"] for r in g),
                    "semantic_similarity": _mean(r["semantic_similarity"] for r in g),
                    "length_ratio": _mean(r["length_ratio"] for r in g),
                    "response_time_s": _mean(r["response_time_s"] for r in g),
                    "input_tokens": _mean(r["input_tokens"] for r in g),
                }
            )
    return result


def main_effects(rows: list[dict]) -> dict[str, list[dict]]:
    """Médias por contexto (somando os prompts) e por prompt (somando os contextos)."""
    effects = {}
    for factor, levels in (("context", CONTEXTS), ("prompt", PROMPTS)):
        effects[factor] = [
            {
                "level": level,
                **{m: _mean(r[m] for r in rows if r[factor] == level) for m in OUTCOMES},
                "response_time_s": _mean(r["response_time_s"] for r in rows if r[factor] == level),
            }
            for level in levels
        ]
    return effects


def case_matrix(rows: list[dict], metric: str, factor: str) -> tuple[list[str], list[list[float]]]:
    """Matriz caso x nível do fator, com a média dos níveis do outro fator."""
    levels = CONTEXTS if factor == "context" else PROMPTS
    cases = sorted({r["case_id"] for r in rows})
    matrix = []
    for case in cases:
        matrix.append(
            [
                _mean(r[metric] for r in rows if r["case_id"] == case and r[factor] == level)
                for level in levels
            ]
        )
    return cases, matrix


def friedman_tests(rows: list[dict]) -> list[dict]:
    """Teste de Friedman por fator e métrica (exploratório, alfa = 0,05, sem correção)."""
    results = []
    for metric in OUTCOMES:
        for factor in ("context", "prompt"):
            cases, matrix = case_matrix(rows, metric, factor)
            complete = [row for row in matrix if all(v is not None for v in row)]
            if len(complete) < 3:
                continue
            statistic, p_value = stats.friedmanchisquare(*zip(*complete, strict=True))
            results.append(
                {
                    "metric": metric,
                    "factor": factor,
                    "n_cases": len(complete),
                    "chi2": float(statistic),
                    "p_value": float(p_value),
                    "significant": bool(p_value < 0.05),
                }
            )
    return results


def spearman_tests(rows: list[dict]) -> list[dict]:
    """Correlação de Spearman entre a nota do juiz e as demais métricas (90 reconstruções)."""
    results = []
    for metric in ("token_f1", "rouge_l_f1", "semantic_similarity", "fuzzy_ratio"):
        pairs = [
            (r["judge_total"], r[metric])
            for r in rows
            if r["judge_total"] is not None and r[metric] is not None
        ]
        if len(pairs) < 3 or len({b for _, b in pairs}) < 2 or len({a for a, _ in pairs}) < 2:
            continue  # correlação indefinida com menos de 3 pares ou valores constantes
        rho, p_value = stats.spearmanr(*zip(*pairs, strict=True))
        results.append(
            {"metric": metric, "n": len(pairs), "rho": float(rho), "p_value": float(p_value)}
        )
    return results


def per_case(rows: list[dict]) -> list[dict]:
    """Nota do juiz de cada caso nas 9 combinações."""
    result = []
    for case in sorted({r["case_id"] for r in rows}):
        entry = {"case_id": case}
        for r in rows:
            if r["case_id"] == case:
                entry[f"{r['context']}|{r['prompt']}"] = r["judge_total"]
        result.append(entry)
    return result


def load_consistency(run_dir: Path) -> dict:
    return json.loads((run_dir / "judge_consistency.json").read_text(encoding="utf-8"))
