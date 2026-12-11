"""Orquestração das execuções (piloto e rodada final)."""

import json
from datetime import UTC, datetime
from pathlib import Path

from smr import paths
from smr.config import Config
from smr.judge.prompt import load_judge_prompts
from smr.judge.runner import DailyQuotaReached, run_judge
from smr.llm.gemini import GeminiClient
from smr.llm.ollama import OllamaClient
from smr.reconstruction.prompts import combinations, load_prompts, load_system_prompt
from smr.reconstruction.runner import run_reconstructions
from smr.runs import RUNS_DIR, git_state, new_run_dir, sha256_file, write_json
from smr.secrets import get_secret

# Campos do manifesto que não podem mudar para retomar uma execução.
RESUME_KEYS = ("prompts_sha256", "system_prompt_sha256", "model", "parameters", "cases")
JUDGE_RESUME_KEYS = ("model", "prompts_sha256", "parameters")


def build_embedder(config: Config):
    """Embeddings no Ollama local; confere se o modelo está instalado."""
    from smr.metrics.semantic import OllamaEmbedder

    client = OllamaClient(config.reconstruction.ollama_url, config.reconstruction.timeout_s)
    client.model_digest(config.metrics.embedding_model)
    return OllamaEmbedder(client, config.metrics.embedding_model)


def load_cases(processed: Path = paths.PROCESSED_DIR) -> list[dict]:
    summary_path = processed / "cases.json"
    if not summary_path.is_file():
        raise FileNotFoundError("Nenhum caso encontrado. Rode `make prepare` antes.")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    return [
        json.loads((processed / "cases" / f"{c['case_id']}.json").read_text(encoding="utf-8"))
        for c in summary["cases"]
    ]


def pilot_case(cases: list[dict]) -> dict:
    """O caso com o maior contexto completo: o mais exigente em memória e tempo."""
    return max(cases, key=lambda c: c["contexts"]["full"]["est_tokens"])


def build_manifest(kind: str, config: Config, cases, prompts, system, client) -> dict:
    cfg = config.reconstruction
    return {
        "kind": kind,
        "created_at": datetime.now(UTC).isoformat(),
        "git": git_state(),
        "config_sha256": config.sha256,
        "protocol_sha256": sha256_file(paths.ROOT / "PROTOCOLO.md"),
        "prompts_sha256": {name: p.sha256 for name, p in prompts.items()},
        "system_prompt_sha256": system.sha256,
        "ollama_version": client.version(),
        "model": {"name": cfg.model, "digest": client.model_digest(cfg.model)},
        "parameters": {
            "temperature": cfg.temperature,
            "seed": cfg.seed,
            "num_ctx": cfg.num_ctx,
            "num_predict": cfg.num_predict,
            "think": False,
            "max_attempts": cfg.max_attempts,
        },
        "combinations": [{"context": c, "prompt": p} for c, p in combinations()],
        "cases": [
            {
                "case_id": c["case_id"],
                "pdf_sha256": c["pdf_sha256"],
                "gap_sha256": c["gap"]["sha256"],
                "gap_words": c["gap"]["words"],
                "methods_sections": c["methods_sections"],
                "est_tokens": {n: ctx["est_tokens"] for n, ctx in c["contexts"].items()},
            }
            for c in cases
        ],
    }


def build_judge_manifest(config: Config, judge_prompt, judge_system) -> dict:
    cfg = config.judge
    return {
        "created_at": datetime.now(UTC).isoformat(),
        "git": git_state(),
        "provider": cfg.provider,
        "model": cfg.model,
        "prompts_sha256": {"judge": judge_prompt.sha256, "system": judge_system.sha256},
        "parameters": {
            "temperature": cfg.temperature,
            "seed": cfg.seed,
            "thinking_level": cfg.thinking_level,
            "max_output_tokens": cfg.max_output_tokens,
            "max_attempts": cfg.max_attempts,
        },
        "rate_limits": {"rpm": cfg.rpm, "tpm": cfg.tpm, "rpd": cfg.rpd},
        "orders": ["forward", "reverse"],
    }


def _check_resume(previous: dict, current: dict, keys: tuple[str, ...], what: str) -> None:
    changed = [k for k in keys if previous.get(k) != current.get(k)]
    if changed:
        raise ValueError(f"Não é possível retomar {what}: mudou {changed} desde o início")


def run_stage(kind: str, config: Config, resume: Path | None = None) -> Path:
    cases = load_cases()
    if kind == "pilot":
        cases = [pilot_case(cases)]
    api_key = get_secret("GEMINI_API_KEY")  # falha cedo, antes das reconstruções

    folder = paths.PROMPTS_DIR / "reconstruction"
    prompts, system = load_prompts(folder), load_system_prompt(folder)
    client = OllamaClient(config.reconstruction.ollama_url, config.reconstruction.timeout_s)
    manifest = build_manifest(kind, config, cases, prompts, system, client)

    if resume is None:
        run_dir = new_run_dir(kind)
        write_json(run_dir / "manifest.json", manifest)
    else:
        run_dir = resume if resume.is_absolute() else paths.ROOT / resume
        previous = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        _check_resume(previous, manifest, RESUME_KEYS, "a reconstrução")

    print(f"Execução: {run_dir.relative_to(paths.ROOT)}")
    print(f"{len(cases)} caso(s) x {len(combinations())} combinações\n", flush=True)
    results = run_reconstructions(cases, prompts, system, client, config.reconstruction, run_dir)
    print()
    print(format_summary(results))

    judge_prompt, judge_system = load_judge_prompts(paths.PROMPTS_DIR / "judge")
    judge_manifest = build_judge_manifest(config, judge_prompt, judge_system)
    judge_manifest_path = run_dir / "judge_manifest.json"
    if judge_manifest_path.is_file():
        previous = json.loads(judge_manifest_path.read_text(encoding="utf-8"))
        _check_resume(previous, judge_manifest, JUDGE_RESUME_KEYS, "o juiz")
    else:
        write_json(judge_manifest_path, judge_manifest)

    print(f"\nJuiz: {config.judge.model} (2 chamadas por caso)\n", flush=True)
    judge_client = GeminiClient(api_key, config.judge.timeout_s)
    try:
        judgments = run_judge(
            cases,
            results,
            judge_prompt,
            judge_system,
            judge_client,
            config.judge,
            run_dir,
            RUNS_DIR,
        )
    except DailyQuotaReached as exc:
        resume_hint = f"make {kind} RESUME={run_dir.relative_to(paths.ROOT)}"
        raise DailyQuotaReached(f"{exc}\nPara continuar depois: {resume_hint}") from exc
    print(f"\n{len(judgments)}/{2 * len(cases)} avaliações do juiz concluídas.\n")

    from smr.metrics.run import compute_metrics, format_metrics

    rows = compute_metrics(run_dir, paths.PROCESSED_DIR / "cases", build_embedder(config))
    consistency_data = json.loads((run_dir / "judge_consistency.json").read_text())
    print(format_metrics(rows, consistency_data))
    return run_dir


def format_summary(results: list[dict]) -> str:
    lines = [
        f"{'contexto':<10} {'prompt':<11} {'status':<8} {'tok. entrada':>12} {'tempo (s)':>10}"
    ]
    for r in sorted(results, key=lambda r: (r["case_id"], r["context"], r["prompt"])):
        lines.append(
            f"{r['context']:<10} {r['prompt']:<11} {r['status']:<8} "
            f"{r.get('input_tokens') or '-':>12} {r.get('wall_time_s') or '-':>10}"
        )
    valid = sum(r["status"] == "valid" for r in results)
    lines.append(f"\n{valid}/{len(results)} respostas válidas.")
    return "\n".join(lines)


__all__ = ["RUNS_DIR", "load_cases", "pilot_case", "run_stage"]
