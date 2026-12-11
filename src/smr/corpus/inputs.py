"""Descoberta dos PDFs de entrada em data/raw."""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PdfInput:
    article_id: str
    path: Path
    sha256: str


def article_id_from_name(filename: str) -> str:
    """Id estável derivado do nome do arquivo: minúsculas, só [a-z0-9-], até 60 caracteres."""
    stem = Path(filename).stem.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", stem).strip("-")
    return slug[:60].rstrip("-") or "artigo"


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def list_pdfs(raw_dir: Path) -> list[PdfInput]:
    """Todos os PDFs da pasta, em ordem alfabética do nome do arquivo."""
    if not raw_dir.is_dir():
        raise FileNotFoundError(f"Pasta de entrada não encontrada: {raw_dir}")
    files = sorted(p for p in raw_dir.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")

    inputs, seen = [], {}
    for path in files:
        article_id = article_id_from_name(path.name)
        if article_id in seen:
            raise ValueError(
                f"Os arquivos '{seen[article_id]}' e '{path.name}' geram o mesmo id "
                f"'{article_id}'. Renomeie um deles."
            )
        seen[article_id] = path.name
        inputs.append(PdfInput(article_id=article_id, path=path, sha256=sha256_of(path)))
    return inputs
