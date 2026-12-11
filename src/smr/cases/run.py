"""Etapa de casos: artigos normalizados -> casos com as três formas de contexto."""

import json
from pathlib import Path

from smr.cases.build import EligibilityRules, build_cases
from smr.cases.methods import methods_sections


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_articles(processed: Path, article_ids: list[str]) -> dict[str, dict]:
    folder = processed / "articles"
    return {
        aid: json.loads((folder / f"{aid}.json").read_text(encoding="utf-8")) for aid in article_ids
    }


def run_cases(
    processed: Path,
    article_ids: list[str],
    seed: int,
    limit: int | None,
    rules: EligibilityRules,
) -> tuple[list[dict], list[dict]]:
    articles = load_articles(processed, article_ids)
    methods = {aid: methods_sections(article) for aid, article in articles.items()}
    cases, discarded = build_cases(articles, methods, seed, limit, rules)

    cases_dir = processed / "cases"
    if cases_dir.is_dir():
        for old in cases_dir.glob("*.json"):
            old.unlink()
    for case in cases:
        _write_json(cases_dir / f"{case['case_id']}.json", case)

    summary = {
        "seed": seed,
        "limit": limit,
        "rules": vars(rules),
        "cases": [
            {k: v for k, v in case.items() if k not in ("removed_text", "contexts")}
            | {"est_tokens": {n: c["est_tokens"] for n, c in case["contexts"].items()}}
            for case in cases
        ],
        "discarded": discarded,
    }
    _write_json(processed / "cases.json", summary)
    return cases, discarded


def format_cases(cases: list[dict], discarded: list[dict]) -> str:
    lines = []
    for case in cases:
        tokens = case["contexts"]
        lines.append(f"{case['case_id']}")
        lines.append(f"  metodologia: {' | '.join(case['methods_sections'])}")
        lines.append(
            f'  lacuna: seção "{case["gap"]["section"]}", {case["gap"]["words"]} palavras, '
            f"sorteada entre {case['eligible_paragraphs']} elegíveis"
        )
        lines.append(
            "  ~tokens: vizinhos {n} | metodologia {m} | artigo completo {f}".format(
                n=tokens["neighbors"]["est_tokens"],
                m=tokens["methods"]["est_tokens"],
                f=tokens["full"]["est_tokens"],
            )
        )
    if discarded:
        lines.append("")
        lines.append("Artigos descartados:")
        lines.extend(f"  - {d['article_id']}: {d['reason']}" for d in discarded)
    lines.append("")
    lines.append(f"{len(cases)} casos gerados.")
    return "\n".join(lines)
