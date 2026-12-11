"""Cálculo das métricas de uma execução, a partir dos seus arquivos e dos casos locais.

Grava na pasta da execução (arquivos derivados, recalculáveis):
- metrics.csv: uma linha por combinação (caso x contexto x prompt);
- judge_consistency.json: concordância do juiz entre as duas ordens;
- metrics_manifest.json: commit do código e modelo de embeddings usados.

fuzzy_ratio e semantic_similarity são análises exploratórias acrescentadas
depois do congelamento do protocolo (seção 10).
"""

import csv
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from smr.judge.prompt import CRITERIA
from smr.metrics.judge import best_counts, consistency, final_scores, scores_by_combination
from smr.metrics.lexical import fuzzy_ratio, length_ratio, rouge_l, token_f1
from smr.metrics.semantic import cosine
from smr.runs import git_state, read_jsonl, write_json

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
    "fuzzy_ratio",
    "semantic_similarity",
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


def semantic_similarities(embedder, pairs: list[tuple[str, str]]) -> list[float]:
    """Cosseno entre os embeddings de cada par (reconstrução, original)."""
    texts = sorted({t for pair in pairs for t in pair})
    vectors = dict(zip(texts, embedder.embed(texts), strict=True))
    return [cosine(vectors[a], vectors[b]) for a, b in pairs]


def compute_metrics(run_dir: Path, cases_dir: Path, embedder=None) -> list[dict]:
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    originals = load_removed_texts(manifest, cases_dir)
    reconstructions = sorted(
        latest(read_jsonl(run_dir / "reconstructions.jsonl"), ("case_id", "context", "prompt")),
        key=lambda r: (r["case_id"], r["context"], r["prompt"]),
    )
    times = response_times(read_jsonl(run_dir / "calls.jsonl"))
    judgments = latest(read_jsonl(run_dir / "judgments.jsonl"), ("case_id", "order"))
    judged = scores_by_combination(judgments)
    bests = best_counts(judgments)

    rows = []
    for r in reconstructions:
        key = (r["case_id"], r["context"], r["prompt"])
        original = originals[r["case_id"]]
        valid = r["status"] == "valid"
        text = r["reconstruction"] if valid else ""
        tf1, rl = token_f1(text, original), rouge_l(text, original)
        rows.append(
            {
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
                "fuzzy_ratio": round(fuzzy_ratio(text, original), 4) if valid else 0.0,
                # Calculada abaixo, em lote; 0 para inválidas, vazia sem embeddings.
                "semantic_similarity": None if valid else 0.0,
                "input_tokens": r.get("input_tokens"),
                "output_tokens": r.get("output_tokens"),
                "response_time_s": times.get(key),
                # Reconstrução inválida não vai ao juiz e recebe nota 0 (PROTOCOLO 6.5 e 7.1).
                **final_scores(judged.get(key) if valid else None),
                "best_count": bests.get(key, 0),
            }
        )

    if embedder is not None:
        valid_pairs = [
            (row, (r["reconstruction"], originals[r["case_id"]]))
            for row, r in zip(rows, reconstructions, strict=True)
            if r["status"] == "valid"
        ]
        values = semantic_similarities(embedder, [pair for _, pair in valid_pairs])
        for (row, _), value in zip(valid_pairs, values, strict=True):
            row["semantic_similarity"] = round(value, 4)

    write_json(
        run_dir / "metrics_manifest.json",
        {
            "computed_at": datetime.now(UTC).isoformat(),
            "git": git_state(),
            "fuzzy_ratio": "rapidfuzz.fuzz.ratio com utils.default_process",
            "embeddings": embedder.info() if embedder is not None else None,
        },
    )
    with (run_dir / "metrics.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    write_json(run_dir / "judge_consistency.json", consistency(judgments))
    return rows


def format_metrics(rows: list[dict], consistency_data: dict) -> str:
    from statistics import mean

    def avg(values, fmt):
        values = [v for v in values if v is not None]
        return format(mean(values), fmt) if values else "-"

    lines = [
        f"{'contexto':<10} {'prompt':<11} {'juiz':>5} {'token F1':>9} {'ROUGE-L':>8} "
        f"{'fuzzy':>6} {'semânt.':>8} {'razão tam.':>10} {'tempo (s)':>9}"
    ]
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        groups.setdefault((row["context"], row["prompt"]), []).append(row)
    for context in ("neighbors", "methods", "full"):
        for prompt in ("simple", "structured", "detailed"):
            g = groups.get((context, prompt), [])
            if not g:
                continue
            lines.append(
                f"{context:<10} {prompt:<11} "
                f"{avg([r['judge_total'] for r in g], '.2f'):>5} "
                f"{avg([r['token_f1'] for r in g], '.3f'):>9} "
                f"{avg([r['rouge_l_f1'] for r in g], '.3f'):>8} "
                f"{avg([r['fuzzy_ratio'] for r in g], '.3f'):>6} "
                f"{avg([r['semantic_similarity'] for r in g], '.3f'):>8} "
                f"{avg([r['length_ratio'] for r in g], '.2f'):>10} "
                f"{avg([r['response_time_s'] for r in g], '.1f'):>9}"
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
