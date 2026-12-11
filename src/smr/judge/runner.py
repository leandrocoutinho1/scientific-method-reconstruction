"""Execução do juiz: duas chamadas por caso (ordem sorteada e inversa).

Arquivos gravados na pasta da execução:
- judge_calls.jsonl: uma linha por tentativa de chamada (tempo, tokens, erros);
- judgments.jsonl: uma linha por caso e ordem, com as notas já associadas a cada
  combinação contexto x prompt.

Respeita os limites da API: requisições e tokens por minuto (espera) e
requisições por dia (para e avisa; a execução pode ser retomada depois).
"""

import time
from datetime import datetime
from pathlib import Path

from smr.judge.prompt import CRITERIA, ORDERS, build_judge_input, judge_order, response_schema
from smr.judge.validate import validate_judgment
from smr.llm.gemini import GeminiError
from smr.llm.ratelimit import RateLimiter, pacific_day_start
from smr.runs import append_jsonl, read_jsonl

CHARS_PER_TOKEN = 4
MAX_SERVER_ERRORS = 6  # esperas por erro do servidor (sobrecarga) por avaliação


def server_error_delay(n: int) -> int:
    """Espera crescente após o n-ésimo erro do servidor: 30, 60, 120, 240, 300, 300 s."""
    return min(30 * 2 ** (n - 1), 300)


class DailyQuotaReached(RuntimeError):
    pass


def requests_today(runs_root: Path, model: str, now: datetime | None = None) -> int:
    """Requisições ao modelo desde a meia-noite do Pacífico, somando todas as execuções."""
    start = pacific_day_start(now)
    count = 0
    for log in runs_root.glob("*/judge_calls.jsonl"):
        for record in read_jsonl(log):
            if (
                record.get("model") == model
                and datetime.fromisoformat(record["started_at"]) >= start
            ):
                count += 1
    return count


def latest_judgments(path: Path) -> dict[tuple[str, str], dict]:
    return {(r["case_id"], r["order"]): r for r in read_jsonl(path)}


def run_judge(
    cases: list[dict],
    reconstructions: list[dict],
    judge_prompt,
    judge_system,
    client,
    cfg,
    run_dir: Path,
    runs_root: Path,
    limiter: RateLimiter | None = None,
    sleep=time.sleep,
    now=lambda: datetime.now().astimezone(),
) -> list[dict]:
    calls_path = run_dir / "judge_calls.jsonl"
    out_path = run_dir / "judgments.jsonl"
    limiter = limiter or RateLimiter(cfg.rpm, cfg.tpm, sleep=sleep)
    done = latest_judgments(out_path)
    by_case: dict[str, list[dict]] = {}
    for r in reconstructions:
        if r["status"] == "valid":
            by_case.setdefault(r["case_id"], []).append(r)

    jobs = [(case, order) for case in cases for order in ORDERS]
    for i, (case, order) in enumerate(jobs, 1):
        if (case["case_id"], order) in done:
            continue
        valid = {(r["context"], r["prompt"]): r for r in by_case.get(case["case_id"], [])}
        if not valid:
            continue
        combos = judge_order(list(valid), cfg.seed, case["case_id"], order)
        user, labels = build_judge_input(
            judge_prompt,
            case["removed_text"],
            case["contexts"]["neighbors"]["text"],
            [valid[c]["reconstruction"] for c in combos],
        )
        schema = response_schema(labels)
        print(f"[juiz {i}/{len(jobs)}] {case['case_id'][:40]} | ordem {order}", flush=True)

        result = None
        attempt = 0  # respostas recebidas (válidas ou não): até cfg.max_attempts
        server_errors = 0  # erros do servidor (503/504...): até MAX_SERVER_ERRORS
        call_number = 0
        while attempt < cfg.max_attempts:
            if requests_today(runs_root, cfg.model, now()) >= cfg.rpd:
                raise DailyQuotaReached(
                    f"Cota diária de {cfg.rpd} requisições de {cfg.model} atingida. "
                    "Ela reinicia à meia-noite do Pacífico (5h em Brasília no horário padrão)."
                )
            waited = limiter.wait_turn(len(user) // CHARS_PER_TOKEN + cfg.max_output_tokens)
            call_number += 1
            record = {
                "case_id": case["case_id"],
                "order": order,
                "model": cfg.model,
                "attempt": call_number,
                "started_at": now().isoformat(),
                "waited_for_rate_limit_s": round(waited, 1),
            }
            try:
                raw = client.generate_json(
                    cfg.model,
                    judge_system.text,
                    user,
                    schema,
                    cfg.temperature,
                    cfg.seed,
                    cfg.max_output_tokens,
                    cfg.thinking_level,
                )
            except GeminiError as exc:
                record.update(status="error", error=str(exc), error_kind=exc.kind)
                append_jsonl(calls_path, record)
                if exc.kind == "daily_quota":
                    raise DailyQuotaReached(f"A API recusou por cota diária: {exc}") from exc
                if exc.kind == "fatal":
                    raise
                if exc.kind == "minute_quota":
                    sleep(60)
                    continue
                server_errors += 1
                if server_errors > MAX_SERVER_ERRORS:
                    print(f"    servidor indisponível após {MAX_SERVER_ERRORS} esperas", flush=True)
                    break
                delay = server_error_delay(server_errors)
                print(
                    f"    servidor indisponível ({exc.kind}); nova tentativa em {delay}s",
                    flush=True,
                )
                sleep(delay)
                continue

            attempt += 1
            limiter.record_tokens(raw.get("total_tokens") or 0)
            if "MAX_TOKENS" in str(raw.get("finish_reason") or ""):
                judgment = None
                invalid_reason = (
                    "resposta cortada pelo limite de tokens de saída (inclui o raciocínio)"
                )
            else:
                judgment, invalid_reason = validate_judgment(raw["text"], labels)
            record.update(
                status="valid" if judgment else "invalid",
                invalid_reason=invalid_reason,
                **{
                    k: raw.get(k)
                    for k in (
                        "model_version",
                        "finish_reason",
                        "input_tokens",
                        "output_tokens",
                        "thinking_tokens",
                        "total_tokens",
                        "wall_time_s",
                    )
                },
            )
            append_jsonl(calls_path, record)
            if judgment:
                result = (judgment, call_number)
                break
            print(f"    resposta inválida: {invalid_reason}", flush=True)

        if result is None:
            print("    falhou após todas as tentativas", flush=True)
            continue
        judgment, attempts = result
        label_to_combo = dict(zip(labels, combos, strict=True))
        scores = [
            {
                "context": label_to_combo[e["label"]][0],
                "prompt": label_to_combo[e["label"]][1],
                "label": e["label"],
                **{c: e[c] for c in CRITERIA},
            }
            for e in judgment["evaluations"]
        ]
        best = label_to_combo[judgment["best"]]
        append_jsonl(
            out_path,
            {
                "case_id": case["case_id"],
                "order": order,
                "model": cfg.model,
                "attempts": attempts,
                "labels": {
                    label: {"context": c, "prompt": p} for label, (c, p) in label_to_combo.items()
                },
                "scores": scores,
                "best": {"context": best[0], "prompt": best[1]},
                "justification": judgment["justification"],
            },
        )
        print(f"    válido | melhor: {best[0]} + {best[1]}", flush=True)
    return list(latest_judgments(out_path).values())


__all__ = ["DailyQuotaReached", "requests_today", "run_judge"]
