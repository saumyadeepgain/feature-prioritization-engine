"""
Test Suite: Prioritization Engine Core
Validates mathematical correctness, edge cases, tie breaking, Monte Carlo simulations,
and capacity planning algorithms.
"""

import pytest
import numpy as np
import pandas as pd

from src.scoring import (
    calculate_rice,
    calculate_ice,
    calculate_wsjf,
    calculate_rice_additive,
    calculate_rice_geometric,
    sort_backlog,
    compute_single_factor_correlations,
    format_rice_audit,
)
from src.monte_carlo import sample_pert, run_monte_carlo_simulation
from src.sensitivity import evaluate_weighting_schemes, compute_effort_sensitivity_curve
from src.stakeholder import simulate_stakeholder_scores
from src.gaming import analyze_gaming_vulnerability
from src.capacity import solve_knapsack_01, evaluate_capacity_allocation


# --- 1. RICE, ICE, WSJF Mathematical Correctness ---

def test_rice_hand_calculation():
    """Verify RICE formula against exact hand-calculated ground truth:
    (Reach=10,000 * Impact=2.0 * Confidence=0.8) / Effort=4.0 = 4,000.0
    """
    reach = 10000
    impact = 2.0
    confidence = 0.8
    effort = 4.0
    expected = (10000 * 2.0 * 0.8) / 4.0  # 4000.0

    score = calculate_rice(reach, impact, confidence, effort)
    assert score == pytest.approx(4000.0, rel=1e-5)
    assert score == pytest.approx(expected, rel=1e-5)


def test_rice_weighted():
    """Verify exponential weighting in RICE formula:
    Reach=100, Impact=2.0 (w_i=2), Conf=1.0, Effort=2.0 (w_e=2)
    Numerator = 100^1 * (2^2) * 1^1 = 400
    Denominator = 2^2 = 4
    Score = 400 / 4 = 100.0
    """
    weights = {"reach": 1.0, "impact": 2.0, "confidence": 1.0, "effort": 2.0}
    score = calculate_rice(100, 2.0, 1.0, 2.0, weights=weights)
    assert score == pytest.approx(100.0, rel=1e-5)


def test_ice_calculation():
    """Verify ICE formula:
    Impact=3.0 * Confidence=0.8 * Ease=7.0 = 16.8
    """
    score = calculate_ice(3.0, 0.8, 7.0)
    assert score == pytest.approx(16.8, rel=1e-5)


def test_wsjf_calculation():
    """Verify SAFe WSJF formula:
    User Value=18, Time Criticality=12, Risk Reduction=10, Job Size=4.0
    Cost of Delay = 18 + 12 + 10 = 40
    WSJF = 40 / 4.0 = 10.0
    """
    cod, wsjf = calculate_wsjf(18, 12, 10, 4.0)
    assert cod == pytest.approx(40.0, rel=1e-5)
    assert wsjf == pytest.approx(10.0, rel=1e-5)


# --- 2. Robustness and Zero-Division Protection ---

def test_division_by_zero_guard():
    """Verify effort <= 0 is safely clamped to min_effort (0.1) without raising ZeroDivisionError."""
    score_zero = calculate_rice(1000, 1.0, 1.0, 0.0, min_effort=0.1)
    assert score_zero == pytest.approx(10000.0, rel=1e-5)

    score_negative = calculate_rice(1000, 1.0, 1.0, -5.0, min_effort=0.1)
    assert score_negative == pytest.approx(10000.0, rel=1e-5)

    _, wsjf_zero = calculate_wsjf(10, 10, 10, 0.0, min_job_size=0.1)
    assert wsjf_zero == pytest.approx(300.0, rel=1e-5)


# --- 3. Deterministic Tie-Breaking ---

def test_tie_breaking_hierarchy():
    """When scores are identical, tie breaks:
    1. Lower Effort wins
    2. Higher Confidence wins
    3. Alphabetical Feature ID
    """
    # Two features with identical RICE score = 1000
    # Feat A: (1000 * 1.0 * 1.0) / 1.0 = 1000  (Effort = 1.0)
    # Feat B: (2000 * 1.0 * 1.0) / 2.0 = 1000  (Effort = 2.0)
    df = pd.DataFrame([
        {"feature_id": "F_B", "title": "B", "rice_score": 1000.0, "effort": 2.0, "confidence_score": 1.0},
        {"feature_id": "F_A", "title": "A", "rice_score": 1000.0, "effort": 1.0, "confidence_score": 1.0},
    ])
    ranked = sort_backlog(df, primary_score_col="rice_score")
    # F_A must be rank 1 because effort 1.0 < 2.0
    assert ranked.iloc[0]["feature_id"] == "F_A"
    assert ranked.iloc[1]["feature_id"] == "F_B"


# --- 4. Formula Variants and Audit Strings ---

def test_formula_variants():
    """Test geometric mean and additive variants execute cleanly."""
    reach = np.array([1000.0, 5000.0])
    impact = np.array([1.0, 2.0])
    conf = np.array([0.8, 1.0])
    effort = np.array([2.0, 4.0])

    add_scores = calculate_rice_additive(reach, impact, conf, effort)
    assert len(add_scores) == 2
    assert np.all(add_scores >= 0)

    geom_scores = calculate_rice_geometric(reach, impact, conf, effort)
    assert len(geom_scores) == 2
    assert np.all(geom_scores > 0)


def test_format_rice_audit():
    audit_str = format_rice_audit(10000, 2.0, 0.8, 4.0, 4000.0)
    assert "(10,000 × 2.00 × 0.80) ÷ 4.00 = 4,000.00" == audit_str


# --- 5. Monte Carlo Simulation Engine ---

def test_pert_sampling_bounds():
    """Verify PERT samples strictly obey lower and upper bounds."""
    low = np.array([10.0, 100.0])
    mode = np.array([15.0, 150.0])
    high = np.array([30.0, 300.0])

    samples = sample_pert(low, mode, high, size=500, rng=np.random.default_rng(123))
    assert samples.shape == (500, 2)
    assert np.all(samples[:, 0] >= low[0])
    assert np.all(samples[:, 0] <= high[0])
    assert np.all(samples[:, 1] >= low[1])
    assert np.all(samples[:, 1] <= high[1])


def test_full_monte_carlo_pipeline():
    """Verify full Monte Carlo pipeline over sample dataset."""
    df = pd.read_csv("data/sample_backlog.csv")
    df["rice_score"] = calculate_rice(df["reach"], df["impact"], df["confidence_score"], df["effort"])

    summary_df, sim_scores, sim_ranks = run_monte_carlo_simulation(df, iterations=100, seed=42)
    assert len(summary_df) == len(df)
    assert sim_scores.shape == (100, len(df))
    assert sim_ranks.shape == (100, len(df))
    # Rank range must be 1 to N
    assert np.min(sim_ranks) == 1
    assert np.max(sim_ranks) == len(df)
    # Check probabilities are between 0 and 100
    assert np.all(summary_df["prob_top_5_pct"] >= 0.0)
    assert np.all(summary_df["prob_top_5_pct"] <= 100.0)


# --- 6. Sensitivity and Effort Curve ---

def test_sensitivity_weighting_and_correlations():
    df = pd.read_csv("data/sample_backlog.csv")
    res_df, corr_mat = evaluate_weighting_schemes(df)
    assert len(res_df) == len(df)
    assert "Balanced (Standard RICE)" in corr_mat.index
    assert corr_mat.loc["Balanced (Standard RICE)", "Balanced (Standard RICE)"] == pytest.approx(1.0)


def test_effort_sensitivity_curve():
    df = pd.read_csv("data/sample_backlog.csv")
    curve_df = compute_effort_sensitivity_curve(df, target_feature_id="F01", effort_range=(1.0, 10.0), steps=10)
    assert len(curve_df) == 10
    # As effort increases, RICE score must monotonically decrease
    scores = curve_df["score"].values
    assert np.all(np.diff(scores) <= 0)


# --- 7. Gaming Vulnerability Stress Test ---

def test_gaming_vulnerability():
    df = pd.read_csv("data/sample_backlog.csv")
    df["rice_score"] = calculate_rice(df["reach"], df["impact"], df["confidence_score"], df["effort"])
    gaming_df = analyze_gaming_vulnerability(df, target_rank=3)
    assert len(gaming_df) == len(df)
    top_items = gaming_df[gaming_df["current_rank"] <= 3]
    assert np.all(top_items["already_in_tier"] == True)
    lower_items = gaming_df[gaming_df["current_rank"] > 3]
    assert np.all(lower_items["already_in_tier"] == False)
    assert np.all(lower_items["reach_multiplier_needed"] >= 1.0)


# --- 8. Knapsack Capacity Optimization ---

def test_knapsack_01_solver():
    """Test 0/1 Knapsack with known classic weights and values:
    Weights: [2, 3, 4, 5], Values: [3, 4, 5, 8], Capacity: 5
    Optimal choice: weight 5 with value 8 (or weights [2, 3] with value 7). Optimal = 8.
    """
    weights = [2.0, 3.0, 4.0, 5.0]
    values = [3.0, 4.0, 5.0, 8.0]
    capacity = 5.0
    selected, opt_val = solve_knapsack_01(weights, values, capacity)
    assert opt_val == pytest.approx(8.0)
    assert selected == [3]


def test_capacity_allocation_frontier():
    df = pd.read_csv("data/sample_backlog.csv")
    schedules, summaries = evaluate_capacity_allocation(df, capacity_budget=20.0)
    assert "RICE Priority" in summaries
    assert "Knapsack Optimal" in summaries
    assert summaries["Knapsack Optimal"]["total_value_captured"] >= summaries["RICE Priority"]["total_value_captured"]
