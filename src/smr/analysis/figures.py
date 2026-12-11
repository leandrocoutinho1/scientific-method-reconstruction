"""Gráficos da análise (PNG, para o TCC).

Cores: paleta categórica validada para daltonismo (3 primeiras cores, todos os
pares) para os prompts; rampas sequenciais de um só matiz para os mapas de
calor. Valores escritos nas barras e tabelas em analysis/tables (alívio para o
contraste baixo de duas das cores).
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from smr.analysis import tables as t  # noqa: E402

TEXT, TEXT_2, GRID = "#191919", "#666666", "#e6e6e6"
PROMPT_COLORS = {"simple": "#257de0", "structured": "#f47230", "detailed": "#00b894"}
BLUE_RAMP = LinearSegmentedColormap.from_list(
    "azul", ["#cce3fd", "#84b9f3", "#338ced", "#2370cd", "#0e3d7e"]
)
ORANGE_RAMP = LinearSegmentedColormap.from_list(
    "laranja", ["#fde3d3", "#f9b48d", "#f47230", "#c4521a", "#7a2f0b"]
)

plt.rcParams.update(
    {
        "font.size": 10,
        "axes.edgecolor": GRID,
        "axes.labelcolor": TEXT_2,
        "axes.titlecolor": TEXT,
        "axes.titlesize": 11,
        "xtick.color": TEXT_2,
        "ytick.color": TEXT_2,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
    }
)


def _combo_value(combos, context, prompt, key):
    return next(c[key] for c in combos if c["context"] == context and c["prompt"] == prompt)


def _luminance(rgba) -> float:
    r, g, b = rgba[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def heatmap(combos, key, title, unit_fmt, cmap, path: Path, vmin=None, vmax=None) -> None:
    data = [[_combo_value(combos, c, p, key) for p in t.PROMPTS] for c in t.CONTEXTS]
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    image = ax.imshow(data, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    ax.set_xticks(range(3), [t.PROMPT_LABELS[p] for p in t.PROMPTS])
    ax.set_yticks(range(3), [t.CONTEXT_LABELS[c] for c in t.CONTEXTS])
    ax.set_xlabel("Prompt")
    ax.set_ylabel("Contexto")
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for i, row in enumerate(data):
        for j, value in enumerate(row):
            color = "white" if _luminance(image.cmap(image.norm(value))) < 0.5 else TEXT
            ax.text(j, i, unit_fmt(value), ha="center", va="center", color=color, fontsize=11)
    # Separação de 2 px entre as células
    ax.set_xticks([x - 0.5 for x in range(1, 3)], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, 3)], minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="minor", length=0)
    ax.set_title(title, loc="left")
    fig.savefig(path)
    plt.close(fig)


def comma_axis(axis) -> None:
    """Separador decimal com vírgula nos eixos, como nos rótulos."""
    axis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
    )


def grouped_bars(ax, combos, key, title, fmt, ylim=None, label_size=7.5) -> None:
    width = 0.26
    for k, prompt in enumerate(t.PROMPTS):
        xs = [i + (k - 1) * width for i in range(3)]
        values = [_combo_value(combos, c, prompt, key) for c in t.CONTEXTS]
        bars = ax.bar(
            xs,
            values,
            width=width,
            color=PROMPT_COLORS[prompt],
            edgecolor="white",
            linewidth=1.5,
            label=t.PROMPT_LABELS[prompt],
            zorder=2,
        )
        for bar, value in zip(bars, values, strict=True):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height(),
                fmt(value),
                ha="center",
                va="bottom",
                fontsize=label_size,
                color=TEXT_2,
            )
    ax.set_xticks(range(3), [t.CONTEXT_LABELS[c] for c in t.CONTEXTS])
    ax.tick_params(axis="x", length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    if ylim:
        ax.set_ylim(*ylim)
    comma_axis(ax.yaxis)
    ax.set_title(title, loc="left")


def _br(digits):
    return lambda v: f"{v:.{digits}f}".replace(".", ",")


def write_figures(results: dict, consistency: dict, out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    combos = results["combos"]
    paths = []

    path = out / "mapa_nota_juiz.png"
    heatmap(combos, "judge_total", "Nota média do juiz (0–8)", _br(2), BLUE_RAMP, path, 0, 8)
    paths.append(path)

    path = out / "mapa_tempo_resposta.png"
    heatmap(combos, "response_time_s", "Tempo médio de resposta (s)", _br(1), ORANGE_RAMP, path)
    paths.append(path)

    # 2 x 2: na primeira linha as medidas pré-registradas, na segunda as exploratórias.
    fig, axes = plt.subplots(2, 2, figsize=(9, 6.6))
    panels = (
        ("judge_total", "Nota do juiz (0–8)", (0, 8)),
        ("token_f1", "Token F1", (0, 0.5)),
        ("semantic_similarity", "Similaridade semântica (BGE-M3)*", (0, 1)),
        ("fuzzy_ratio", "Semelhança aproximada (RapidFuzz)*", (0, 1)),
    )
    for ax, (key, title, ylim) in zip(axes.flat, panels, strict=True):
        grouped_bars(ax, combos, key, title, _br(2), ylim, label_size=8.5)
    axes[0][0].legend(title="Prompt", frameon=False, loc="upper left", fontsize=8, title_fontsize=8)
    fig.text(
        0,
        -0.02,
        "* Métricas exploratórias, acrescentadas após o congelamento do protocolo.",
        color=TEXT_2,
        fontsize=8,
    )
    fig.tight_layout()
    path = out / "metricas_por_combinacao.png"
    fig.savefig(path)
    plt.close(fig)
    paths.append(path)

    fig, ax = plt.subplots(figsize=(6, 3.6))
    grouped_bars(
        ax,
        combos,
        "invention_rate",
        "Taxa de invenção (nota de invenção < 2)",
        lambda v: f"{v:.0%}",
        (0, 1.1),
    )
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.legend(
        title="Prompt",
        frameon=False,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.12),
        fontsize=8,
        title_fontsize=8,
        ncols=3,
    )
    path = out / "taxa_invencao.png"
    fig.savefig(path)
    plt.close(fig)
    paths.append(path)

    fig, ax = plt.subplots(figsize=(6, 2.8))
    criteria = list(consistency["criteria"])
    rates = [consistency["criteria"][c]["identical_rate"] for c in criteria]
    bars = ax.barh(
        [t.CRITERIA_LABELS[c] for c in criteria],
        rates,
        color="#257de0",
        edgecolor="white",
        linewidth=1.5,
        height=0.55,
        zorder=2,
    )
    for bar, rate in zip(bars, rates, strict=True):
        ax.text(
            rate + 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"{rate:.0%}",
            va="center",
            fontsize=9,
            color=TEXT_2,
        )
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.invert_yaxis()
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    agree = consistency["best_agreement"], consistency["best_agreement_cases"]
    ax.set_title("Notas idênticas do juiz nas duas ordens", loc="left")
    ax.set_xlabel(
        f"Proporção das {consistency['pairs']} reconstruções · "
        f"mesma melhor reconstrução: {agree[0]} de {agree[1]} casos"
    )
    path = out / "consistencia_juiz.png"
    fig.savefig(path)
    plt.close(fig)
    paths.append(path)
    return paths
