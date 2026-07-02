#!/usr/bin/env python3
"""Generate portfolio-manager strategy tearsheets from YAML data files.

Each strategy gets its own YAML file in data/ (e.g. data/macro.yaml).
Shared values (firm info, guardrails, disclosures, factsheet month) live
in data/_defaults.yaml and are merged underneath the per-strategy file.

Usage:
    python scripts/generate_tearsheet.py --all
    python scripts/generate_tearsheet.py data/macro.yaml
    python scripts/generate_tearsheet.py data/macro.yaml --html-only
"""

import argparse
import copy
import sys
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader

sys.path.insert(0, str(Path(__file__).parent))
import charts

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
TEMPLATE_DIR = ROOT / "templates"
OUTPUT_DIR = ROOT / "output"


def deep_merge(base, override):
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_context(strategy_path: Path) -> dict:
    defaults_path = DATA_DIR / "_defaults.yaml"
    defaults = yaml.safe_load(defaults_path.read_text()) if defaults_path.exists() else {}
    strategy_data = yaml.safe_load(strategy_path.read_text())
    context = deep_merge(defaults, strategy_data)

    perf = context["performance"]
    growth = perf["growth_chart"]
    context["growth_chart_uri"] = charts.growth_of_1000_chart(
        growth.get("months", []),
        growth.get("strategy_values"),
        growth.get("benchmark_values"),
        strategy_label=context["strategy"]["name"],
        benchmark_label=growth.get("benchmark_label", "Benchmark"),
    )

    rr = perf["risk_return"]
    context["risk_return_chart_uri"] = charts.risk_return_chart(
        rr.get("strategy_vol"),
        rr.get("strategy_return"),
        strategy_label=context["strategy"]["name"],
        benchmark_vol=rr.get("benchmark_vol"),
        benchmark_return=rr.get("benchmark_return"),
        benchmark_label=rr.get("benchmark_label", "Fund"),
    )

    guardrails = context.get("guardrails", [])
    context["half_guardrails"] = (len(guardrails) + 1) // 2

    return context


def render(strategy_path: Path, html_only: bool = False):
    context = load_context(strategy_path)
    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))
    template = env.get_template("tearsheet.html.j2")
    html = template.render(**context)

    OUTPUT_DIR.mkdir(exist_ok=True)
    slug = strategy_path.stem
    html_path = OUTPUT_DIR / f"{slug}_tearsheet.html"
    html_path.write_text(html)
    print(f"wrote {html_path}")

    if not html_only:
        from weasyprint import HTML
        pdf_path = OUTPUT_DIR / f"{slug}_tearsheet.pdf"
        HTML(string=html, base_url=str(TEMPLATE_DIR)).write_pdf(str(pdf_path))
        print(f"wrote {pdf_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_files", nargs="*", type=Path,
                         help="Strategy YAML file(s) under data/, e.g. data/macro.yaml")
    parser.add_argument("--all", action="store_true",
                         help="Generate a tearsheet for every strategy file in data/ "
                              "(all *.yaml files except _defaults.yaml)")
    parser.add_argument("--html-only", action="store_true",
                         help="Skip PDF rendering (useful without WeasyPrint's system deps)")
    args = parser.parse_args()

    if args.all:
        targets = sorted(p for p in DATA_DIR.glob("*.yaml") if p.stem != "_defaults")
    else:
        targets = args.data_files

    if not targets:
        parser.error("pass one or more data files, or use --all")

    for path in targets:
        render(path, html_only=args.html_only)


if __name__ == "__main__":
    main()
