"""Leitura de segredos: variáveis de ambiente ou arquivo .env na raiz (nunca versionado)."""

import os
from pathlib import Path

from smr import paths


def read_dotenv(path: Path) -> dict[str, str]:
    values = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")
    return values


def get_secret(name: str, dotenv: Path = paths.ROOT / ".env") -> str:
    value = os.environ.get(name) or read_dotenv(dotenv).get(name, "")
    if not value:
        raise ValueError(f"{name} não encontrada. Copie .env.example para .env e preencha {name}.")
    return value
