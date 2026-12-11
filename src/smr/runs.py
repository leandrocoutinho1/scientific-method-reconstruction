"""Pastas de execução em runs/: uma pasta nova por execução, nunca editada depois."""

import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from smr import paths

RUNS_DIR = paths.ROOT / "runs"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_state() -> dict:
    def run(*args):
        result = subprocess.run(
            ["git", *args], cwd=paths.ROOT, capture_output=True, text=True, check=False
        )
        return result.stdout.strip()

    # Só arquivos versionados contam: a pasta da própria execução ainda não está no git.
    dirty = bool(run("status", "--porcelain", "--untracked-files=no"))
    return {"commit": run("rev-parse", "HEAD"), "dirty": dirty}


def new_run_dir(name: str, root: Path = RUNS_DIR) -> Path:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    run_dir = root / f"{stamp}_{name}"
    run_dir.mkdir(parents=True, exist_ok=False)
    return run_dir


JUDGE_FILES = ("judge_manifest.json", "judge_calls.jsonl", "judgments.jsonl")


def discard_judge(run_dir: Path, reason: str) -> Path:
    """Arquiva os arquivos do juiz numa subpasta, para refazer a avaliação com outro juiz.

    Nada é apagado: a tentativa descartada fica registrada dentro da execução.
    """
    present = [name for name in JUDGE_FILES if (run_dir / name).is_file()]
    if not present:
        raise FileNotFoundError(f"Nenhum arquivo do juiz em {run_dir}")
    model = "desconhecido"
    manifest = run_dir / "judge_manifest.json"
    if manifest.is_file():
        model = json.loads(manifest.read_text(encoding="utf-8")).get("model", model)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    target = run_dir / f"descartado_juiz_{model}_{stamp}"
    target.mkdir()
    for name in present:
        (run_dir / name).rename(target / name)
    write_json(
        target / "motivo.json",
        {"discarded_at": datetime.now(UTC).isoformat(), "model": model, "reason": reason},
    )
    return target


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: Path, record: dict) -> None:
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
