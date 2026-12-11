"""Leitura de config/experiment.yaml."""

import hashlib
from dataclasses import dataclass
from pathlib import Path

import yaml

from smr import paths

DEFAULT_CONFIG = paths.ROOT / "config" / "experiment.yaml"


@dataclass(frozen=True)
class CorpusConfig:
    raw_dir: Path
    limit: int | None


@dataclass(frozen=True)
class GrobidConfig:
    url: str
    timeout_s: int


@dataclass(frozen=True)
class CrossrefConfig:
    enabled: bool
    timeout_s: int


@dataclass(frozen=True)
class CasesConfig:
    min_words: int
    max_words: int
    leakage_ngram: int


@dataclass(frozen=True)
class ReconstructionConfig:
    ollama_url: str
    model: str
    temperature: float
    seed: int
    num_ctx: int
    num_predict: int
    timeout_s: int
    max_attempts: int


@dataclass(frozen=True)
class MetricsConfig:
    embedding_model: str


@dataclass(frozen=True)
class JudgeConfig:
    provider: str
    model: str
    temperature: float
    seed: int
    thinking_level: str | None
    max_output_tokens: int
    timeout_s: int
    max_attempts: int
    rpm: int
    tpm: int
    rpd: int


@dataclass(frozen=True)
class Config:
    seed: int
    corpus: CorpusConfig
    cases: CasesConfig
    grobid: GrobidConfig
    crossref: CrossrefConfig
    reconstruction: ReconstructionConfig
    metrics: MetricsConfig
    judge: JudgeConfig
    sha256: str


def load_config(path: Path = DEFAULT_CONFIG) -> Config:
    raw = path.read_bytes()
    data = yaml.safe_load(raw)
    corpus = data["corpus"]
    limit = corpus.get("limit")
    if limit is not None and (not isinstance(limit, int) or limit <= 0):
        raise ValueError(f"corpus.limit deve ser null ou inteiro positivo, não {limit!r}")
    return Config(
        seed=int(data["seed"]),
        corpus=CorpusConfig(raw_dir=paths.ROOT / corpus["raw_dir"], limit=limit),
        cases=CasesConfig(
            min_words=int(data["cases"]["min_words"]),
            max_words=int(data["cases"]["max_words"]),
            leakage_ngram=int(data["cases"]["leakage_ngram"]),
        ),
        grobid=GrobidConfig(
            url=data["grobid"]["url"].rstrip("/"),
            timeout_s=int(data["grobid"]["timeout_s"]),
        ),
        crossref=CrossrefConfig(
            enabled=bool(data.get("crossref", {}).get("enabled", False)),
            timeout_s=int(data.get("crossref", {}).get("timeout_s", 30)),
        ),
        reconstruction=ReconstructionConfig(
            ollama_url=data["reconstruction"]["ollama_url"].rstrip("/"),
            model=data["reconstruction"]["model"],
            temperature=float(data["reconstruction"]["temperature"]),
            seed=int(data["reconstruction"]["seed"]),
            num_ctx=int(data["reconstruction"]["num_ctx"]),
            num_predict=int(data["reconstruction"]["num_predict"]),
            timeout_s=int(data["reconstruction"]["timeout_s"]),
            max_attempts=int(data["reconstruction"]["max_attempts"]),
        ),
        metrics=MetricsConfig(embedding_model=data["metrics"]["embedding_model"]),
        judge=JudgeConfig(
            provider=data["judge"]["provider"],
            model=data["judge"]["model"],
            temperature=float(data["judge"]["temperature"]),
            seed=int(data["judge"]["seed"]),
            thinking_level=data["judge"].get("thinking_level"),
            max_output_tokens=int(data["judge"]["max_output_tokens"]),
            timeout_s=int(data["judge"]["timeout_s"]),
            max_attempts=int(data["judge"]["max_attempts"]),
            rpm=int(data["judge"]["rpm"]),
            tpm=int(data["judge"]["tpm"]),
            rpd=int(data["judge"]["rpd"]),
        ),
        sha256=hashlib.sha256(raw).hexdigest(),
    )
