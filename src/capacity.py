"""
Module: capacity.py
Purpose: Models capacity-constrained product roadmapping. Solves knapsack optimization,
         simulates execution strategies (RICE vs WSJF vs Pure Impact), and generates
         cumulative value efficiency frontiers.
"""

from decimal import Decimal, ROUND_CEILING
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd

from src.scoring import calculate_rice, calculate_wsjf, sort_backlog


def solve_knapsack_01(
    weights: List[float], values: List[float], capacity: float, scale_factor: int = 10
) -> Tuple[List[int], float]:
    """Solve 0/1 Knapsack problem using Dynamic Programming with scaled integer weights.
    
    Parameters
    ----------
    weights : Feature efforts (person-weeks).
    values : Feature values (e.g. Impact * Confidence or Reach * Impact * Confidence).
    capacity : Total available engineering capacity.
    scale_factor : Multiplier to convert float weights into integer buckets.
    
    Returns
    -------
    Tuple containing (selected_indices, total_optimal_value).
    """
    if len(weights) != len(values):
        raise ValueError("Each effort requires a corresponding value")
    if not np.isfinite(capacity) or capacity < 0 or not isinstance(scale_factor, int) or scale_factor < 1:
        raise ValueError("Use nonnegative capacity and a positive integer scale factor")
    if not np.isfinite(values).all() or any(not np.isfinite(w) or w <= 0 for w in weights):
        raise ValueError("Values must be finite and efforts must be finite and positive")
    n = len(weights)
    # Conservative buckets keep fractional estimates within the actual budget.
    int_capacity = int(Decimal(str(capacity)) * scale_factor)
    int_weights = [
        int((Decimal(str(w)) * scale_factor).to_integral_value(rounding=ROUND_CEILING))
        for w in weights
    ]

    dp = np.zeros((n + 1, int_capacity + 1), dtype=float)

    for i in range(1, n + 1):
        w = int_weights[i - 1]
        v = values[i - 1]
        for c in range(int_capacity + 1):
            if w <= c:
                dp[i, c] = max(dp[i - 1, c], dp[i - 1, c - w] + v)
            else:
                dp[i, c] = dp[i - 1, c]

    # Backtrack to find selected items
    selected = []
    c = int_capacity
    for i in range(n, 0, -1):
        if dp[i, c] != dp[i - 1, c]:
            selected.append(i - 1)
            c -= int_weights[i - 1]

    selected.reverse()
    return selected, float(dp[n, int_capacity])


def evaluate_capacity_allocation(
    df: pd.DataFrame,
    capacity_budget: float = 25.0,
    value_metric: str = "effective_value",
) -> Tuple[Dict[str, pd.DataFrame], Dict[str, Dict]]:
    """Evaluate multiple prioritization strategies under a fixed capacity constraint.
    
    Strategies evaluated:
    1. RICE Greedy: Execute in order of RICE score
    2. WSJF Greedy: Execute in order of WSJF score
    3. Impact Greedy: Execute in order of raw Impact
    4. Knapsack Optimal: Optimal subset on the effort grid
    
    Returns
    -------
    Tuple containing:
    1. strategy_schedules: Dict of strategy_name -> detailed schedule DataFrame.
    2. summary_metrics: Dict of strategy_name -> summary KPIs (value captured, effort used).
    """
    if not np.isfinite(capacity_budget) or capacity_budget <= 0:
        raise ValueError("Capacity budget must be positive")
    # The optimizer returns positions, even if filtering left non-contiguous labels.
    work_df = df.reset_index(drop=True).copy()

    # Pre-calculate metrics if not present
    if "rice_score" not in work_df.columns:
        work_df["rice_score"] = calculate_rice(
            work_df["reach"], work_df["impact"], work_df["confidence_score"], work_df["effort"]
        )

    if "wsjf_score" not in work_df.columns:
        if "wsjf_user_business_value" in work_df.columns:
            _, work_df["wsjf_score"] = calculate_wsjf(
                work_df["wsjf_user_business_value"],
                work_df["wsjf_time_criticality"],
                work_df["wsjf_risk_reduction"],
                work_df["effort"],
            )
        else:
            work_df["wsjf_score"] = work_df["impact"] / work_df["effort"]

    # Define value metric: Default is expected impact * confidence * 10
    if value_metric == "effective_value":
        work_df["value"] = work_df["impact"] * work_df["confidence_score"] * 10.0
    elif value_metric == "reach_value":
        work_df["value"] = (work_df["reach"] * work_df["impact"] * work_df["confidence_score"]) / 1000.0
    else:
        work_df["value"] = work_df["impact"] * 10.0

    # Define strategy orderings
    orderings: Dict[str, pd.DataFrame] = {
        "RICE Priority": sort_backlog(work_df, primary_score_col="rice_score"),
        "WSJF Priority": sort_backlog(work_df, primary_score_col="wsjf_score"),
        "Pure Impact Priority": sort_backlog(work_df, primary_score_col="impact"),
    }

    strategy_schedules: Dict[str, pd.DataFrame] = {}
    summary_metrics: Dict[str, Dict] = {}

    for name, ordered_df in orderings.items():
        sched = ordered_df.copy()
        sched["cum_effort"] = sched["effort"].cumsum()
        sched["cum_value"] = sched["value"].cumsum()
        sched["committed"] = sched["cum_effort"] <= capacity_budget

        # First item that exceeds capacity
        overflow_idx = sched[sched["cum_effort"] > capacity_budget].index
        cutoff_fid = sched.loc[overflow_idx[0], "feature_id"] if len(overflow_idx) > 0 else "None"

        committed_items = sched[sched["committed"]]
        total_val = float(committed_items["value"].sum())
        total_eff = float(committed_items["effort"].sum())

        strategy_schedules[name] = sched
        summary_metrics[name] = {
            "features_shipped": len(committed_items),
            "effort_utilized": round(total_eff, 1),
            "capacity_left": round(capacity_budget - total_eff, 1),
            "utilization_pct": round((total_eff / capacity_budget) * 100, 1),
            "total_value_captured": round(total_val, 1),
            "cutoff_feature": cutoff_fid,
        }

    # 4. Knapsack Optimal
    weights = work_df["effort"].tolist()
    values = work_df["value"].tolist()
    selected_indices, opt_val = solve_knapsack_01(weights, values, capacity_budget)

    knapsack_df = work_df.copy()
    knapsack_df["committed"] = False
    knapsack_df.loc[selected_indices, "committed"] = True
    knapsack_committed = knapsack_df[knapsack_df["committed"]].copy()

    # Sort committed first, then remaining
    knapsack_ordered = pd.concat([knapsack_committed, knapsack_df[~knapsack_df["committed"]]]).reset_index(drop=True)
    knapsack_ordered["cum_effort"] = knapsack_ordered["effort"].cumsum()
    knapsack_ordered["cum_value"] = knapsack_ordered["value"].cumsum()

    strategy_schedules["Knapsack Optimal"] = knapsack_ordered
    knapsack_eff = float(knapsack_committed["effort"].sum())
    summary_metrics["Knapsack Optimal"] = {
        "features_shipped": len(selected_indices),
        "effort_utilized": round(knapsack_eff, 1),
        "capacity_left": round(capacity_budget - knapsack_eff, 1),
        "utilization_pct": round((knapsack_eff / capacity_budget) * 100, 1),
        "total_value_captured": round(opt_val, 1),
        "cutoff_feature": "N/A (Combinatorial)",
    }

    return strategy_schedules, summary_metrics
