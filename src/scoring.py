"""
Module: scoring.py
Purpose: Implements core prioritization formulas (RICE, ICE, WSJF, Value-Effort matrix),
         formula variants (multiplicative, additive, geometric), robust tie-breaking,
         and single-factor baseline correlation comparisons.
"""

from typing import Dict, List, Optional, Tuple, Union
import numpy as np
import pandas as pd
from scipy import stats

# Calibrated standards
CONFIDENCE_TIERS: Dict[str, float] = {
    "High (100%)": 1.0,
    "Medium (80%)": 0.8,
    "Low (50%)": 0.5,
    "Moonshot (20%)": 0.2,
}

IMPACT_TIERS: Dict[str, float] = {
    "Massive": 3.0,
    "High": 2.0,
    "Medium": 1.0,
    "Low": 0.5,
    "Minimal": 0.25,
}


def calculate_rice(
    reach: Union[float, int, np.ndarray, pd.Series],
    impact: Union[float, int, np.ndarray, pd.Series],
    confidence: Union[float, int, np.ndarray, pd.Series],
    effort: Union[float, int, np.ndarray, pd.Series],
    weights: Optional[Dict[str, float]] = None,
    min_effort: float = 0.1,
) -> Union[float, np.ndarray, pd.Series]:
    """Calculate RICE score with optional exponential weights and zero guards.
    
    Formula: (Reach^w_r * Impact^w_i * Confidence^w_c) / max(Effort, min_effort)^w_e
    
    Parameters
    ----------
    reach : Estimated users or target accounts impacted.
    impact : Qualitative impact rating (typically 0.25 to 3.0).
    confidence : Calibrated confidence factor (0.0 to 1.0).
    effort : Engineering/design investment in person-weeks.
    weights : Optional dictionary with keys 'reach', 'impact', 'confidence', 'effort'.
              Defaults to 1.0 for all components.
    min_effort : Minimum allowable effort to guard against division by zero.
    
    Returns
    -------
    Calculated RICE score.
    """
    if weights is None:
        weights = {"reach": 1.0, "impact": 1.0, "confidence": 1.0, "effort": 1.0}
    
    w_r = weights.get("reach", 1.0)
    w_i = weights.get("impact", 1.0)
    w_c = weights.get("confidence", 1.0)
    w_e = weights.get("effort", 1.0)

    # Apply division-by-zero protection
    if isinstance(effort, (pd.Series, np.ndarray)):
        guarded_effort = np.maximum(effort, min_effort)
    else:
        guarded_effort = max(float(effort), min_effort)

    numerator = (np.power(reach, w_r)) * (np.power(impact, w_i)) * (np.power(confidence, w_c))
    denominator = np.power(guarded_effort, w_e)

    return numerator / denominator


def calculate_ice(
    impact: Union[float, int, np.ndarray, pd.Series],
    confidence: Union[float, int, np.ndarray, pd.Series],
    ease: Union[float, int, np.ndarray, pd.Series],
    weights: Optional[Dict[str, float]] = None,
) -> Union[float, np.ndarray, pd.Series]:
    """Calculate ICE score (Sean Ellis growth framework).
    
    Formula: Impact^w_i * Confidence^w_c * Ease^w_e
    """
    if weights is None:
        weights = {"impact": 1.0, "confidence": 1.0, "ease": 1.0}

    w_i = weights.get("impact", 1.0)
    w_c = weights.get("confidence", 1.0)
    w_e = weights.get("ease", 1.0)

    return np.power(impact, w_i) * np.power(confidence, w_c) * np.power(ease, w_e)


def calculate_wsjf(
    user_business_value: Union[float, int, np.ndarray, pd.Series],
    time_criticality: Union[float, int, np.ndarray, pd.Series],
    risk_reduction: Union[float, int, np.ndarray, pd.Series],
    job_size: Union[float, int, np.ndarray, pd.Series],
    min_job_size: float = 0.1,
) -> Tuple[Union[float, np.ndarray, pd.Series], Union[float, np.ndarray, pd.Series]]:
    """Calculate Weighted Shortest Job First (WSJF) from SAFe framework.
    
    Cost of Delay = User/Business Value + Time Criticality + Risk Reduction/Opportunity Enablement
    WSJF = Cost of Delay / max(Job Size, min_job_size)
    
    Returns
    -------
    Tuple of (Cost of Delay, WSJF Score)
    """
    if isinstance(job_size, (pd.Series, np.ndarray)):
        guarded_job_size = np.maximum(job_size, min_job_size)
    else:
        guarded_job_size = max(float(job_size), min_job_size)

    cost_of_delay = user_business_value + time_criticality + risk_reduction
    wsjf_score = cost_of_delay / guarded_job_size

    return cost_of_delay, wsjf_score


def calculate_rice_additive(
    reach: Union[np.ndarray, pd.Series],
    impact: Union[np.ndarray, pd.Series],
    confidence: Union[np.ndarray, pd.Series],
    effort: Union[np.ndarray, pd.Series],
    weights: Optional[Dict[str, float]] = None,
) -> np.ndarray:
    """Calculate normalized weighted additive RICE variant.
    
    Normalizes inputs to [0, 1], inverts effort, and computes linear weighted sum.
    Demonstrates the impact of modeling formula choices.
    """
    if weights is None:
        weights = {"reach": 0.25, "impact": 0.25, "confidence": 0.25, "effort": 0.25}

    r_norm = (reach - np.min(reach)) / (np.ptp(reach) or 1.0)
    i_norm = (impact - np.min(impact)) / (np.ptp(impact) or 1.0)
    c_norm = (confidence - np.min(confidence)) / (np.ptp(confidence) or 1.0)
    # For effort, smaller is better -> inverted normalization
    e_inv = (np.max(effort) - effort) / (np.ptp(effort) or 1.0)

    score = (
        weights.get("reach", 0.25) * r_norm
        + weights.get("impact", 0.25) * i_norm
        + weights.get("confidence", 0.25) * c_norm
        + weights.get("effort", 0.25) * e_inv
    ) * 100.0

    return score


def calculate_rice_geometric(
    reach: Union[np.ndarray, pd.Series],
    impact: Union[np.ndarray, pd.Series],
    confidence: Union[np.ndarray, pd.Series],
    effort: Union[np.ndarray, pd.Series],
    min_effort: float = 0.1,
) -> np.ndarray:
    """Calculate geometric mean RICE variant:
    
    (Reach * Impact * Confidence * (1 / max(Effort, min_effort)))^(1/4)
    Dampens single-metric dominance and penalizes severe bottlenecks.
    """
    guarded_effort = np.maximum(effort, min_effort)
    inv_effort = 1.0 / guarded_effort
    product = np.maximum(reach * impact * confidence * inv_effort, 1e-9)
    return np.power(product, 0.25)


def sort_backlog(
    df: pd.DataFrame,
    primary_score_col: str = "rice_score",
    tie_breakers: Optional[List[str]] = None,
    ascending_rules: Optional[List[bool]] = None,
) -> pd.DataFrame:
    """Sort backlog using explicit multi-tier tie-breaking rules.
    
    Default hierarchy:
    1. Primary Score (Descending)
    2. Lower Effort wins ties (Ascending)
    3. Higher Confidence wins ties (Descending)
    4. Deterministic Feature ID (Ascending)
    """
    if tie_breakers is None:
        tie_breakers = ["effort", "confidence_score", "feature_id"]
    if ascending_rules is None:
        ascending_rules = [True, False, True]

    sort_cols = [primary_score_col] + tie_breakers
    sort_asc = [False] + ascending_rules

    # Ensure all columns exist in dataframe
    valid_cols = []
    valid_asc = []
    for col, asc in zip(sort_cols, sort_asc):
        if col in df.columns:
            valid_cols.append(col)
            valid_asc.append(asc)

    ranked_df = df.sort_values(by=valid_cols, ascending=valid_asc).reset_index(drop=True)
    ranked_df["rank"] = np.arange(1, len(ranked_df) + 1)
    return ranked_df


def compute_single_factor_correlations(
    df: pd.DataFrame, primary_score_col: str = "rice_score"
) -> Dict[str, Dict[str, float]]:
    """Compute rank correlations between RICE and single-factor heuristics.
    
    Compares RICE ranking against:
    - Pure Impact (Sorting by impact only)
    - Pure Reach (Sorting by reach only)
    - Pure Effort / Quick-Wins (Sorting by lowest effort only)
    
    Returns Spearman rho and Kendall tau to test whether RICE provides
    genuine multi-dimensional signal or simply mimics a naive heuristic.
    """
    results: Dict[str, Dict[str, float]] = {}

    benchmarks = {
        "Impact Only": (df["impact"], False),  # descending
        "Reach Only": (df["reach"], False),    # descending
        "Effort Only (Quick Wins)": (df["effort"], True),  # ascending
        "Value-to-Effort Ratio": (df["impact"] / np.maximum(df["effort"], 0.1), False),
    }

    base_score = df[primary_score_col].values

    for name, (series, is_ascending) in benchmarks.items():
        # Invert if ascending to compare ranks directly
        benchmark_vals = -series.values if is_ascending else series.values
        spearman_corr, _ = stats.spearmanr(base_score, benchmark_vals)
        kendall_corr, _ = stats.kendalltau(base_score, benchmark_vals)

        results[name] = {
            "spearman_rho": float(spearman_corr) if not np.isnan(spearman_corr) else 0.0,
            "kendall_tau": float(kendall_corr) if not np.isnan(kendall_corr) else 0.0,
        }

    return results


def format_rice_audit(
    reach: float, impact: float, confidence: float, effort: float, score: float
) -> str:
    """Generate exact arithmetic string for transparency audit."""
    return f"({reach:,.0f} × {impact:.2f} × {confidence:.2f}) ÷ {effort:.2f} = {score:,.2f}"


def classify_quadrant(impact: float, effort: float, median_impact: float, median_effort: float) -> str:
    """Classify feature into classic 2x2 Value vs Effort matrix.
    
    - High Impact, Low Effort -> Quick Win
    - High Impact, High Effort -> Major Project / Big Bet
    - Low Impact, Low Effort -> Fill-In
    - Low Impact, High Effort -> Money Pit / Reconsider
    """
    if impact >= median_impact and effort <= median_effort:
        return "⚡ Quick Win"
    elif impact >= median_impact and effort > median_effort:
        return "🚀 Big Bet"
    elif impact < median_impact and effort <= median_effort:
        return "🧩 Fill-In"
    else:
        return "⚠️ Money Pit"
