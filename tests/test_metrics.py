import csv
import hashlib
import json

import pytest

from smr.metrics.judge import consistency, final_scores
from smr.metrics.lexical import lcs_length, length_ratio, rouge_l, token_f1, tokenize
from smr.metrics.run import compute_metrics
from smr.runs import append_jsonl, write_json


def test_tokenize_lowercases_and_drops_punctuation():
    assert tokenize("The Model, trained (twice).") == ["the", "model", "trained", "twice"]


def test_token_f1_counts_repetitions():
    result = token_f1("a a b c", "a b b d")
    assert result["precision"] == pytest.approx(2 / 4)  # a, b em comum
    assert result["recall"] == pytest.approx(2 / 4)
    assert result["f1"] == pytest.approx(0.5)


def test_token_f1_edge_cases():
    assert token_f1("", "a b")["f1"] == 0.0
    assert token_f1("a b", "a b")["f1"] == 1.0


def test_rouge_l_uses_longest_common_subsequence():
    assert lcs_length(list("abcde"), list("ace")) == 3
    result = rouge_l("a x b y c", "a b c")
    assert result["precision"] == pytest.approx(3 / 5)
    assert result["recall"] == pytest.approx(1.0)
    assert result["f1"] == pytest.approx(0.75)


def test_length_ratio():
    assert length_ratio("one two three four", "one two") == 2.0


def score(c, p, v):
    return {
        "context": c,
        "prompt": p,
        "coverage": v,
        "fidelity": v,
        "invention": v,
        "local_function": v,
    }


def test_final_scores_average_orders_and_zero_without_evaluation():
    orders = {"forward": score("n", "s", 2), "reverse": score("n", "s", 1)}
    final = final_scores(orders)
    assert final["coverage"] == 1.5 and final["judge_total"] == 6.0
    assert final_scores(None)["judge_total"] == 0.0


def test_consistency_counts_identical_scores_and_best_agreement():
    judgments = [
        {
            "case_id": "c",
            "order": "forward",
            "scores": [score("n", "s", 2), score("m", "s", 1)],
            "best": {"context": "n", "prompt": "s"},
        },
        {
            "case_id": "c",
            "order": "reverse",
            "scores": [score("n", "s", 2), score("m", "s", 2)],
            "best": {"context": "n", "prompt": "s"},
        },
    ]
    result = consistency(judgments)
    assert result["pairs"] == 2
    assert result["criteria"]["coverage"]["identical"] == 1
    assert result["criteria"]["coverage"]["mean_abs_diff"] == 0.5
    assert result["best_agreement"] == 1 and result["best_agreement_rate"] == 1.0


def make_run(tmp_path, original="the model was trained on data"):
    run_dir, cases_dir = tmp_path / "run", tmp_path / "cases"
    run_dir.mkdir()
    cases_dir.mkdir()
    (cases_dir / "c1.json").write_text(json.dumps({"removed_text": original}))
    sha = hashlib.sha256(original.encode()).hexdigest()
    write_json(run_dir / "manifest.json", {"cases": [{"case_id": "c1", "gap_sha256": sha}]})
    base = {"case_id": "c1", "prompt": "simple"}
    append_jsonl(
        run_dir / "reconstructions.jsonl",
        base
        | {
            "context": "neighbors",
            "status": "valid",
            "reconstruction": "the model was trained",
            "input_tokens": 300,
            "output_tokens": 20,
        },
    )
    append_jsonl(
        run_dir / "reconstructions.jsonl",
        base | {"context": "full", "status": "invalid", "reconstruction": None},
    )
    append_jsonl(
        run_dir / "calls.jsonl",
        base
        | {
            "context": "neighbors",
            "status": "valid",
            "total_duration_s": 25.0,
            "load_duration_s": 20.0,
        },
    )
    for order, value in (("forward", 2), ("reverse", 1)):
        append_jsonl(
            run_dir / "judgments.jsonl",
            {
                "case_id": "c1",
                "order": order,
                "scores": [score("neighbors", "simple", value)],
                "best": {"context": "neighbors", "prompt": "simple"},
            },
        )
    return run_dir, cases_dir


def test_compute_metrics_writes_csv_and_consistency(tmp_path):
    run_dir, cases_dir = make_run(tmp_path)
    rows = {r["context"]: r for r in compute_metrics(run_dir, cases_dir)}

    ok = rows["neighbors"]
    assert ok["token_f1"] == pytest.approx(0.8, abs=1e-4)
    assert ok["length_ratio"] == pytest.approx(4 / 6, abs=1e-4)
    assert ok["response_time_s"] == 5.0  # total − carga do modelo
    assert ok["judge_total"] == 6.0 and ok["best_count"] == 2

    bad = rows["full"]
    assert bad["judge_total"] == 0.0 and bad["token_f1"] == 0.0 and bad["length_ratio"] is None

    with (run_dir / "metrics.csv").open() as fh:
        assert len(list(csv.DictReader(fh))) == 2
    assert json.loads((run_dir / "judge_consistency.json").read_text())["pairs"] == 1


def test_compute_metrics_rejects_changed_original(tmp_path):
    run_dir, cases_dir = make_run(tmp_path)
    (cases_dir / "c1.json").write_text(json.dumps({"removed_text": "another text"}))
    with pytest.raises(ValueError):
        compute_metrics(run_dir, cases_dir)


def test_fuzzy_ratio_tolerates_case_and_punctuation():
    from smr.metrics.lexical import fuzzy_ratio

    assert fuzzy_ratio("The model was Trained.", "the model was trained") == 1.0
    assert fuzzy_ratio("trained models", "training model") > fuzzy_ratio("xyz", "training model")


def test_fuzzy_ratio_penalizes_extra_content():
    from smr.metrics.lexical import fuzzy_ratio

    assert fuzzy_ratio("a b c d e f g h", "a b c") < 0.6


def test_cosine():
    from smr.metrics.semantic import cosine

    assert cosine([1, 0], [1, 0]) == 1.0
    assert cosine([1, 0], [0, 1]) == 0.0
    assert cosine([1, 0], [-1, 0]) == -1.0


class FakeEmbedder:
    def info(self):
        return {"model": "fake", "digest": "x", "ollama_version": "0"}

    def embed(self, texts):
        return [[1.0, float(len(t))] for t in texts]


def test_compute_metrics_with_embeddings_and_manifest(tmp_path):
    run_dir, cases_dir = make_run(tmp_path)
    rows = {r["context"]: r for r in compute_metrics(run_dir, cases_dir, FakeEmbedder())}
    assert 0 < rows["neighbors"]["semantic_similarity"] <= 1
    assert rows["full"]["semantic_similarity"] == 0.0 and rows["full"]["fuzzy_ratio"] == 0.0
    manifest = json.loads((run_dir / "metrics_manifest.json").read_text())
    assert manifest["embeddings"]["model"] == "fake"


def test_compute_metrics_without_embedder_leaves_semantic_empty(tmp_path):
    run_dir, cases_dir = make_run(tmp_path)
    rows = {r["context"]: r for r in compute_metrics(run_dir, cases_dir)}
    assert rows["neighbors"]["semantic_similarity"] is None
