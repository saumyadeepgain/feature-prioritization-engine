"""CLI comparing plain, dependency-aware and high-effort guarded release plans."""
from __future__ import annotations

import argparse
import csv
import json
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

from src.release_constraints import Feature, number, solve_release


def serial(value):
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError(type(value))


def report(backlog: Path, config: Path) -> dict:
    with backlog.open(encoding="utf-8-sig", newline="") as file:
        records = list(csv.DictReader(file))
    constraints = json.loads(config.read_text(encoding="utf-8"))
    by_id = [record["feature_id"] for record in records]
    if not set(constraints["requires"]).issubset(by_id):
        raise ValueError("Unknown feature in prerequisite config keys")
    modes = {}
    for name, scenarios, active in (
        ("unconstrained_likely", ("likely",), False),
        ("constrained_likely", ("likely",), True),
        ("constrained_high_guard", ("likely", "high"), True),
    ):
        budgets = {s: number(constraints["budgets"][s], s) for s in scenarios}
        items = []
        for row in records:
            key = row["feature_id"]
            impact = number(row["impact"], key)
            confidence = number(row["confidence_score"], key)
            if confidence > 1:
                raise ValueError(f"{key}: confidence must be within [0,1]")
            likely = number(row["effort"], key, positive=True)
            high = number(row["effort_max"], key, positive=True)
            if high < likely:
                raise ValueError(f"{key}: high effort below likely effort")
            efforts = {"likely": likely, "high": high}
            items.append(Feature(
                key, impact * confidence * 10, {s: efforts[s] for s in scenarios},
                tuple(constraints["requires"].get(key, [])) if active else (),
            ))
        plan = solve_release(items, budgets, mandatory=constraints["mandatory"] if active else (),
                             exclusions=constraints["exclusions"] if active else ())
        selected = set(plan.selected)
        detail = asdict(plan)
        detail["plan_budgets"] = budgets
        detail["high_effort_if_selected"] = sum(
            (number(r["effort_max"], r["feature_id"]) for r in records if r["feature_id"] in selected), Decimal(0)
        ) if plan.feasible else None
        modes[name] = detail
    return {"scope": "Illustrative planning scenarios only", "features": len(records),
            "objective": "10 * impact * confidence_score, identical to existing capacity default",
            "assumptions": constraints["assumption_notes"], "scenarios": modes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backlog", type=Path, default=Path("data/sample_backlog.csv"))
    parser.add_argument("--constraints", type=Path, default=Path("data/release_constraints_demo.json"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(report(args.backlog, args.constraints), default=serial, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(result, encoding="utf-8")
    print(result, end="")


if __name__ == "__main__":
    main()
