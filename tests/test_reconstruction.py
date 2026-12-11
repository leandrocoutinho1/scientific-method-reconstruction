import json
from types import SimpleNamespace

from smr.corpus.render import MARKER
from smr.llm.ollama import OllamaError
from smr.pipeline import pilot_case
from smr.reconstruction.prompts import PromptTemplate
from smr.reconstruction.runner import run_reconstructions
from smr.reconstruction.validate import validate_response
from smr.runs import read_jsonl

CFG = SimpleNamespace(
    model="m", temperature=0.0, seed=42, num_ctx=1000, num_predict=100, max_attempts=3
)


def raw(content, prompt_tokens=50, done_reason="stop"):
    return {
        "message": {"content": content},
        "prompt_eval_count": prompt_tokens,
        "eval_count": 20,
        "done_reason": done_reason,
        "total_duration": 2_000_000_000,
    }


def ok(text="Reconstructed paragraph."):
    return raw(json.dumps({"reconstruction": text}))


def test_valid_response():
    assert validate_response(ok(), 1000, 100) == ("Reconstructed paragraph.", None)


def test_invalid_responses():
    cases = [
        (raw("not json"), "JSON inválido"),
        (raw(json.dumps({"reconstruction": "x", "extra": 1})), "JSON fora do schema"),
        (raw(json.dumps({"reconstruction": "  "})), "reconstrução vazia"),
        (raw(json.dumps({"reconstruction": f"a {MARKER}"})), "reconstrução contém o marcador"),
        (ok() | {"prompt_eval_count": 950}, "entrada possivelmente cortada"),
        (ok() | {"done_reason": "length"}, "resposta cortada"),
    ]
    for response, reason in cases:
        text, why = validate_response(response, 1000, 100)
        assert text is None and why.startswith(reason)


class FakeClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    def chat(self, model, system, user, options, schema):
        self.calls += 1
        item = self.responses.pop(0) if self.responses else ok()
        if isinstance(item, Exception):
            raise item
        return item


def make_case(case_id="c1"):
    context = f"before\n\n{MARKER}\n\nafter"
    return {
        "case_id": case_id,
        "gap": {"words": 50},
        "contexts": {n: {"text": context} for n in ("neighbors", "methods", "full")},
    }


PROMPTS = {n: PromptTemplate(n, f"{n}: $context") for n in ("simple", "structured", "detailed")}
SYSTEM = PromptTemplate("system", "sys")


def run(tmp_path, client, cases=None):
    return run_reconstructions(
        cases or [make_case()], PROMPTS, SYSTEM, client, CFG, tmp_path, sleep=lambda s: None
    )


def test_runs_nine_combinations_and_logs_without_text(tmp_path):
    results = run(tmp_path, FakeClient([]))
    assert len(results) == 9 and all(r["status"] == "valid" for r in results)
    calls = read_jsonl(tmp_path / "calls.jsonl")
    assert len(calls) == 9
    assert calls[0]["input_tokens"] == 50 and calls[0]["total_duration_s"] == 2.0
    assert "before" not in (tmp_path / "calls.jsonl").read_text()
    assert results[0]["original_words"] == 50


def test_transient_error_is_retried(tmp_path):
    client = FakeClient([OllamaError("timeout", transient=True), ok()])
    results = run(tmp_path, client)
    first = next(r for r in results if (r["context"], r["prompt"]) == ("neighbors", "simple"))
    assert first["status"] == "valid" and first["attempts"] == 2
    assert len(read_jsonl(tmp_path / "calls.jsonl")) == 10


def test_invalid_response_is_not_retried(tmp_path):
    client = FakeClient([raw("not json")])
    results = run(tmp_path, client)
    first = next(r for r in results if (r["context"], r["prompt"]) == ("neighbors", "simple"))
    assert first["status"] == "invalid" and first["attempts"] == 1
    assert client.calls == 9


def test_resume_skips_done_and_retries_errors(tmp_path):
    errors = [OllamaError("down", transient=False)] + [ok()] * 8
    first = run(tmp_path, FakeClient(errors))
    assert sum(r["status"] == "error" for r in first) == 1

    client = FakeClient([])
    second = run(tmp_path, client)
    assert client.calls == 1
    assert len(second) == 9 and all(r["status"] == "valid" for r in second)


def test_pilot_uses_largest_full_context():
    small = {"case_id": "a", "contexts": {"full": {"est_tokens": 100}}}
    large = {"case_id": "b", "contexts": {"full": {"est_tokens": 900}}}
    assert pilot_case([small, large])["case_id"] == "b"
