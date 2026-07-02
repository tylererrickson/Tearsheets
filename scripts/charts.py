"""Chart rendering for the strategy tearsheet template.

Produces base64 PNG data URIs so charts can be embedded directly in the
HTML that WeasyPrint renders to PDF (no on-disk image paths to manage).
Any chart missing the data it needs returns None; the template falls
back to a placeholder box so the gap is obvious rather than silently
showing an empty chart.
"""

import base64
from io import BytesIO

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

NAVY = "#0d3049"
TEAL = "#1f8fae"
TEAL_LIGHT = "#7fc9d6"
GRID = "#dbe6ea"
MUTED = "#6b7b83"
BENCHMARK_GRAY = "#9aa5ab"

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 9,
        "axes.edgecolor": GRID,
        "axes.linewidth": 0.8,
    }
)


def _fig_to_data_uri(fig):
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=200, bbox_inches="tight", transparent=True)
    plt.close(fig)
    buf.seek(0)
    encoded = base64.b64encode(buf.read()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def growth_of_1000_chart(months, strategy_values, benchmark_values=None,
                          strategy_label="Strategy", benchmark_label="Benchmark"):
    """Line chart of $1,000 growth for the strategy (and optional benchmark)."""
    if not months or not strategy_values or all(v is None for v in strategy_values):
        return None

    fig, ax = plt.subplots(figsize=(5.2, 2.6))
    x = range(len(months))

    ax.plot(x, strategy_values, color=TEAL, linewidth=2.2, marker="o",
             markersize=3.5, label=strategy_label, zorder=3)

    if benchmark_values and any(v is not None for v in benchmark_values):
        ax.plot(x, benchmark_values, color=BENCHMARK_GRAY, linewidth=1.4,
                 linestyle="--", label=benchmark_label, zorder=2)

    last_val = next((v for v in reversed(strategy_values) if v is not None), None)
    if last_val is not None:
        last_idx = len(strategy_values) - 1 - list(reversed(strategy_values)).index(last_val)
        ax.annotate(f"${last_val:,.0f}", (last_idx, last_val),
                     textcoords="offset points", xytext=(0, 8),
                     fontsize=8, fontweight="bold", color=NAVY, ha="center")

    ax.set_xticks(list(x))
    ax.set_xticklabels(months, fontsize=7.5, color=MUTED)
    ax.tick_params(axis="y", labelsize=7.5, colors=MUTED)
    ax.grid(axis="y", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.legend(loc="upper left", frameon=False, fontsize=7.5)
    fig.tight_layout()
    return _fig_to_data_uri(fig)


def risk_return_chart(strategy_vol, strategy_return, strategy_label,
                       benchmark_vol=None, benchmark_return=None, benchmark_label="Fund"):
    """Scatter of annualized volatility (x) vs. annualized return (y)."""
    if strategy_vol is None or strategy_return is None:
        return None

    fig, ax = plt.subplots(figsize=(4.6, 2.6))

    if benchmark_vol is not None and benchmark_return is not None:
        ax.scatter([benchmark_vol], [benchmark_return], s=180, color=BENCHMARK_GRAY,
                    edgecolor="white", linewidth=1, zorder=2, label=benchmark_label)
        ax.annotate(benchmark_label, (benchmark_vol, benchmark_return),
                     textcoords="offset points", xytext=(8, -4), fontsize=7.5, color=MUTED)

    ax.scatter([strategy_vol], [strategy_return], s=260, color=TEAL_LIGHT,
                edgecolor=NAVY, linewidth=1.3, zorder=3, label=strategy_label)
    ax.annotate(strategy_label, (strategy_vol, strategy_return),
                 textcoords="offset points", xytext=(8, 4), fontsize=8,
                 fontweight="bold", color=NAVY)

    max_axis = max(strategy_vol, strategy_return, benchmark_vol or 0, benchmark_return or 0)
    limit = max(max_axis * 1.6, 5)
    ax.set_xlim(0, limit)
    ax.set_ylim(0, limit)
    ax.set_xlabel("Annualized Volatility (%)", fontsize=7.5, color=MUTED)
    ax.set_ylabel("Annualized Return (%)", fontsize=7.5, color=MUTED)
    ax.tick_params(labelsize=7.5, colors=MUTED)
    ax.grid(color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.spines["left"].set_color(GRID)
    fig.tight_layout()
    return _fig_to_data_uri(fig)
