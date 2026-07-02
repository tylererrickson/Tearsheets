# Tearsheets

Generates per-strategy portfolio-manager tearsheets for the Riptide Opportunities
Fund, styled to match the firm's standard factsheet template.

Unlike the master fund factsheet (which shows exposure and attribution *across*
strategies), each generated tearsheet covers a single strategy in depth:
strategy overview, performance (growth chart, monthly returns, risk/return
profile), performance characteristics, risk guardrails, monthly commentary,
and the portfolio manager's profile.

## Setup

```
pip install -r requirements.txt
```

WeasyPrint (PDF rendering) needs Pango/Cairo system libraries. On Debian/Ubuntu:

```
apt-get install libpango-1.0-0 libpangocairo-1.0-0 libcairo2
```

## Usage

Generate one strategy's tearsheet:

```
python scripts/generate_tearsheet.py data/macro.yaml
```

Generate all strategies at once:

```
python scripts/generate_tearsheet.py --all
```

Output HTML + PDF land in `output/`. Add `--html-only` to skip PDF rendering
(e.g. if WeasyPrint's system libs aren't installed) and just inspect the HTML.

## Adding or editing a strategy

Each strategy is one YAML file in `data/` (e.g. `data/macro.yaml`). Shared
values — firm info, risk guardrails, disclosures, the factsheet month — live
in `data/_defaults.yaml` and are merged underneath every strategy file, so you
only need to override what's different for that strategy.

To add a new strategy, copy an existing file in `data/` and update the
`strategy` block plus performance fields.

## Placeholder tokens

The source factsheet only reports performance data (returns, volatility,
Sharpe, drawdown, PM bios) at the whole-fund level — not broken out per
strategy. Fields the template can't populate from that source show as an
orange `[INSERT ...]` pill in the rendered output:

- Portfolio manager name, credentials, and bio
- Strategy-level monthly/YTD returns, volatility, Sharpe, drawdown, beta
- Monthly strategy commentary

Known values (allocation %, manager count per strategy, platform-wide risk
guardrails, SPX benchmark returns) are filled in from the source factsheet.
Fill in the placeholders in each `data/*.yaml` file with real data before
distributing — search the generated HTML/PDF for "INSERT" to find every gap.

## Files

- `templates/tearsheet.html.j2` — the tearsheet layout (edit this to change
  the design for every strategy at once)
- `scripts/charts.py` — renders the growth-of-$1,000 line chart and the
  risk/return scatter as embedded PNGs; returns `None` (→ placeholder box)
  when the underlying data is missing
- `scripts/generate_tearsheet.py` — merges defaults + strategy YAML, renders
  the template, writes HTML/PDF to `output/`
- `data/_defaults.yaml` — firm info, guardrails, disclosures shared by all
  strategies
- `data/*.yaml` — one file per strategy
