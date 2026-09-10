"""
Module: sensitivity.py
Purpose: Analyzes ranking sensitivity across weighting schemes, computes rank stability
         metrics (Spearman rho, Kendall tau), and simulates effort elasticity curves.
"""

from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from scipy import stats

from src.scoring import calculate_rice, sort_backlog

# Standard weighting schemes
WEIGHTING_SCHEMES: Dict[str, Dict[str, float]] = {
    "Balanced (Standard RICE)": {"reach": 1.0, "impact": 1.0, "confidence": 1.0, "effort": 1.0},
    "Impact-Heavy": {"reach": 1.0, "impact": 2.0, "confidence": 1.0, "effort": 1.0},
    "Reach-Heavy": {"reach": 2.0, "impact": 1.0, "confidence": 1.0, "effort": 1.0},
    "Effort-Averse (Quick Wins)": {"reach": 1.0, "impact": 1.0, "confidence": 1.0, "effort": 2.0},
    "Confidence-Disciplined": {"reach": 1.0, "impact": 1.0, "confidence": 2.0, "effort": 1.0},
}


def evaluate_weighting_schemes(
    df: pd.DataFrame,
    schemes: Optional[Dict[str, Dict[str, float]]] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Evaluate feature ranks across multiple weighting schemes.
    
    Parameters
    ----------
    df : Feature DataFrame with reach, impact, confidence_score, effort.
    schemes : Dictionary mapping scheme names to weight dictionaries.
    
    Returns
    -------
    Tuple containing:
    1. rank_comparison_df: Features with rank and score under each scheme.
    2. correlation_matrix: Pairwise Spearman rank correlation between schemes.
    """
    if schemes is None:
        schemes = WEIGHTING_SCHEMES

    result_df = df[["feature_id", "title", "category"]].copy()

    scheme_scores: Dict[str, np.ndarray] = {}
    scheme_ranks: Dict[str, np.ndarray] = {}

    for scheme_name, weights in schemes.items():
        score_series = calculate_rice(
            reach=df["reach"],
            impact=df["impact"],
            confidence=df["confidence_score"],
            effort=df["effort"],
            weights=weights,
        )
        temp_df = df.copy()
        temp_df["temp_score"] = score_series
        ranked = sort_backlog(temp_df, primary_score_col="temp_score")

        # Map back to result_df
        rank_map = dict(zip(ranked["feature_id"], ranked["rank"]))
        score_map = dict(zip(ranked["feature_id"], ranked["temp_score"]))

        col_prefix = scheme_name.replace(" ", "_").replace("(", "").replace(")", "").lower()
        result_df[f"rank_{col_prefix}"] = result_df["feature_id"].map(rank_map)
        result_df[f"score_{col_prefix}"] = result_df["feature_id"].map(score_map)

        scheme_scores[scheme_name] = result_df[f"score_{col_prefix}"].values
        scheme_ranks[scheme_name] = result_df[f"rank_{col_prefix}"].values

    # Compute correlation matrix
    scheme_names = list(schemes.keys())
    corr_mat = pd.DataFrame(index=scheme_names, columns=scheme_names, dtype=float)

    for s1 in scheme_names:
        for s2 in scheme_names:
            rho, _ = stats.spearmanr(scheme_scores[s1], scheme_scores[s2])
            corr_mat.loc[s1, s2] = round(float(rho), 3)

    return result_df, corr_mat


def compute_effort_sensitivity_curve(
    df: pd.DataFrame,
    target_feature_id: str,
    effort_range: Tuple[float, float] = (0.5, 10.0),
    steps: int = 50,
) -> pd.DataFrame:
    """Simulate how varying Effort alone affects a feature's score and backlog rank.
    
    Holding all other features and inputs static, sweeps the target feature's effort
    from min to max, calculating:
    - Updated RICE score
    - Resulting rank among all features
    - Thresholds where it drops below Top 3 / Top 5.
    """
    if target_feature_id not in df["feature_id"].values:
        raise ValueError(f"Feature ID {target_feature_id} not found in backlog.")

    # Compute baseline scores for all other features
    base_df = df.copy()
    base_df["base_score"] = calculate_rice(
        base_df["reach"], base_df["impact"], base_df["confidence_score"], base_df["effort"]
    )

    target_idx = base_df[base_df["feature_id"] == target_feature_id].index[0]
    target_row = base_df.loc[target_idx]

    efforts = np.linspace(effort_range[0], effort_range[1], steps)
    results: List[Dict] = []

    for eff in efforts:
        sim_score = calculate_rice(
            reach=target_row["reach"],
            impact=target_row["impact"],
            confidence=target_row["confidence_score"],
            effort=eff,
        )

        # Temporary scores across all items
        current_scores = base_df["base_score"].copy()
        current_scores.loc[target_idx] = sim_score

        # Determine rank
        rank = int(np.sum(current_scores > sim_score) + 1)

        results.append(
            {
                "effort": round(float(eff), 2),
                "score": round(float(sim_score), 2),
                "rank": rank,
                "in_top_3": rank <= 3,
                "in_top_5": rank <= 5,
            }
        )

    return pd.DataFrame(results)
