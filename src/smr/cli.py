"""Ponto de entrada único: python -m smr <etapa>."""

import argparse
import sys

from smr import paths

STEPS = {
    "prepare": "extrai os artigos de data/raw (GROBID), sorteia lacunas e monta os contextos",
    "pilot": "roda o piloto (1 caso x 9 combinações)",
    "run": "roda a rodada final (reconstrução, juiz, métricas)",
    "analyze": "gera tabelas e gráficos em analysis/",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="smr", description=__doc__)
    sub = parser.add_subparsers(dest="step", required=True)
    for name, help_text in STEPS.items():
        sub.add_parser(name, help=help_text)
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


HANDLERS = {"prepare": prepare}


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
    return handler()
