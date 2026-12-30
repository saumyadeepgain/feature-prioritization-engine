"""Exact small-backlog release planner with prerequisites and scenario budgets.

This additive module deliberately separates feasibility from impact scores. Its
input is estimated value/effort, not observed revenue or delivery probabilities.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

MAX_FEATURES = 20


def number(raw: Any, label: str, *, positive: bool = False) -> Decimal:
    if isinstance(raw, bool):
        raise ValueError(f"Invalid numeric value for {label}")
    try:
        value = Decimal(str(raw))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Invalid numeric value for {label}") from exc
    if not value.is_finite() or value < 0 or (positive and value <= 0):
        raise ValueError(f"Invalid numeric value for {label}")
    # Limit precision and magnitude so aggregate sums stay exact under Decimal's default context.
    if value > Decimal("1000000000") or value.as_tuple().exponent < -9:
        raise ValueError(f"Numeric range/precision exceeded for {label}")
    return value


@dataclass(frozen=True)
class Feature:
    feature_id: str
    value: Decimal
    effort: Mapping[str, Decimal]
    requires: tuple[str, ...] = ()


@dataclass(frozen=True)
class Plan:
    feasible: bool
    selected: tuple[str, ...]
    value: Decimal | None
    effort: Mapping[str, Decimal]
    diagnostics: tuple[str, ...]
    deferred: Mapping[str, tuple[str, ...]]
    states_visited: int


def solve_release(
    features: Sequence[Feature],
    budgets: Mapping[str, Decimal],
    *,
    mandatory: Sequence[str] = (),
    exclusions: Sequence[Sequence[str]] = (),
) -> Plan:
    """Maximize total value over feasible subsets, enforcing every scenario budget.

    Prerequisites must be selected in the same release, including indirect ones.
    Excluded pairs cannot occur together. Mandatory features and prerequisites
    are hard constraints, never silently dropped. Ties favor less effort in
    sorted scenario order, then lexicographically smaller sorted feature IDs.
    A scenario budget is a hard what-if cost limit, not a probability estimate.
    """
    if not features or len(features) > MAX_FEATURES:
        raise ValueError(f"Provide 1–{MAX_FEATURES} features for exact search")
    if not budgets or any(not isinstance(k, str) or not k for k in budgets):
        raise ValueError("Provide named scenario budgets")
    scenarios = tuple(sorted(budgets))
    limits = {k: number(budgets[k], k) for k in scenarios}
    by_id: dict[str, Feature] = {}
    for raw in features:
        key = raw.feature_id
        if not isinstance(key, str) or not key or key in by_id or len(key) > 80:
            raise ValueError("Feature IDs must be unique nonempty strings up to 80 characters")
        if set(raw.effort) != set(scenarios):
            raise ValueError(f"{key}: effort does not cover exactly the budget scenarios")
        if isinstance(raw.requires, str) or any(not isinstance(p, str) for p in raw.requires):
            raise ValueError(f"{key}: prerequisites must be IDs")
        if len(set(raw.requires)) != len(raw.requires):
            raise ValueError(f"{key}: duplicate prerequisite")
        by_id[key] = Feature(
            key, number(raw.value, key),
            {k: number(raw.effort[k], f"{key}/{k}", positive=True) for k in scenarios},
            tuple(raw.requires),
        )
    ids = set(by_id)
    if isinstance(mandatory, str) or any(not isinstance(x, str) or x not in ids for x in mandatory):
        raise ValueError("Unknown mandatory ID")
    for f in by_id.values():
        if any(x not in ids for x in f.requires):
            raise ValueError(f"{f.feature_id}: unknown prerequisite")
    conflict: dict[str, set[str]] = {key: set() for key in ids}
    for pair in exclusions:
        if isinstance(pair, str) or len(pair) != 2 or any(not isinstance(x, str) or x not in ids for x in pair):
            raise ValueError("Every exclusion must be a pair of known IDs")
        a, b = pair
        if a == b:
            raise ValueError("Cannot exclude a feature from itself")
        conflict[a].add(b)
        conflict[b].add(a)

    # A deterministic prerequisite-first order makes every selected subset unique.
    order: list[str] = []
    active: set[str] = set()
    visited: set[str] = set()
    closure: dict[str, set[str]] = {}

    def visit(key: str) -> None:
        if key in active:
            raise ValueError(f"Prerequisite cycle involves {key}")
        if key in visited:
            return
        active.add(key)
        need: set[str] = set()
        for parent in sorted(by_id[key].requires):
            visit(parent)
            need.add(parent)
            need.update(closure[parent])
        closure[key] = need
        active.remove(key)
        visited.add(key)
        order.append(key)

    for key in sorted(ids):
        visit(key)

    def effort_of(keys: set[str]) -> dict[str, Decimal]:
        return {s: sum((by_id[x].effort[s] for x in keys), Decimal(0)) for s in scenarios}

    required = set(mandatory)
    for key in mandatory:
        required.update(closure[key])
    required_effort = effort_of(required)
    failures = []
    for key in sorted(required):
        for other in sorted(conflict[key] & required):
            if key < other:
                failures.append(f"Mandatory closure conflicts: {key} and {other}")
    for s, spent in required_effort.items():
        if spent > limits[s]:
            failures.append(f"Mandatory closure exceeds {s} budget: {spent} > {limits[s]}")
    if failures:
        return Plan(False, (), None, {}, tuple(failures), {}, 0)

    # Branch upper bound is total remaining positive value; it never excludes a
    # feasible optimum. Decimal sums avoid rounding estimates down to fit budget.
    tail = [Decimal(0)] * (len(order) + 1)
    for idx in range(len(order) - 1, -1, -1):
        tail[idx] = tail[idx + 1] + by_id[order[idx]].value
    best_value: Decimal | None = None
    best_ids: tuple[str, ...] = ()
    best_cost: tuple[Decimal, ...] = ()
    states = 0

    def search(i: int, chosen: set[str], cost: tuple[Decimal, ...], value: Decimal) -> None:
        nonlocal best_value, best_ids, best_cost, states
        states += 1
        if best_value is not None and value + tail[i] < best_value:
            return
        if i == len(order):
            chosen_ids = tuple(sorted(chosen))
            if (best_value is None or value > best_value or
                    (value == best_value and (cost, chosen_ids) < (best_cost, best_ids))):
                best_value, best_ids, best_cost = value, chosen_ids, cost
            return
        f = by_id[order[i]]
        if f.feature_id not in required:
            search(i + 1, chosen, cost, value)
        if not all(x in chosen for x in f.requires) or conflict[f.feature_id] & chosen:
            return
        new_cost = tuple(v + f.effort[s] for s, v in zip(scenarios, cost, strict=True))
        if any(v > limits[s] for s, v in zip(scenarios, new_cost, strict=True)):
            return
        search(i + 1, chosen | {f.feature_id}, new_cost, value + f.value)

    search(0, set(), tuple(Decimal(0) for _ in scenarios), Decimal(0))
    if best_value is None:
        return Plan(False, (), None, {}, ("No release satisfies mandatory prerequisites and budgets",), {}, states)
    chosen = set(best_ids)
    deferred: dict[str, tuple[str, ...]] = {}
    for key in sorted(ids - chosen):
        needed = ({key} | closure[key]) - chosen
        added = chosen | needed
        reasons = []
        if len(needed) > 1:
            reasons.append("Requires unselected: " + ", ".join(sorted(needed - {key})))
        for a in sorted(added):
            for b in sorted(conflict[a] & added):
                if a < b:
                    reasons.append(f"Cannot add with exclusion {a}/{b}")
        for s, effort in effort_of(added).items():
            if effort > limits[s]:
                reasons.append(f"Adding closure exceeds {s} by {effort - limits[s]}")
        if not reasons:
            reasons.append("Not selected by objective/tie-break; compare alternate assumptions")
        deferred[key] = tuple(reasons)
    return Plan(True, best_ids, best_value, dict(zip(scenarios, best_cost, strict=True)), (), deferred, states)
