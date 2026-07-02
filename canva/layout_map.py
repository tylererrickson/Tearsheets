"""Position-based field map for the 'PM Tearsheet' Canva design.

Canva assigns a fresh element_id to every element whenever a design is
copied, so element_ids can't be hardcoded across the 5 per-strategy
designs. Layout coordinates (top/left), however, are identical across
copies of the same template -- so every field here is located by its
(top, left) position in the richtexts/fills dump returned by
start-editing-transaction, not by element_id.

Each entry:
    position:  (top, left) to match against containerElement.position,
               rounded to 2 decimals.
    render(data) -> new text for that element (for text fields), or
               None for chart image boxes (handled separately).

`data` is the merged strategy dict (see scripts/generate_tearsheet.py's
deep_merge of data/_defaults.yaml + data/<strategy>.yaml).
"""

POSITION_TOLERANCE = 0.5


def _fmt_return(value):
    if value is None:
        return "—"
    if value == "TBD":
        return "INSERT"
    return f"{value:+.1f}"


def _split_prime_broker(prime_broker):
    if ", " in prime_broker:
        part1, part2 = prime_broker.split(", ", 1)
        return f"{part1},", part2
    return prime_broker, ""


TEXT_FIELDS = [
    {
        "field": "date_header",
        "position": (11.974, 703.547),
        "render": lambda d: f"Factsheet: {d['factsheet_month']}",
    },
    {
        "field": "overview_block",
        "position": (145.463, 30.656),
        "render": lambda d: (
            f"Strategy Overview\n{d['strategy']['description'].strip()}\n"
            f"Growth of $1,000 ({d['return_year']} YTD)\n"
            f"{d['strategy']['name']} Strategy vs. {d['performance']['growth_chart']['benchmark_label']}"
        ),
    },
    {
        "field": "fund_info_inception_aum",
        "position": (162.849, 553.922),
        "render": lambda d: (
            f"{d['fund_terms']['inception']} {d['fund_terms']['structure_domicile'][0]}\n"
            f"{d['fund_terms']['structure_domicile'][1]}\n"
            f"{d['fund_terms']['platform_aum']}\n"
            f"{d['fund_terms']['currency']}"
        ),
    },
    {
        "field": "fund_info_fees",
        "position": (262.849, 580),
        "render": lambda d: f"{d['fund_terms']['mgmt_fee']} {d['fund_terms']['incentive_fee']}",
    },
    {
        "field": "fund_info_min_subscription",
        "position": (162.849, 741.594),
        "render": lambda d: f"{d['fund_terms']['min_invest']} {d['fund_terms']['subscription']}",
    },
    {
        "field": "fund_info_redemption_prime_broker",
        "position": (212.849, 708.313),
        "render": lambda d: (
            lambda pb: (
                f"{d['fund_terms']['redemption']} {pb[0]}\n{pb[1]}\n"
                f"{d['fund_terms']['fund_admin']}\n{d['fund_terms']['mid_back_office']}"
            )
        )(_split_prime_broker(d["fund_terms"]["prime_broker"])),
    },
    {
        "field": "perf_char_col1_value_row1",
        "position": (710.473, 367),
        "render": lambda d: f"Value\n{d['performance']['characteristics']['annualized_vol'] or '[INSERT]'}",
    },
    {
        "field": "perf_char_col1_values_rest",
        "position": (748.727, 277.281),
        "render": lambda d: (
            f"{d['performance']['characteristics']['annualized_return'] or '[INSERT]'}\n"
            f"{d['performance']['characteristics']['sharpe'] or '[INSERT]'}\n"
            f"{d['performance']['characteristics']['max_drawdown'] or 'N/A'}"
        ),
    },
    {
        "field": "perf_char_col2_values",
        "position": (729.727, 703.953),
        "render": lambda d: (
            f"{d['performance']['characteristics']['best_month'] or '[INSERT]'}\n"
            f"{d['performance']['characteristics']['worst_month'] or '[INSERT]'}\n"
            f"{d['performance']['characteristics']['positive_months'] or '[INSERT]'}"
        ),
    },
    {
        "field": "returns_row_label",
        "position": (626.727, 41.313),
        "render": lambda d: (
            f"{d['return_year']} {d['strategy']['name']}\n"
            f"{d['performance']['growth_chart']['benchmark_label']}"
        ),
    },
    {
        "field": "pm_profile",
        "position": (875, 480.844),
        "render": lambda d: (
            f"{d['pm_profile']['name'] or '[INSERT PM NAME]'}"
            f"{', ' + d['pm_profile']['credentials'] if d['pm_profile'].get('credentials') else ''}"
            f" — {d['pm_profile']['title']}\n\n"
            f"{d['pm_profile']['bio'] or '[INSERT — years of experience, prior firms, and area of focus.]'}"
        ),
    },
    {
        "field": "commentary_and_disclosures",
        "position": (808.463, 30.656),
        "render": lambda d: (
            f"{d['factsheet_month']} Strategy Commentary\n"
            f"{d['commentary'] or '[INSERT — one paragraph on this month'+chr(39)+'s drivers within the ' + d['strategy']['name'] + ' strategy, key positioning changes, and outlook.]'}\n\n"
            f"Informational Purposes Only. {d['disclosures']['informational'].strip()}\n\n"
            f"Confidentiality. {d['disclosures']['confidentiality'].strip()}\n\n"
            f"Registration. {d['disclosures']['registration'].strip()}"
        ),
    },
]

# Each of the 12 months + YTD is its own text element combining the month
# label and "{strategy_value} {benchmark_value}" on the next line.
MONTH_POSITIONS = {
    "Jan": (607.971, 166.094), "Feb": (607.971, 217.422), "Mar": (607.971, 268.75),
    "Apr": (607.971, 323.188), "May": (607.971, 382.625), "Jun": (607.971, 431.422),
    "Jul": (607.971, 471.875), "Aug": (607.971, 510.813), "Sep": (607.971, 556.953),
    "Oct": (607.971, 601.047), "Nov": (607.971, 645.391), "Dec": (607.971, 692.547),
    "YTD": (607.971, 742.75),
}


def build_month_fields(data):
    months = data["performance"]["monthly_returns"]["months"]
    strat = data["performance"]["monthly_returns"]["strategy"]
    bench = data["performance"]["monthly_returns"]["benchmark"]
    fields = []
    for i, month in enumerate(months):
        pos = MONTH_POSITIONS.get(month)
        if not pos:
            continue
        strat_v = strat[i] if i < len(strat) else None
        bench_v = bench[i] if i < len(bench) else None
        fields.append({
            "field": f"month_{month}",
            "position": pos,
            "text": f"{month}\n{_fmt_return(strat_v)} {_fmt_return(bench_v)}",
        })
    ytd_pos = MONTH_POSITIONS["YTD"]
    fields.append({
        "field": "month_YTD",
        "position": ytd_pos,
        "text": f"YTD\n{_fmt_return(data['performance']['monthly_returns']['strategy_ytd'])} "
                f"{_fmt_return(data['performance']['monthly_returns']['benchmark_ytd'])}",
    })
    return fields


# Chart image target boxes (top, left, width, height) in page pixels.
# These replace the old mixed image+text chart constructions with one
# self-contained, freshly generated PNG per chart.
GROWTH_CHART_BOX = {"top": 405, "left": 31, "width": 361, "height": 168}
RISK_RETURN_CHART_BOX = {"top": 405, "left": 417, "width": 364, "height": 168}

# element_ids to delete on the ONE-TIME migration that consolidates the
# old mixed image+text charts into single images. Positions, not IDs,
# since this only ever runs once per design copy right after it's created.
GROWTH_CHART_CLEANUP_POSITIONS = [
    (505.516, 50.188), (425.531, 45), (452.156, 45), (478.891, 45), (532.25, 50.188),
    (539.25, 60.734), (539.25, 119.516), (539.25, 181.328), (539.25, 242.906),
    (539.25, 306.016), (539.25, 367.234),
    (414.151, 355.703), (451.917, 355.703),
    (561.217, 128.953),
]
RISK_RETURN_CHART_CLEANUP_POSITIONS = [
    (413.312, 438.234), (434.891, 438.234), (456.484, 438.234), (478.078, 438.234),
    (499.656, 441.719), (521.25, 441.719),
    (528.25, 444.688), (528.25, 509.953), (528.25, 573.469), (528.25, 638.734),
    (528.25, 703.984), (528.25, 769.25),
    (537.924, 576.016), (466.73, 391.551), (443.994, 497.094),
]
