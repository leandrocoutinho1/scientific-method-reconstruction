"""Ponto de entrada único: python -m smr <etapa>."""

import argparse
import sys

from smr import paths

STEPS = {
    "prepare": "extrai os artigos de data/raw (GROBID), sorteia lacunas e monta os contextos",
    "pilot": "roda o piloto: o caso com o maior contexto x 9 combinações",
    "run": "roda a rodada final: reconstrução, juiz e métricas",
    "analyze": "gera tabelas e gráficos em analysis/",
    "judge-discard": "arquiva as avaliações do juiz de uma execução para refazê-las",
    "metrics": "calcula as métricas de uma execução (metrics.csv e consistência do juiz)",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="smr", description=__doc__)
    sub = parser.add_subparsers(dest="step", required=True)
    for name, help_text in STEPS.items():
        step = sub.add_parser(name, help=help_text)
        if name == "analyze":
            step.add_argument(
                "--run", metavar="PASTA", help="pasta da execução (padrão: a mais recente)"
            )
        if name == "metrics":
            step.add_argument("--run", required=True, metavar="PASTA", help="pasta da execução")
        if name == "judge-discard":
            step.add_argument("--run", required=True, metavar="PASTA", help="pasta da execução")
            step.add_argument("--reason", required=True, help="motivo do descarte")
        if name in ("pilot", "run"):
            step.add_argument(
                "--resume",
                metavar="PASTA",
                help="retoma uma execução interrompida (ex.: runs/20261211T010000Z_pilot)",
            )
    return parser


def prepare() -> int:
    from smr.config import load_config
    from smr.corpus.crossref import CrossrefClient
    from smr.corpus.extract import format_index, run_extraction
    from smr.corpus.grobid import GrobidClient, GrobidError

    config = load_config()
    client = GrobidClient.from_config(config.grobid)
    crossref = CrossrefClient(config.crossref.timeout_s) if config.crossref.enabled else None
    from smr.cases.build import EligibilityRules
    from smr.cases.run import format_cases, run_cases

    rules = EligibilityRules(
        min_words=config.cases.min_words,
        max_words=config.cases.max_words,
        leakage_ngram=config.cases.leakage_ngram,
    )
    try:
        index = run_extraction(
            config.corpus.raw_dir, paths.INTERIM_DIR, paths.PROCESSED_DIR, client, crossref
        )
        print()
        print(format_index(index))
        print()
        cases, discarded = run_cases(
            paths.PROCESSED_DIR,
            [row["article_id"] for row in index],
            config.seed,
            config.corpus.limit,
            rules,
        )
    except (GrobidError, FileNotFoundError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    print(format_cases(cases, discarded))
    return 0


def reconstruct(kind: str, resume: str | None) -> int:
    from pathlib import Path

    from smr.config import load_config
    from smr.judge.runner import DailyQuotaReached
    from smr.llm.gemini import GeminiError
    from smr.llm.ollama import OllamaError
    from smr.pipeline import run_stage

    try:
        run_stage(kind, load_config(), Path(resume) if resume else None)
    except DailyQuotaReached as exc:
        print(f"\nPausado (nada foi perdido): {exc}", file=sys.stderr)
        return 3
    except (OllamaError, GeminiError, FileNotFoundError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    return 0


def judge_discard(run: str, reason: str) -> int:
    from pathlib import Path

    from smr.runs import discard_judge

    run_dir = Path(run) if Path(run).is_absolute() else paths.ROOT / run
    try:
        target = discard_judge(run_dir, reason)
    except FileNotFoundError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    print(f"Avaliações do juiz arquivadas em {target.relative_to(paths.ROOT)}")
    return 0


def metrics(run: str) -> int:
    import json
    from pathlib import Path

    from smr.config import load_config
    from smr.llm.ollama import OllamaError
    from smr.metrics.run import compute_metrics, format_metrics
    from smr.pipeline import build_embedder

    run_dir = Path(run) if Path(run).is_absolute() else paths.ROOT / run
    try:
        embedder = build_embedder(load_config())
        rows = compute_metrics(run_dir, paths.PROCESSED_DIR / "cases", embedder)
    except (FileNotFoundError, ValueError, OllamaError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    consistency_data = json.loads((run_dir / "judge_consistency.json").read_text())
    print(format_metrics(rows, consistency_data))
    print(f"\nGravado em {(run_dir / 'metrics.csv').relative_to(paths.ROOT)}")
    return 0


def analyze(run: str | None) -> int:
    from pathlib import Path

    from smr.analysis.run import latest_run, run_analysis

    try:
        if run:
            run_dir = Path(run) if Path(run).is_absolute() else paths.ROOT / run
        else:
            run_dir = latest_run()
        outputs = run_analysis(run_dir)
    except FileNotFoundError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    print(f"Análise de {run_dir.relative_to(paths.ROOT)}:")
    for output in outputs:
        print(f"  {output.relative_to(paths.ROOT)}")
    return 0


HANDLERS = {
    "analyze": lambda args: analyze(args.run),
    "metrics": lambda args: metrics(args.run),
    "judge-discard": lambda args: judge_discard(args.run, args.reason),
    "prepare": lambda args: prepare(),
    "pilot": lambda args: reconstruct("pilot", args.resume),
    "run": lambda args: reconstruct("run", args.resume),
}


def use_system_certificates() -> None:
    """Faz o Python confiar nos certificados do sistema operacional.

    Necessário em redes que inspecionam HTTPS com um certificado próprio
    (comum em redes corporativas): o sistema confia nele, mas a lista de
    certificados embutida no Python não.
    """
    import truststore

    truststore.inject_into_ssl()


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    use_system_certificates()
    handler = HANDLERS.get(args.step)
    if handler is None:
        print(f"Etapa '{args.step}' ainda não implementada.", file=sys.stderr)
        return 2
    return handler(args)
