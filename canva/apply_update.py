#!/usr/bin/env python3
"""Build a Canva update plan for one strategy's tearsheet.

This does NOT call Canva itself -- there's no API credential available
to a standalone script in this environment. Instead it does the
deterministic parts (merge YAML data, generate chart PNGs, match fields
to element_ids by position) and writes a "plan" JSON that a Claude Code
session with the Canva connector executes via start-editing-transaction /
perform-editing-operations / commit-editing-transaction.

Usage:
    python canva/apply_update.py macro --richtexts path/to/richtexts_dump.json

The richtexts dump is the raw JSON returned by start-editing-transaction
(or perform-editing-operations) for the target design -- fetch it live
each run since element_ids differ per design copy.

Output:
    canva/charts/<strategy>_growth.png
    canva/charts/<strategy>_riskreturn.png
    canva/plans/<strategy>_plan.json
"""

import argparse
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import charts
from generate_tearsheet import deep_merge, DATA_DIR  # noqa: E402

import layout_map

ROOT = Path(__file__).parent.parent
CHARTS_DIR = Path(__file__).parent / "charts"
PLANS_DIR = Path(__file__).parent / "plans"


def load_data(strategy):
    defaults = yaml.safe_load((DATA_DIR / "_defaults.yaml").read_text())
    strategy_data = yaml.safe_load((DATA_DIR / f"{strategy}.yaml").read_text())
    data = deep_merge(defaults, strategy_data)
    data.setdefault("return_year", "2026")
    return data


def find_element_at(richtexts, position, tolerance=layout_map.POSITION_TOLERANCE):
    top, left = position
    for entry in richtexts:
        pos = entry.get("containerElement", {}).get("position", {})
        if abs(pos.get("top", -9999) - top) <= tolerance and abs(pos.get("left", -9999) - left) <= tolerance:
            return entry["element_id"]
    return None


def find_image_in_box(fills, box, tolerance=3):
    for entry in fills:
        pos = entry.get("containerElement", {}).get("position", {})
        if (abs(pos.get("top", -9999) - box["top"]) <= tolerance
                and abs(pos.get("left", -9999) - box["left"]) <= tolerance):
            return entry["element_id"]
    return None


def build_plan(strategy, richtexts_dump):
    data = load_data(strategy)
    richtexts = richtexts_dump.get("richtexts", [])
    fills = richtexts_dump.get("fills", [])
    page_id = richtexts_dump.get("pages", [{}])[0].get("page_id")

    text_ops = []
    unmatched_fields = []
    for spec in layout_map.TEXT_FIELDS:
        element_id = find_element_at(richtexts, spec["position"])
        if element_id is None:
            unmatched_fields.append(spec["field"])
            continue
        text_ops.append({"type": "replace_text", "element_id": element_id, "text": spec["render"](data)})

    for spec in layout_map.build_month_fields(data):
        element_id = find_element_at(richtexts, spec["position"])
        if element_id is None:
            unmatched_fields.append(spec["field"])
            continue
        text_ops.append({"type": "replace_text", "element_id": element_id, "text": spec["text"]})

    legacy_delete_ids = []
    for pos in layout_map.GROWTH_CHART_CLEANUP_POSITIONS + layout_map.RISK_RETURN_CHART_CLEANUP_POSITIONS:
        eid = find_element_at(richtexts, pos, tolerance=2)
        if eid:
            legacy_delete_ids.append(eid)

    CHARTS_DIR.mkdir(exist_ok=True)
    growth_path = CHARTS_DIR / f"{strategy}_growth.png"
    riskreturn_path = CHARTS_DIR / f"{strategy}_riskreturn.png"

    gc = data["performance"]["growth_chart"]
    charts.growth_chart_png(
        str(growth_path), layout_map.GROWTH_CHART_BOX["width"], layout_map.GROWTH_CHART_BOX["height"],
        gc["months"], gc["strategy_values"], gc.get("benchmark_values"),
        data["strategy"]["name"], gc.get("benchmark_label", "Benchmark"),
    )
    rr = data["performance"]["risk_return"]
    charts.risk_return_chart_png(
        str(riskreturn_path), layout_map.RISK_RETURN_CHART_BOX["width"], layout_map.RISK_RETURN_CHART_BOX["height"],
        rr.get("strategy_vol"), rr.get("strategy_return"), data["strategy"]["name"],
        rr.get("benchmark_vol"), rr.get("benchmark_return"), rr.get("benchmark_label", "Fund"),
    )

    growth_existing = find_image_in_box(fills, layout_map.GROWTH_CHART_BOX)
    riskreturn_existing = find_image_in_box(fills, layout_map.RISK_RETURN_CHART_BOX)

    plan = {
        "strategy": strategy,
        "page_id": page_id,
        "text_ops": text_ops,
        "unmatched_fields": unmatched_fields,
        "legacy_chart_element_ids_to_delete": legacy_delete_ids,
        "charts": {
            "growth": {
                "local_png": str(growth_path),
                "box": layout_map.GROWTH_CHART_BOX,
                "existing_element_id": growth_existing,
                "action": "update_fill" if growth_existing else "insert_fill",
            },
            "risk_return": {
                "local_png": str(riskreturn_path),
                "box": layout_map.RISK_RETURN_CHART_BOX,
                "existing_element_id": riskreturn_existing,
                "action": "update_fill" if riskreturn_existing else "insert_fill",
            },
        },
    }

    PLANS_DIR.mkdir(exist_ok=True)
    plan_path = PLANS_DIR / f"{strategy}_plan.json"
    plan_path.write_text(json.dumps(plan, indent=2))
    return plan_path, plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("strategy", help="Strategy key matching data/<strategy>.yaml, e.g. macro")
    parser.add_argument("--richtexts", required=True, type=Path,
                         help="Path to a JSON dump of the design's richtexts/fills/pages "
                              "(the raw response from start-editing-transaction)")
    args = parser.parse_args()

    dump = json.loads(args.richtexts.read_text())
    plan_path, plan = build_plan(args.strategy, dump)

    print(f"wrote {plan_path}")
    print(f"  text_ops: {len(plan['text_ops'])}")
    if plan["unmatched_fields"]:
        print(f"  WARNING - fields with no matching element found: {plan['unmatched_fields']}")
    print(f"  legacy chart elements to delete: {len(plan['legacy_chart_element_ids_to_delete'])}")
    for name, chart in plan["charts"].items():
        print(f"  {name} chart: {chart['action']} -> {chart['local_png']}")


if __name__ == "__main__":
    main()
