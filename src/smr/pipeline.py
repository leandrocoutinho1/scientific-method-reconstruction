"""Orquestração das execuções (piloto e rodada final)."""

import json
from datetime import UTC, datetime
from pathlib import Path

from smr import paths
from smr.config import Config
from smr.llm.ollama import OllamaClient
from smr.reconstruction.prompts import combinations, load_prompts, load_system_prompt
from smr.reconstruction.runner import run_reconstructions
from smr.runs import RUNS_DIR, git_state, new_run_dir, sha256_file, write_json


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


def run_stage(kind: str, config: Config, resume: Path | None = None) -> Path:
    cases = load_cases()
    if kind == "pilot":
        cases = [pilot_case(cases)]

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
        keys = ("config_sha256", "prompts_sha256", "system_prompt_sha256", "model", "parameters")
        changed = [k for k in keys if previous.get(k) != manifest.get(k)]
        if changed:
            raise ValueError(f"Não é possível retomar: mudou {changed} desde o início da execução")

    print(f"Execução: {run_dir.relative_to(paths.ROOT)}")
    print(f"{len(cases)} caso(s) x {len(combinations())} combinações\n", flush=True)
    results = run_reconstructions(cases, prompts, system, client, config.reconstruction, run_dir)
    print()
    print(format_summary(results))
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
