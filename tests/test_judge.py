import json
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from smr import paths
from smr.corpus.render import MARKER
from smr.judge.prompt import build_judge_input, judge_order, load_judge_prompts, response_schema
from smr.judge.runner import DailyQuotaReached, requests_today, run_judge
from smr.judge.validate import validate_judgment
from smr.llm.gemini import GeminiError
from smr.llm.ratelimit import PACIFIC
from smr.reconstruction.prompts import combinations
from smr.runs import read_jsonl

PROMPT, SYSTEM = load_judge_prompts(paths.PROMPTS_DIR / "judge")
COMBOS = combinations()
CFG = SimpleNamespace(
    model="judge-model",
    temperature=0.0,
    seed=42,
    thinking_level=None,
    max_output_tokens=100,
    max_attempts=3,
    rpm=1000,
    tpm=10**9,
    rpd=20,
)


def judgment(labels, best="A"):
    evals = [
        {"label": label, "coverage": 1, "fidelity": 2, "invention": 2, "local_function": 1}
        for label in labels
    ]
    return json.dumps({"evaluations": evals, "best": best, "justification": "ok"})


def test_orders_are_reproducible_and_reverse_each_other():
    forward = judge_order(COMBOS, 42, "c1", "forward")
    assert forward == judge_order(COMBOS, 42, "c1", "forward")
    assert judge_order(COMBOS, 42, "c1", "reverse") == list(reversed(forward))
    assert sorted(forward) == sorted(COMBOS)
    assert forward != judge_order(COMBOS, 42, "c2", "forward")


def test_judge_input_is_anonymous_and_labeled():
    user, labels = build_judge_input(PROMPT, "ORIGINAL", f"before {MARKER} after", ["r1", "r2"])
    assert labels == ["A", "B"]
    assert '<reconstruction label="A">\nr1' in user and "ORIGINAL" in user
    for word in ("neighbors", "methods", "full", "simple", "structured", "detailed"):
        block = user.split("<reconstructions>")[1].split("</reconstructions>")[0]
        assert word not in block


def test_schema_restricts_labels_and_scores():
    schema = response_schema(["A", "B"])
    item = schema["properties"]["evaluations"]["items"]["properties"]
    assert item["label"]["enum"] == ["A", "B"] and item["coverage"]["enum"] == [0, 1, 2]


@pytest.mark.parametrize(
    "text,reason",
    [
        ("nope", "JSON inválido"),
        (judgment(["A"]), "rótulos avaliados"),
        (judgment(["A", "B"], best="Z"), "melhor reconstrução inválida"),
        (judgment(["A", "B"]).replace('"coverage": 1', '"coverage": 3', 1), "nota inválida"),
    ],
)
def test_invalid_judgments(text, reason):
    data, why = validate_judgment(text, ["A", "B"])
    assert data is None and why.startswith(reason)


class FakeGemini:
    def __init__(self, script=()):
        self.script = list(script)
        self.calls = []

    def generate_json(self, model, system, user, schema, *args):
        labels = schema["properties"]["best"]["enum"]
        self.calls.append(labels)
        item = self.script.pop(0) if self.script else "ok"
        if isinstance(item, Exception):
            raise item
        text = "nope" if item == "invalid" else judgment(labels)
        return {
            "text": text,
            "input_tokens": 100,
            "output_tokens": 50,
            "total_tokens": 150,
            "thinking_tokens": 10,
            "wall_time_s": 1.0,
        }


def make_case(case_id="c1"):
    return {
        "case_id": case_id,
        "removed_text": "ORIGINAL",
        "contexts": {"neighbors": {"text": f"before\n\n{MARKER}\n\nafter"}},
    }


def recons(case_id="c1", invalid=()):
    return [
        {
            "case_id": case_id,
            "context": c,
            "prompt": p,
            "status": "invalid" if (c, p) in invalid else "valid",
            "reconstruction": f"{c}-{p}",
        }
        for c, p in COMBOS
    ]


def run(tmp_path, client, cases=None, reconstructions=None, cfg=CFG):
    run_dir = tmp_path / "run"
    run_dir.mkdir(exist_ok=True)
    return run_judge(
        cases or [make_case()],
        reconstructions or recons(),
        PROMPT,
        SYSTEM,
        client,
        cfg,
        run_dir,
        tmp_path,
        sleep=lambda s: None,
    )


def test_two_calls_per_case_and_scores_mapped_to_combinations(tmp_path):
    results = run(tmp_path, FakeGemini())
    assert sorted(r["order"] for r in results) == ["forward", "reverse"]
    for r in results:
        assert sorted((s["context"], s["prompt"]) for s in r["scores"]) == sorted(COMBOS)
    forward = next(r for r in results if r["order"] == "forward")
    assert forward["labels"]["A"] == dict(
        zip(("context", "prompt"), judge_order(COMBOS, 42, "c1", "forward")[0], strict=True)
    )
    assert "ORIGINAL" not in (tmp_path / "run" / "judgments.jsonl").read_text()


def test_invalid_reconstructions_are_not_sent_to_the_judge(tmp_path):
    client = FakeGemini()
    run(tmp_path, client, reconstructions=recons(invalid={("full", "simple")}))
    assert all(len(labels) == 8 for labels in client.calls)


def test_invalid_judgment_is_retried(tmp_path):
    client = FakeGemini(["invalid", "ok", "ok"])
    results = run(tmp_path, client)
    assert len(client.calls) == 3
    assert next(r for r in results if r["order"] == "forward")["attempts"] == 2


def test_minute_quota_waits_and_retries(tmp_path):
    client = FakeGemini([GeminiError("429 per minute", "minute_quota"), "ok", "ok"])
    assert len(run(tmp_path, client)) == 2


def test_daily_quota_from_api_stops_and_resume_continues(tmp_path):
    client = FakeGemini(["ok", GeminiError("429 PerDay", "daily_quota")])
    with pytest.raises(DailyQuotaReached):
        run(tmp_path, client)
    assert len(read_jsonl(tmp_path / "run" / "judgments.jsonl")) == 1

    resumed = FakeGemini()
    results = run(tmp_path, resumed)
    assert len(results) == 2 and len(resumed.calls) == 1


def test_local_daily_budget_counts_all_runs(tmp_path):
    other = tmp_path / "other_run"
    other.mkdir()
    now = datetime.now(PACIFIC)
    with (other / "judge_calls.jsonl").open("w") as fh:
        for _ in range(19):
            fh.write(json.dumps({"model": "judge-model", "started_at": now.isoformat()}) + "\n")
        old = (now - timedelta(days=2)).isoformat()
        fh.write(json.dumps({"model": "judge-model", "started_at": old}) + "\n")
    assert requests_today(tmp_path, "judge-model", now) == 19

    client = FakeGemini()
    with pytest.raises(DailyQuotaReached):
        run(tmp_path, client)
    assert len(client.calls) == 1


def test_discard_judge_archives_files_and_allows_new_judge(tmp_path):
    from smr.runs import discard_judge

    run(tmp_path, FakeGemini())
    run_dir = tmp_path / "run"
    (run_dir / "judge_manifest.json").write_text(json.dumps({"model": "judge-model"}))
    target = discard_judge(run_dir, "cota diária")

    assert not (run_dir / "judgments.jsonl").exists()
    assert (target / "judgments.jsonl").is_file() and (target / "motivo.json").is_file()
    assert target.name.startswith("descartado_juiz_judge-model_")

    second = FakeGemini()
    assert len(run(tmp_path, second)) == 2 and len(second.calls) == 2


def test_server_errors_wait_and_do_not_consume_attempts(tmp_path):
    overloaded = [GeminiError("503 overloaded", "transient")] * 4
    client = FakeGemini([*overloaded, "invalid", "invalid", "ok", "ok"])
    results = run(tmp_path, client)
    assert len(results) == 2
    forward = next(r for r in results if r["order"] == "forward")
    assert forward["attempts"] == 7  # número da chamada que deu certo


def test_too_many_server_errors_gives_up_on_that_evaluation(tmp_path):
    from smr.judge.runner import MAX_SERVER_ERRORS

    client = FakeGemini([GeminiError("503", "transient")] * (MAX_SERVER_ERRORS + 1))
    results = run(tmp_path, client)
    assert [r["order"] for r in results] == ["reverse"]


def test_server_error_delay_grows():
    from smr.judge.runner import server_error_delay

    assert [server_error_delay(n) for n in range(1, 7)] == [30, 60, 120, 240, 300, 300]


def test_response_cut_by_token_limit_is_invalid(tmp_path):
    class Truncating(FakeGemini):
        def generate_json(self, *args):
            raw = super().generate_json(*args)
            if len(self.calls) == 1:
                raw["finish_reason"] = "FinishReason.MAX_TOKENS"
            return raw

    run(tmp_path, Truncating())
    calls = read_jsonl(tmp_path / "run" / "judge_calls.jsonl")
    assert calls[0]["status"] == "invalid"
    assert calls[0]["invalid_reason"].startswith("resposta cortada")
