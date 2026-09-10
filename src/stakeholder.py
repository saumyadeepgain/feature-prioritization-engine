"""
Module: stakeholder.py
Purpose: Models cross-functional stakeholder disagreement (Engineering vs Sales vs Design vs PM)
         to quantify organizational friction and distinguish alignment conflict from empirical uncertainty.
"""

from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from src.scoring import calculate_rice, sort_backlog


def apply_persona_biases(row: pd.Series, persona: str) -> Tuple[float, float, float, float]:
    """Adjust Reach, Impact, Confidence, Effort based on organizational role bias."""
    reach = float(row["reach"])
    impact = float(row["impact"])
    confidence = float(row["confidence_score"])
    effort = float(row["effort"])
    category = str(row.get("category", "")).lower()

    if persona == "Product Lead":
        # Calibrated baseline
        return reach, impact, confidence, effort

    elif persona == "Engineering Lead":
        # Skeptical of unvetted architecture; inflates effort on complex items; deflates speculative confidence
        if "collaboration" in category or "ai" in category or effort > 4.0:
            effort = effort * 1.45
            confidence = max(confidence * 0.75, 0.15)
        elif "core ux" in category and effort <= 2.0:
            effort = effort * 1.05  # well understood
        else:
            effort = effort * 1.20
            confidence = confidence * 0.90
        return reach, impact, confidence, effort

    elif persona == "Sales & Growth Lead":
        # High urgency on deals, conversion, and enterprise blockers; discounts developer experience
        if "enterprise" in category or "security" in category:
            reach = reach * 1.6
            impact = min(impact * 1.3, 3.0)
            confidence = min(confidence * 1.15, 1.0)
        elif "growth" in category or "retention" in category:
            reach = reach * 1.25
            impact = min(impact * 1.2, 3.0)
        elif "core ux" in category or "ai" in category:
            impact = impact * 0.85
        return reach, impact, confidence, effort

    elif persona == "Design & UX Lead":
        # Prioritizes customer delight, interaction polish, onboarding, and accessibility
        if "core ux" in category or "growth & conversion" in category:
            impact = min(impact * 1.4, 3.0)
            confidence = min(confidence * 1.1, 1.0)
        elif "feedback" in category:
            impact = min(impact * 1.5, 3.0)
        elif "security" in category or "enterprise" in category:
            impact = impact * 0.75
        return reach, impact, confidence, effort

    return reach, impact, confidence, effort


def simulate_stakeholder_scores(
    df: pd.DataFrame,
    personas: Optional[List[str]] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Calculate RICE scores and rankings across multiple stakeholder personas.
    
    Returns
    -------
    Tuple containing:
    1. feature_disagreement_df: Each feature with scores, ranks, and disagreement variance.
    2. detailed_persona_df: Long-form table with adjusted Reach/Impact/Confidence/Effort per persona.
    """
    if personas is None:
        personas = ["Product Lead", "Engineering Lead", "Sales & Growth Lead", "Design & UX Lead"]

    persona_scores: Dict[str, List[float]] = {p: [] for p in personas}
    persona_ranks: Dict[str, List[int]] = {p: [] for p in personas}

    detailed_records: List[Dict] = []

    # First pass: compute all scores per persona
    for p in personas:
        scores_for_p = []
        for _, row in df.iterrows():
            r, i, c, e = apply_persona_biases(row, p)
            sc = calculate_rice(r, i, c, e)
            scores_for_p.append(sc)
            detailed_records.append(
                {
                    "persona": p,
                    "feature_id": row["feature_id"],
                    "title": row["title"],
                    "category": row.get("category", ""),
                    "adj_reach": round(r, 0),
                    "adj_impact": round(i, 2),
                    "adj_confidence": round(c, 2),
                    "adj_effort": round(e, 2),
                    "persona_score": round(sc, 2),
                }
            )

        temp_df = df.copy()
        temp_df["score"] = scores_for_p
        ranked = sort_backlog(temp_df, primary_score_col="score")
        rank_map = dict(zip(ranked["feature_id"], ranked["rank"]))

        for _, row in df.iterrows():
            fid = row["feature_id"]
            persona_scores[p].append(dict(zip(df["feature_id"], scores_for_p))[fid])
            persona_ranks[p].append(rank_map[fid])

    # Build summary disagreement table
    summary_data: List[Dict] = []
    for idx, row in df.iterrows():
        fid = row["feature_id"]
        title = row["title"]
        category = row.get("category", "")

        scores = [persona_scores[p][idx] for p in personas]
        ranks = [persona_ranks[p][idx] for p in personas]

        score_min = float(np.min(scores))
        score_max = float(np.max(scores))
        score_spread = score_max - score_min
        score_std = float(np.std(scores))

        rank_min = int(np.min(ranks))
        rank_max = int(np.max(ranks))
        rank_spread = rank_max - rank_min

        record = {
            "feature_id": fid,
            "title": title,
            "category": category,
            "min_score": round(score_min, 1),
            "max_score": round(score_max, 1),
            "score_spread": round(score_spread, 1),
            "score_std": round(score_std, 1),
            "min_rank": rank_min,
            "max_rank": rank_max,
            "rank_spread": rank_spread,
        }

        for p in personas:
            p_key = p.replace(" ", "_").replace("&", "and").lower()
            record[f"rank_{p_key}"] = persona_ranks[p][idx]
            record[f"score_{p_key}"] = round(persona_scores[p][idx], 1)

        # Classification
        if rank_spread >= 4:
            record["alignment_status"] = "⚡ Severe Disagreement (Strategy Session Needed)"
        elif rank_spread >= 2:
            record["alignment_status"] = "💬 Moderate Divergence"
        else:
            record["alignment_status"] = "🤝 Strong Cross-Team Consensus"

        summary_data.append(record)

    summary_df = pd.DataFrame(summary_data)
    detail_df = pd.DataFrame(detailed_records)

    return summary_df, detail_df
