"""Cálculo das métricas de uma execução, a partir dos seus arquivos e dos casos locais.

Grava na pasta da execução (arquivos derivados, recalculáveis):
- metrics.csv: uma linha por combinação (caso x contexto x prompt);
- judge_consistency.json: concordância do juiz entre as duas ordens.
"""

import csv
import hashlib
import json
from pathlib import Path

from smr.judge.prompt import CRITERIA
from smr.metrics.judge import best_counts, consistency, final_scores, scores_by_combination
from smr.metrics.lexical import length_ratio, rouge_l, token_f1
from smr.runs import read_jsonl, write_json

COLUMNS = [
    "case_id",
    "context",
    "prompt",
    "status",
    "original_words",
    "reconstruction_words",
    "length_ratio",
    "token_precision",
    "token_recall",
    "token_f1",
    "rouge_l_f1",
    "input_tokens",
    "output_tokens",
    "response_time_s",
    *CRITERIA,
    "judge_total",
    "judge_orders",
    "best_count",
]


def response_times(calls: list[dict]) -> dict[tuple, float | None]:
    """Tempo de resposta da última chamada que obteve resposta: total − carga do modelo."""
    times = {}
    for call in calls:
        if call.get("status") not in ("valid", "invalid") or call.get("total_duration_s") is None:
            continue
        load = call.get("load_duration_s") or 0.0
        times[(call["case_id"], call["context"], call["prompt"])] = round(
            call["total_duration_s"] - load, 3
        )
    return times


def latest(records: list[dict], keys: tuple[str, ...]) -> list[dict]:
    result = {}
    for record in records:
        result[tuple(record[k] for k in keys)] = record
    return list(result.values())


def load_removed_texts(manifest: dict, cases_dir: Path) -> dict[str, str]:
    """Trechos originais (locais, fora do git), conferidos pelo hash do manifesto."""
    texts = {}
    for case in manifest["cases"]:
        path = cases_dir / f"{case['case_id']}.json"
        if not path.is_file():
            raise FileNotFoundError(f"Caso {case['case_id']} não encontrado em {cases_dir}")
        text = json.loads(path.read_text(encoding="utf-8"))["removed_text"]
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != case["gap_sha256"]:
            raise ValueError(f"O trecho de {case['case_id']} não corresponde ao da execução")
        texts[case["case_id"]] = text
    return texts


def compute_metrics(run_dir: Path, cases_dir: Path) -> list[dict]:
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    originals = load_removed_texts(manifest, cases_dir)
    reconstructions = latest(
        read_jsonl(run_dir / "reconstructions.jsonl"), ("case_id", "context", "prompt")
    )
    times = response_times(read_jsonl(run_dir / "calls.jsonl"))
    judgments = latest(read_jsonl(run_dir / "judgments.jsonl"), ("case_id", "order"))
    judged = scores_by_combination(judgments)
    bests = best_counts(judgments)

    rows = []
    for r in sorted(reconstructions, key=lambda r: (r["case_id"], r["context"], r["prompt"])):
        key = (r["case_id"], r["context"], r["prompt"])
        original = originals[r["case_id"]]
        valid = r["status"] == "valid"
        text = r["reconstruction"] if valid else ""
        tf1, rl = token_f1(text, original), rouge_l(text, original)
        row = {
            "case_id": r["case_id"],
            "context": r["context"],
            "prompt": r["prompt"],
            "status": r["status"],
            "original_words": len(original.split()),
            "reconstruction_words": len(text.split()),
            "length_ratio": round(length_ratio(text, original), 4) if valid else None,
            "token_precision": round(tf1["precision"], 4),
            "token_recall": round(tf1["recall"], 4),
            "token_f1": round(tf1["f1"], 4),
            "rouge_l_f1": round(rl["f1"], 4),
            "input_tokens": r.get("input_tokens"),
            "output_tokens": r.get("output_tokens"),
            "response_time_s": times.get(key),
            # Reconstrução inválida não vai ao juiz e recebe nota 0 (PROTOCOLO 6.5 e 7.1).
            **final_scores(judged.get(key) if valid else None),
            "best_count": bests.get(key, 0),
        }
        rows.append(row)

    with (run_dir / "metrics.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    write_json(run_dir / "judge_consistency.json", consistency(judgments))
    return rows


def format_metrics(rows: list[dict], consistency_data: dict) -> str:
    from statistics import mean

    lines = [
        f"{'contexto':<10} {'prompt':<11} {'juiz (0-8)':>10} {'token F1':>9} "
        f"{'ROUGE-L':>8} {'razão tam.':>10} {'tempo (s)':>9}"
    ]
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        groups.setdefault((row["context"], row["prompt"]), []).append(row)
    for context in ("neighbors", "methods", "full"):
        for prompt in ("simple", "structured", "detailed"):
            g = groups.get((context, prompt), [])
            if not g:
                continue
            ratios = [r["length_ratio"] for r in g if r["length_ratio"] is not None]
            times = [r["response_time_s"] for r in g if r["response_time_s"] is not None]
            lines.append(
                f"{context:<10} {prompt:<11} {mean(r['judge_total'] for r in g):>10.2f} "
                f"{mean(r['token_f1'] for r in g):>9.3f} {mean(r['rouge_l_f1'] for r in g):>8.3f} "
                f"{(mean(ratios) if ratios else 0):>10.2f} {(mean(times) if times else 0):>9.1f}"
            )
    c = consistency_data
    lines.append("")
    lines.append(
        "Consistência do juiz (notas idênticas nas duas ordens): "
        + ", ".join(f"{k} {v['identical']}/{c['pairs']}" for k, v in c["criteria"].items())
    )
    lines.append(
        f"Melhor reconstrução igual nas duas ordens: "
        f"{c['best_agreement']}/{c['best_agreement_cases']} casos"
    )
    return "\n".join(lines)
