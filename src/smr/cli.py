"""Ponto de entrada único: python -m smr <etapa>."""

import argparse
import sys

STEPS = {
    "verify-data": "confere os PDFs em data/raw contra data/manifest.csv",
    "prepare": "extrai artigos, sorteia lacunas e monta os contextos",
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


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    print(f"Etapa '{args.step}' ainda não implementada.", file=sys.stderr)
    return 2
