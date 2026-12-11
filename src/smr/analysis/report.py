"""Gravação das tabelas (CSV e Markdown) e dos gráficos em analysis/."""

import csv
from pathlib import Path

from smr.analysis import tables as t


def _fmt(value, digits=3) -> str:
    if value is None:
        return "–"
    if isinstance(value, float):
        return f"{value:.{digits}f}".replace(".", ",")
    return str(value)


def _p(value: float) -> str:
    return "< 0,0001" if value < 0.0001 else _fmt(value, 4)


def _write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _md_table(headers: list[str], body: list[list[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(row) + " |" for row in body]
    return "\n".join(lines)


def write_tables(rows: list[dict], consistency: dict, out: Path, run_name: str) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    combos = t.by_combination(rows)
    effects = t.main_effects(rows)
    friedman = t.friedman_tests(rows)
    spearman = t.spearman_tests(rows)
    cases = t.per_case(rows)

    _write_csv(out / "por_combinacao.csv", combos)
    _write_csv(out / "por_caso_nota_juiz.csv", cases)
    _write_csv(out / "testes_friedman.csv", friedman)
    _write_csv(out / "correlacao_spearman.csv", spearman)

    md = [f"# Resultados — execução `{run_name}`", ""]
    md += [
        "Estudo exploratório com 10 casos (n = 10 por combinação). Gerado por `make analyze`.",
        "",
    ]

    md += ["## 1. Médias por combinação", ""]
    md.append(
        _md_table(
            [
                "Contexto",
                "Prompt",
                "Juiz (0–8)",
                "Vitórias",
                "Taxa de invenção",
                "Token F1",
                "ROUGE-L",
                "Semântica*",
                "Fuzzy*",
                "Razão de tamanho",
                "Tempo (s)",
                "Tokens de entrada",
            ],
            [
                [
                    t.CONTEXT_LABELS[c["context"]],
                    t.PROMPT_LABELS[c["prompt"]],
                    _fmt(c["judge_total"], 2),
                    _fmt(c["wins"]),
                    _fmt(c["invention_rate"], 2),
                    _fmt(c["token_f1"]),
                    _fmt(c["rouge_l_f1"]),
                    _fmt(c["semantic_similarity"]),
                    _fmt(c["fuzzy_ratio"]),
                    _fmt(c["length_ratio"], 2),
                    _fmt(c["response_time_s"], 1),
                    _fmt(c["input_tokens"], 0),
                ]
                for c in combos
            ],
        )
    )
    md += [
        "",
        "\\* Métricas exploratórias, acrescentadas após o congelamento do protocolo.",
        "Vitórias: vezes em que a combinação foi a melhor do caso, somando as duas ordens "
        "(20 no total).",
        "Taxa de invenção: proporção de reconstruções com nota final de invenção abaixo de 2.",
        "",
    ]

    md += ["## 2. Notas do juiz por critério (média, 0–2)", ""]
    md.append(
        _md_table(
            ["Contexto", "Prompt", *t.CRITERIA_LABELS.values()],
            [
                [
                    t.CONTEXT_LABELS[c["context"]],
                    t.PROMPT_LABELS[c["prompt"]],
                    *[_fmt(c[k], 2) for k in t.CRITERIA],
                ]
                for c in combos
            ],
        )
    )
    md.append("")

    md += ["## 3. Efeitos principais", ""]
    for factor, labels in (("context", t.CONTEXT_LABELS), ("prompt", t.PROMPT_LABELS)):
        title = (
            "Por contexto (média dos três prompts)"
            if factor == "context"
            else "Por prompt (média dos três contextos)"
        )
        md += [f"### {title}", ""]
        md.append(
            _md_table(
                ["Nível", *t.OUTCOMES.values(), "Tempo (s)"],
                [
                    [
                        labels[e["level"]],
                        *[_fmt(e[m], 3) for m in t.OUTCOMES],
                        _fmt(e["response_time_s"], 1),
                    ]
                    for e in effects[factor]
                ],
            )
        )
        md.append("")

    md += [
        "## 4. Testes de Friedman (exploratórios)",
        "",
        "Por caso, média dos níveis do outro fator; alfa = 0,05, "
        "sem correção para comparações múltiplas.",
        "",
    ]
    md.append(
        _md_table(
            ["Métrica", "Fator", "Casos", "χ²", "p", "p < 0,05"],
            [
                [
                    t.OUTCOMES[f["metric"]],
                    "Contexto" if f["factor"] == "context" else "Prompt",
                    _fmt(f["n_cases"]),
                    _fmt(f["chi2"], 2),
                    _fmt(f["p_value"], 4),
                    "sim" if f["significant"] else "não",
                ]
                for f in friedman
            ],
        )
    )
    md.append("")

    md += ["## 5. Consistência do juiz entre as duas ordens", ""]
    md.append(
        _md_table(
            ["Critério", "Notas idênticas", "Proporção", "Diferença absoluta média"],
            [
                [
                    t.CRITERIA_LABELS[k],
                    f"{v['identical']}/{consistency['pairs']}",
                    _fmt(v["identical_rate"], 2),
                    _fmt(v["mean_abs_diff"], 2),
                ]
                for k, v in consistency["criteria"].items()
            ],
        )
    )
    md += [
        "",
        f"Mesma melhor reconstrução nas duas ordens: {consistency['best_agreement']} de "
        f"{consistency['best_agreement_cases']} casos.",
        "",
    ]

    md += ["## 6. Correlação de Spearman com a nota do juiz", ""]
    md.append(
        _md_table(
            ["Métrica", "n", "ρ", "p"],
            [
                [t.OUTCOMES[s["metric"]], _fmt(s["n"]), _fmt(s["rho"], 3), _p(s["p_value"])]
                for s in spearman
            ],
        )
    )
    md.append("")

    md += ["## 7. Nota do juiz por caso", ""]
    combo_keys = [f"{c}|{p}" for c in t.CONTEXTS for p in t.PROMPTS]
    short = {
        "neighbors": "Viz",
        "methods": "Met",
        "full": "Art",
        "simple": "S",
        "structured": "E",
        "detailed": "D",
    }
    md.append(
        _md_table(
            ["Caso", *[f"{short[k.split('|')[0]]}-{short[k.split('|')[1]]}" for k in combo_keys]],
            [[c["case_id"][:40], *[_fmt(c.get(k), 1) for k in combo_keys]] for c in cases],
        )
    )
    md += [
        "",
        "Viz = vizinhos, Met = metodologia, Art = artigo completo; "
        "S = simples, E = estruturado, D = detalhado.",
        "",
    ]

    (out / "resultados.md").write_text("\n".join(md), encoding="utf-8")
    return {"combos": combos, "effects": effects, "friedman": friedman, "spearman": spearman}
