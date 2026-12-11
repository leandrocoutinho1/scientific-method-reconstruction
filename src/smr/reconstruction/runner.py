"""Execução das reconstruções: 9 combinações por caso, com log JSONL de cada chamada.

Arquivos gravados na pasta da execução:
- calls.jsonl: uma linha por tentativa de chamada (tempo, tokens, erros);
- reconstructions.jsonl: uma linha por combinação (texto final, validade).

Nenhum dos dois guarda o texto do artigo nem do prompt, só os hashes.
Se a execução for interrompida, rodar de novo na mesma pasta completa só o que falta
(combinações sem resposta ou que terminaram em erro técnico).
"""

import hashlib
import time
from datetime import UTC, datetime
from pathlib import Path

from smr.llm.ollama import OllamaClient, OllamaError
from smr.reconstruction.prompts import PromptTemplate, combinations
from smr.reconstruction.validate import RESPONSE_SCHEMA, validate_response
from smr.runs import append_jsonl, read_jsonl


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(UTC).isoformat()


def ns_to_s(value) -> float | None:
    return round(value / 1e9, 3) if value is not None else None


def call_with_retries(client: OllamaClient, cfg, system: str, user: str, log, base: dict, sleep):
    options = {
        "temperature": cfg.temperature,
        "seed": cfg.seed,
        "num_ctx": cfg.num_ctx,
        "num_predict": cfg.num_predict,
    }
    for attempt in range(1, cfg.max_attempts + 1):
        started = time.perf_counter()
        record = {**base, "attempt": attempt, "started_at": _now()}
        try:
            raw = client.chat(cfg.model, system, user, options, RESPONSE_SCHEMA)
        except OllamaError as exc:
            record.update(
                status="error",
                error=str(exc),
                wall_time_s=round(time.perf_counter() - started, 3),
            )
            log(record)
            if exc.transient and attempt < cfg.max_attempts:
                sleep(5 * attempt)
                continue
            return None, attempt, str(exc)

        reconstruction, invalid_reason = validate_response(raw, cfg.num_ctx, cfg.num_predict)
        record.update(
            status="valid" if reconstruction is not None else "invalid",
            invalid_reason=invalid_reason,
            wall_time_s=round(time.perf_counter() - started, 3),
            total_duration_s=ns_to_s(raw.get("total_duration")),
            load_duration_s=ns_to_s(raw.get("load_duration")),
            prompt_eval_duration_s=ns_to_s(raw.get("prompt_eval_duration")),
            eval_duration_s=ns_to_s(raw.get("eval_duration")),
            input_tokens=raw.get("prompt_eval_count"),
            output_tokens=raw.get("eval_count"),
            done_reason=raw.get("done_reason"),
        )
        log(record)
        # Com temperatura 0 a mesma chamada daria a mesma resposta: inválida não se repete.
        return (reconstruction, invalid_reason, record), attempt, None
    return None, cfg.max_attempts, "tentativas esgotadas"


def latest_results(path: Path) -> list[dict]:
    """Última linha de cada combinação (uma retomada pode ter refeito combinações com erro)."""
    latest = {}
    for record in read_jsonl(path):
        latest[(record["case_id"], record["context"], record["prompt"])] = record
    return list(latest.values())


def run_reconstructions(
    cases: list[dict],
    prompts: dict[str, PromptTemplate],
    system: PromptTemplate,
    client: OllamaClient,
    cfg,
    run_dir: Path,
    sleep=time.sleep,
) -> list[dict]:
    calls_path = run_dir / "calls.jsonl"
    out_path = run_dir / "reconstructions.jsonl"
    done = {
        (r["case_id"], r["context"], r["prompt"])
        for r in latest_results(out_path)
        if r["status"] != "error"
    }
    combos = combinations()
    total = len(cases) * len(combos)
    counter = 0

    for case in cases:
        for context_name, prompt_name in combos:
            counter += 1
            key = (case["case_id"], context_name, prompt_name)
            if key in done:
                continue
            user = prompts[prompt_name].render(case["contexts"][context_name]["text"])
            base = {
                "case_id": case["case_id"],
                "context": context_name,
                "prompt": prompt_name,
                "model": cfg.model,
                "prompt_sha256": prompts[prompt_name].sha256,
                "system_sha256": system.sha256,
                "user_message_sha256": _sha(user),
            }
            print(
                f"[{counter}/{total}] {case['case_id'][:40]} | {context_name} | {prompt_name}",
                flush=True,
            )
            result, attempts, error = call_with_retries(
                client, cfg, system.text, user, lambda r: append_jsonl(calls_path, r), base, sleep
            )
            if result is None:
                out = {
                    **base,
                    "status": "error",
                    "attempts": attempts,
                    "error": error,
                    "reconstruction": None,
                }
            else:
                reconstruction, invalid_reason, record = result
                out = {
                    **base,
                    "status": record["status"],
                    "invalid_reason": invalid_reason,
                    "attempts": attempts,
                    "reconstruction": reconstruction,
                    "reconstruction_words": len(reconstruction.split()) if reconstruction else 0,
                    "original_words": case["gap"]["words"],
                    "input_tokens": record["input_tokens"],
                    "output_tokens": record["output_tokens"],
                    "wall_time_s": record["wall_time_s"],
                }
            append_jsonl(out_path, out)
            print(
                f"    {out['status']}"
                + (
                    f" ({out.get('invalid_reason') or out.get('error')})"
                    if out["status"] != "valid"
                    else f" | {out['input_tokens']} tokens de entrada | {out['wall_time_s']}s"
                ),
                flush=True,
            )
    return latest_results(out_path)
