import csv
import json

import pytest

from smr.analysis import tables as t
from smr.analysis.run import latest_run, run_analysis
from smr.metrics.run import COLUMNS


def write_metrics(run_dir, n_cases=4):
    run_dir.mkdir(parents=True)
    rows = []
    for i in range(n_cases):
        for ci, context in enumerate(t.CONTEXTS):
            for pi, prompt in enumerate(t.PROMPTS):
                base = {c: "" for c in COLUMNS}
                score = 1 + ci * 0.5  # metodologia e artigo completo melhores
                rows.append(
                    base
                    | {
                        "case_id": f"c{i}",
                        "context": context,
                        "prompt": prompt,
                        "status": "valid",
                        "token_f1": 0.2 + 0.05 * ci + 0.01 * i,
                        "rouge_l_f1": 0.1 + 0.02 * ci,
                        "fuzzy_ratio": 0.4,
                        "semantic_similarity": 0.6 + 0.05 * ci + 0.01 * pi,
                        "length_ratio": 1.2,
                        "response_time_s": 10 * (ci + 1),
                        "input_tokens": 100,
                        "coverage": score / 2,
                        "fidelity": 2,
                        "invention": 1 if pi == 0 else 2,
                        "local_function": 1,
                        "judge_total": score + 3 + 0.1 * pi + 0.01 * i,
                        "judge_orders": 2,
                        "best_count": 1 if (ci, pi) == (1, 1) else 0,
                    }
                )
    with (run_dir / "metrics.csv").open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    consistency = {
        "pairs": len(rows),
        "criteria": {
            c: {"identical": 10, "identical_rate": 0.5, "mean_abs_diff": 0.5} for c in t.CRITERIA
        },
        "best_agreement": 1,
        "best_agreement_cases": n_cases,
        "best_agreement_rate": 0.25,
    }
    (run_dir / "judge_consistency.json").write_text(json.dumps(consistency))
    return t.load_rows(run_dir)


def test_by_combination_and_invention_rate(tmp_path):
    rows = write_metrics(tmp_path / "run")
    combos = t.by_combination(rows)
    assert len(combos) == 9
    simple = next(c for c in combos if c["prompt"] == "simple")
    assert simple["invention_rate"] == 1.0
    best = next(c for c in combos if (c["context"], c["prompt"]) == ("methods", "structured"))
    assert best["wins"] == 4


def test_main_effects_average_over_other_factor(tmp_path):
    rows = write_metrics(tmp_path / "run")
    context = {e["level"]: e for e in t.main_effects(rows)["context"]}
    assert context["full"]["judge_total"] > context["neighbors"]["judge_total"]


def test_friedman_detects_consistent_context_effect(tmp_path):
    rows = write_metrics(tmp_path / "run", n_cases=6)
    tests = {(f["metric"], f["factor"]): f for f in t.friedman_tests(rows)}
    assert tests[("judge_total", "context")]["significant"]
    assert tests[("judge_total", "context")]["n_cases"] == 6


def test_spearman_skips_constant_metrics(tmp_path):
    rows = write_metrics(tmp_path / "run")
    # fuzzy_ratio é constante nos dados sintéticos: correlação indefinida, omitida
    metrics = {s["metric"] for s in t.spearman_tests(rows)}
    assert metrics == {"token_f1", "rouge_l_f1", "semantic_similarity"}


def test_run_analysis_writes_tables_and_figures(tmp_path):
    run_dir = tmp_path / "runs" / "20260101T000000Z_run"
    write_metrics(run_dir)
    outputs = run_analysis(run_dir, tmp_path / "analysis")
    assert all(p.is_file() for p in outputs)
    report = (tmp_path / "analysis" / "tables" / "resultados.md").read_text()
    assert "Testes de Friedman" in report and "Metodologia" in report
    assert len(list((tmp_path / "analysis" / "figures").glob("*.png"))) == 5


def test_latest_run_ignores_pilots_and_runs_without_metrics(tmp_path):
    root = tmp_path / "runs"
    write_metrics(root / "20260101T000000Z_run")
    write_metrics(root / "20260301T000000Z_pilot")
    (root / "20260201T000000Z_run").mkdir()
    assert latest_run(root).name == "20260101T000000Z_run"
    with pytest.raises(FileNotFoundError):
        latest_run(tmp_path / "vazio")
