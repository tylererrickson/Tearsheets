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
        "text.parse_math": False,
    }
)


def _fig_to_data_uri(fig):
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=200, bbox_inches="tight", transparent=True)
    plt.close(fig)
    buf.seek(0)
    encoded = base64.b64encode(buf.read()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _save_fixed_size_png(fig, path, width_px, height_px, dpi=150):
    """Save fig as an exact width_px x height_px PNG (no bbox_inches='tight',
    which would let matplotlib resize the canvas). Canva places images by
    fixed pixel box, so the output must match that box exactly."""
    fig.set_size_inches(width_px / dpi, height_px / dpi)
    fig.savefig(path, format="png", dpi=dpi, transparent=True)
    plt.close(fig)


def placeholder_chart_png(path, width_px, height_px, message):
    """A dashed-border placeholder image for when a chart lacks the data it needs."""
    fig, ax = plt.subplots()
    ax.axis("off")
    for spine in ax.spines.values():
        spine.set_visible(False)
    rect = plt.Rectangle((0.02, 0.02), 0.96, 0.96, transform=ax.transAxes,
                          fill=False, edgecolor="#e0a479", linestyle="--", linewidth=1.2)
    ax.add_patch(rect)
    ax.text(0.5, 0.5, message, transform=ax.transAxes, ha="center", va="center",
             fontsize=8, color="#b3491f", style="italic", wrap=True)
    _save_fixed_size_png(fig, path, width_px, height_px)


def growth_chart_png(path, width_px, height_px, months, strategy_values,
                      benchmark_values, strategy_label, benchmark_label):
    """Self-contained growth-of-$1,000 chart (axes, ticks, endpoint labels,
    legend all baked into the image) sized to an exact pixel box, for
    swapping into Canva via update_fill/insert_fill."""
    if not months or not strategy_values or all(v is None for v in strategy_values):
        placeholder_chart_png(
            path, width_px, height_px,
            f"[INSERT GROWTH CHART — needs {strategy_label}'s monthly returns]")
        return

    fig, ax = plt.subplots()
    x = list(range(len(months)))

    def _plot_series(values, color, label, style):
        pts = [(i, v) for i, v in zip(x, values) if v is not None]
        if not pts:
            return None
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color=color, linewidth=2.0, linestyle=style,
                 marker="o" if style == "-" else None, markersize=3, label=label, zorder=3)
        return ys[-1]

    strategy_last = _plot_series(strategy_values, TEAL, strategy_label, "-")
    benchmark_last = None
    if benchmark_values:
        benchmark_last = _plot_series(benchmark_values, BENCHMARK_GRAY, benchmark_label, "--")

    for value, color in ((strategy_last, NAVY), (benchmark_last, MUTED)):
        if value is None:
            continue
        idx = len(x) - 1
        ax.annotate(f"${value:,.0f}", (idx, value), textcoords="offset points",
                     xytext=(0, 6), fontsize=6, fontweight="bold", color=color, ha="center")

    ax.set_xticks(x)
    ax.set_xticklabels(months, fontsize=6, color=MUTED)
    ax.yaxis.set_major_formatter(lambda v, pos: f"${v:,.0f}")
    ax.tick_params(axis="y", labelsize=6, colors=MUTED)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)

    legend_bits = []
    if strategy_last is not None:
        pct = strategy_last / 10 - 100
        legend_bits.append(f"{strategy_label}: ${strategy_last:,.0f} ({pct:+.1f}%)")
    if benchmark_last is not None:
        pct = benchmark_last / 10 - 100
        legend_bits.append(f"- - {benchmark_label}: ${benchmark_last:,.0f} ({pct:+.1f}%)")
    if legend_bits:
        fig.text(0.5, 0.02, "   ".join(legend_bits), fontsize=5.8, color=NAVY,
                  fontweight="bold", ha="center", va="bottom")

    fig.subplots_adjust(left=0.16, right=0.97, top=0.88, bottom=0.28)
    _save_fixed_size_png(fig, path, width_px, height_px)


def risk_return_chart_png(path, width_px, height_px, strategy_vol, strategy_return,
                           strategy_label, benchmark_vol, benchmark_return, benchmark_label):
    """Self-contained risk/return scatter (axes, ticks, point labels all
    baked into the image) sized to an exact pixel box."""
    if strategy_vol is None or strategy_return is None:
        placeholder_chart_png(
            path, width_px, height_px,
            f"[INSERT RISK/RETURN CHART — needs {strategy_label}'s annualized vol & return]")
        return

    fig, ax = plt.subplots()

    if benchmark_vol is not None and benchmark_return is not None:
        ax.scatter([benchmark_vol], [benchmark_return], s=140, color=BENCHMARK_GRAY,
                    edgecolor="white", linewidth=1, zorder=2)
        ax.annotate(benchmark_label, (benchmark_vol, benchmark_return),
                     textcoords="offset points", xytext=(7, -4), fontsize=6.5, color=MUTED)

    ax.scatter([strategy_vol], [strategy_return], s=220, color=TEAL_LIGHT,
                edgecolor=NAVY, linewidth=1.2, zorder=3)
    ax.annotate(strategy_label, (strategy_vol, strategy_return),
                 textcoords="offset points", xytext=(7, 5), fontsize=7,
                 fontweight="bold", color=NAVY)

    max_axis = max(strategy_vol, strategy_return, benchmark_vol or 0, benchmark_return or 0)
    limit = max(max_axis * 1.6, 5)
    ax.set_xlim(0, limit)
    ax.set_ylim(0, limit)
    ax.set_xlabel("Annualized Volatility (%)", fontsize=6.5, color=MUTED)
    ax.set_ylabel("Annualized Return (%)", fontsize=6.5, color=MUTED)
    ax.tick_params(labelsize=6.5, colors=MUTED)
    ax.grid(color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.spines["left"].set_color(GRID)

    fig.subplots_adjust(left=0.14, right=0.97, top=0.95, bottom=0.2)
    _save_fixed_size_png(fig, path, width_px, height_px)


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
