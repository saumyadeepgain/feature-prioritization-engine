"""
Module: monte_carlo.py
Purpose: Simulates estimation uncertainty in RICE inputs (Reach, Impact, Confidence, Effort)
         via PERT/Triangular distributions to address the "False Precision" critique.
         Generates empirical score distributions, confidence intervals, and Top-K probabilities.
"""

from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd


def sample_pert(
    low: np.ndarray,
    mode: np.ndarray,
    high: np.ndarray,
    size: int = 2000,
    gamma: float = 4.0,
    rng: Optional[np.random.Generator] = None,
) -> np.ndarray:
    """Sample from a modified Beta-PERT distribution.
    
    PERT is the industry-standard distribution for project estimation (Three-Point Estimating),
    providing smoother, more realistic tail behavior than raw triangular distributions.
    
    Parameters
    ----------
    low : Lower bound (optimistic or p05). Shape: (M,)
    mode : Most likely value. Shape: (M,)
    high : Upper bound (pessimistic or p95). Shape: (M,)
    size : Number of Monte Carlo draws.
    gamma : Weight given to the mode (default 4.0).
    
    Returns
    -------
    Array of shape (size, M).
    """
    if rng is None:
        rng = np.random.default_rng(42)

    # Broadcast to 1D arrays
    low = np.asarray(low, dtype=float)
    mode = np.asarray(mode, dtype=float)
    high = np.asarray(high, dtype=float)

    # Protect against flat ranges
    span = high - low
    span = np.where(span <= 1e-6, 1e-6, span)
    high = low + span

    # Calculate PERT parameters alpha and beta
    mean = (low + gamma * mode + high) / (gamma + 2.0)
    
    # Avoid zero variance
    variance = np.maximum(((mean - low) * (high - mean)) / (gamma + 3.0), 1e-8)
    alpha = ((mean - low) / span) * (((mean - low) * (high - mean) / variance) - 1.0)
    beta = alpha * (high - mean) / np.maximum(mean - low, 1e-6)

    # Safeguard parameters to be positive
    alpha = np.maximum(alpha, 0.5)
    beta = np.maximum(beta, 0.5)

    # Sample from Beta and scale to [low, high]
    # Draw (size, M)
    beta_samples = rng.beta(alpha, beta, size=(size, len(low)))
    pert_samples = low + beta_samples * span
    return pert_samples


def run_monte_carlo_simulation(
    df: pd.DataFrame,
    iterations: int = 2000,
    seed: int = 42,
    min_effort: float = 0.1,
) -> Tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """Execute full Monte Carlo simulation over the entire feature backlog.
    
    Parameters
    ----------
    df : DataFrame with feature inputs (reach_min, reach_likely, reach_max, etc.)
    iterations : Number of simulation runs.
    seed : Random seed for reproducibility.
    min_effort : Minimum threshold for effort denominator.
    
    Returns
    -------
    Tuple containing:
    1. summary_df: Feature-level summary table with CIs, median, and Top-K win rates.
    2. scores_matrix: Raw simulated scores of shape (iterations, num_features).
    3. ranks_matrix: Raw simulated ranks (1-indexed) of shape (iterations, num_features).
    """
    rng = np.random.default_rng(seed)
    n_features = len(df)

    # 1. Sample Reach
    r_min = df["reach_min"].values
    r_mode = df["reach_likely"].values
    r_max = df["reach_max"].values
    sim_reach = sample_pert(r_min, r_mode, r_max, size=iterations, rng=rng)

    # 2. Sample Impact
    i_min = df["impact_min"].values
    i_mode = df["impact_likely"].values
    i_max = df["impact_max"].values
    sim_impact = sample_pert(i_min, i_mode, i_max, size=iterations, rng=rng)

    # 3. Sample Confidence
    # Calibrated confidence scores modeled with slight empirical variation
    c_base = df["confidence_score"].values
    c_low = np.maximum(c_base * 0.85, 0.1)
    c_high = np.minimum(c_base * 1.10, 1.0)
    sim_confidence = sample_pert(c_low, c_base, c_high, size=iterations, rng=rng)

    # 4. Sample Effort (with right-skew to reflect real software estimation slips)
    e_min = df["effort_min"].values
    e_mode = df["effort_likely"].values
    e_max = df["effort_max"].values
    sim_effort = sample_pert(e_min, e_mode, e_max, size=iterations, rng=rng)
    sim_effort = np.maximum(sim_effort, min_effort)

    # 5. Compute Simulated RICE Scores: Shape (iterations, n_features)
    sim_scores = (sim_reach * sim_impact * sim_confidence) / sim_effort

    # 6. Compute Simulated Ranks per iteration (1 = highest score)
    # Using argsort in reverse: higher score gets rank 1
    # Note: argsort of -sim_scores along axis 1 gives indices sorted by score descending
    order = np.argsort(-sim_scores, axis=1)
    sim_ranks = np.empty_like(order)
    rows = np.arange(iterations)[:, None]
    sim_ranks[rows, order] = np.arange(1, n_features + 1)[None, :]

    # 7. Aggregate summary statistics per feature
    summary_data: List[Dict] = []
    for idx, row in df.iterrows():
        feature_scores = sim_scores[:, idx]
        feature_ranks = sim_ranks[:, idx]

        p05 = float(np.percentile(feature_scores, 5))
        p25 = float(np.percentile(feature_scores, 25))
        p50 = float(np.percentile(feature_scores, 50))
        p75 = float(np.percentile(feature_scores, 75))
        p95 = float(np.percentile(feature_scores, 95))
        mean_val = float(np.mean(feature_scores))
        std_val = float(np.std(feature_scores))

        prob_top_3 = float(np.mean(feature_ranks <= 3)) * 100.0
        prob_top_5 = float(np.mean(feature_ranks <= 5)) * 100.0
        avg_rank = float(np.mean(feature_ranks))

        # Risk Classification
        # Relative Spread = (P95 - P05) / P50
        spread_ratio = (p95 - p05) / (p50 if p50 > 0 else 1.0)
        if avg_rank <= 3.5 and spread_ratio < 1.4:
            archetype = "🟢 Safe Win"
        elif avg_rank <= 5.0 and spread_ratio >= 1.4:
            archetype = "🚀 High-Variance Bet"
        elif avg_rank > 5.0 and spread_ratio < 1.4:
            archetype = "🧩 Reliable Fill-In"
        else:
            archetype = "⚠️ Fragile Bet"

        summary_data.append(
            {
                "feature_id": row["feature_id"],
                "title": row["title"],
                "category": row.get("category", ""),
                "sim_mean": round(mean_val, 2),
                "sim_median": round(p50, 2),
                "sim_p05": round(p05, 2),
                "sim_p25": round(p25, 2),
                "sim_p75": round(p75, 2),
                "sim_p95": round(p95, 2),
                "sim_std": round(std_val, 2),
                "spread_ratio": round(spread_ratio, 2),
                "avg_rank": round(avg_rank, 2),
                "prob_top_3_pct": round(prob_top_3, 1),
                "prob_top_5_pct": round(prob_top_5, 1),
                "risk_archetype": archetype,
            }
        )

    summary_df = pd.DataFrame(summary_data)
    # Merge deterministic RICE score if available
    if "rice_score" in df.columns:
        summary_df["det_score"] = df["rice_score"].values
    return summary_df, sim_scores, sim_ranks
