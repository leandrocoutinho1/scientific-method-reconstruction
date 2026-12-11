"""Etapa de análise: tabelas e gráficos de uma execução em analysis/."""

from pathlib import Path

from smr import paths
from smr.analysis import tables
from smr.analysis.figures import write_figures
from smr.analysis.report import write_tables
from smr.runs import RUNS_DIR


def latest_run(root: Path = RUNS_DIR) -> Path:
    """Execução mais recente com métricas (pilotos não contam)."""
    candidates = (
        sorted(
            p
            for p in root.iterdir()
            if p.is_dir() and not p.name.endswith("_pilot") and (p / "metrics.csv").is_file()
        )
        if root.is_dir()
        else []
    )
    if not candidates:
        raise FileNotFoundError("Nenhuma execução com metrics.csv em runs/. Rode `make run`.")
    return candidates[-1]


def run_analysis(run_dir: Path, out_dir: Path = paths.ROOT / "analysis") -> list[Path]:
    rows = tables.load_rows(run_dir)
    consistency = tables.load_consistency(run_dir)
    results = write_tables(rows, consistency, out_dir / "tables", run_dir.name)
    figures = write_figures(results, consistency, out_dir / "figures")
    return [out_dir / "tables" / "resultados.md", *figures]
