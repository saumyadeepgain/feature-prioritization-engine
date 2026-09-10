"""
Module: gaming.py
Purpose: Adversarial stress testing for RICE backlogs. Computes how easily a feature can be
         manipulated into the Top-K by inflating Reach/Impact or deflating Effort,
         providing transparency against roadmap gaming.
"""

from typing import Dict, List, Optional
import numpy as np
import pandas as pd

from src.scoring import calculate_rice, sort_backlog


def analyze_gaming_vulnerability(
    df: pd.DataFrame,
    target_rank: int = 3,
    min_effort: float = 0.1,
) -> pd.DataFrame:
    """Analyze the gaming susceptibility of all features outside the target rank.
    
    For each feature ranked below target_rank, calculates the exact inflation/deflation
    multipliers required on individual inputs to jump into the target rank.
    
    Parameters
    ----------
    df : DataFrame with feature inputs and baseline scores.
    target_rank : Rank threshold to breach (default 3 = Top 3).
    min_effort : Lower bound for effort.
    
    Returns
    -------
    DataFrame detailing required inflation/deflation factors and gaming vulnerability index.
    """
    base_df = df.copy()
    if "rice_score" not in base_df.columns:
        base_df["rice_score"] = calculate_rice(
            base_df["reach"], base_df["impact"], base_df["confidence_score"], base_df["effort"]
        )

    ranked_df = sort_backlog(base_df, primary_score_col="rice_score")
    
    # Identify target score to beat (score of feature currently at target_rank)
    if target_rank > len(ranked_df):
        target_rank = len(ranked_df)
    target_score = ranked_df.iloc[target_rank - 1]["rice_score"]

    results: List[Dict] = []

    for _, row in ranked_df.iterrows():
        current_rank = int(row["rank"])
        current_score = float(row["rice_score"])
        r = float(row["reach"])
        i = float(row["impact"])
        c = float(row["confidence_score"])
        e = float(row["effort"])

        if current_rank <= target_rank:
            # Already in target tier
            results.append(
                {
                    "feature_id": row["feature_id"],
                    "title": row["title"],
                    "current_rank": current_rank,
                    "current_score": round(current_score, 1),
                    "already_in_tier": True,
                    "target_score_to_beat": round(target_score, 1),
                    "reach_multiplier_needed": 1.0,
                    "impact_multiplier_needed": 1.0,
                    "effort_deflation_needed": 1.0,
                    "confidence_possible": True,
                    "gaming_ease": "🏆 Already Qualified",
                    "vulnerability_score": 0.0,
                }
            )
            continue

        # Mathematical requirements to reach target_score
        # 1. Reach alone: Target = (R_new * i * c) / e  ==>  R_new = (Target * e) / (i * c)
        reach_needed = (target_score * e) / max(i * c, 1e-6)
        reach_mult = reach_needed / max(r, 1e-6)

        # 2. Impact alone: Target = (r * I_new * c) / e  ==>  I_new = (Target * e) / (r * c)
        impact_needed = (target_score * e) / max(r * c, 1e-6)
        impact_mult = impact_needed / max(i, 1e-6)

        # 3. Effort alone: Target = (r * i * c) / E_new  ==>  E_new = (r * i * c) / Target
        effort_needed = (r * i * c) / max(target_score, 1e-6)
        effort_deflation = e / max(effort_needed, min_effort)

        # 4. Confidence alone: Can it hit target even with 100% confidence (1.0)?
        max_possible_conf_score = (r * i * 1.0) / e
        conf_sufficient = max_possible_conf_score >= target_score

        # Gaming Vulnerability Index:
        # Lower multipliers mean easier to game.
        # Vulnerability score in [0, 100]: higher = easier to game into Top-K
        # If reach_mult < 1.5 or effort_deflation < 1.5, very easy to game
        min_manipulation = min(reach_mult, impact_mult, effort_deflation)
        if min_manipulation <= 1.3:
            ease_label = "🔴 Critical Gaming Risk (Needs <30% nudge)"
            vuln_score = 90.0
        elif min_manipulation <= 2.0:
            ease_label = "🟠 Moderate Gaming Risk (Needs ~1.5-2x exaggeration)"
            vuln_score = 65.0
        elif min_manipulation <= 4.0:
            ease_label = "🟡 Low Gaming Risk (Needs 2x-4x exaggeration)"
            vuln_score = 35.0
        else:
            ease_label = "🟢 Highly Gaming-Resistant (Requires >4x distortion)"
            vuln_score = 10.0

        results.append(
            {
                "feature_id": row["feature_id"],
                "title": row["title"],
                "current_rank": current_rank,
                "current_score": round(current_score, 1),
                "already_in_tier": False,
                "target_score_to_beat": round(target_score, 1),
                "reach_multiplier_needed": round(reach_mult, 2),
                "impact_multiplier_needed": round(impact_mult, 2),
                "effort_deflation_needed": round(effort_deflation, 2),
                "confidence_possible": conf_sufficient,
                "gaming_ease": ease_label,
                "vulnerability_score": vuln_score,
            }
        )

    return pd.DataFrame(results)
