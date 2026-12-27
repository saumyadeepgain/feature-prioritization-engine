import pandas as pd
import pytest

from src.capacity import evaluate_capacity_allocation, solve_knapsack_01


def test_estimates_are_never_rounded_down_to_fit():
    selected, value = solve_knapsack_01([1.04, 1.04], [10, 20], 2.0)
    assert (selected, value) == ([1], 20)


def test_tenths_fit_without_float_roundoff():
    assert solve_knapsack_01([0.1, 0.2], [1, 2], 0.3) == ([0, 1], 3)


@pytest.mark.parametrize("bad", [-1, 0, float("nan")])
def test_invalid_effort(bad):
    with pytest.raises(ValueError):
        solve_knapsack_01([bad], [1], 10)


def test_filtered_backlog_uses_positions():
    df = pd.read_csv("data/sample_backlog.csv").iloc[[1, 4, 7]]
    plans, summary = evaluate_capacity_allocation(df, capacity_budget=5)
    chosen = plans["Knapsack Optimal"].query("committed")
    assert set(chosen.feature_id) <= set(df.feature_id)
    assert chosen.effort.sum() <= 5
    assert chosen.value.sum() == pytest.approx(summary["Knapsack Optimal"]["total_value_captured"])
