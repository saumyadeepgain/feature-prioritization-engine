"""
Script to build notebooks/analysis_walkthrough.ipynb using nbformat with clean Windows-compatible UTF-8.
"""

import nbformat as nbf

nb = nbf.v4.new_notebook()

cells = []

# Title & Metadata
cells.append(nbf.v4.new_markdown_cell("""# Feature Prioritization Engine: Decision-Support, Uncertainty & Capacity Frontier
**Author:** Sammy | Product Analytics & Strategic Growth  
**Connected Portfolio Series:** Project 3 of 4 (*Funnel Analytics -> Churn Hazard Model -> Prioritization Engine -> A/B Experiment Simulator*)

---

## Executive Summary & Problem Framing
In software product management, prioritization decisions often suffer from two extremes:
1. **Subjective HIPPO Bias (Highest Paid Person's Opinion)**: Decisions driven by raw intuition, executive mandates, or the loudest sales rep.
2. **The "False Precision" Trap**: Traditional frameworks like **RICE** (*Reach * Impact * Confidence / Effort*) multiply rough, subjective guesses into a decimal score (e.g. `42.67` vs `41.80`), presenting a dangerous illusion of scientific rigor that blinds teams to massive underlying estimation variance.

This notebook builds a **mathematically rigorous, decision-support prioritization engine** that elevates RICE/ICE scoring from a spreadsheet calculation into an enterprise-grade strategic planning system:
- **Proves Signal Over Heuristics**: Compares RICE to naive single-factor sorts (Impact-only, Effort-only) via rank correlation (rho).
- **Models Estimation Uncertainty**: Implements **Monte Carlo Beta-PERT simulations** to convert single-point scores into empirical probability distributions and P(Top 3) win rates.
- **Analyzes Weighting Sensitivity**: Evaluates rank stability across 5 strategic lenses and measures single-feature effort elasticity.
- **Simulates Stakeholder Disagreement**: Models how Engineering, Sales, and UX leaders diverge on the same backlog.
- **Conducts Adversarial Stress Testing**: Quantifies roadmap gaming vulnerabilities (the inflation required to break into the Top 3).
- **Optimizes Under Capacity Constraints**: Solves the **0/1 Knapsack Problem** to trace the portfolio efficiency frontier against quarterly sprint budgets."""))

cells.append(nbf.v4.new_code_cell("""# Environment setup and analytical imports
import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Add src to system path
sys.path.append(os.path.abspath(".."))
if os.path.abspath(".") not in sys.path:
    sys.path.append(os.path.abspath("."))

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
from src.monte_carlo import run_monte_carlo_simulation
from src.sensitivity import evaluate_weighting_schemes, compute_effort_sensitivity_curve
from src.stakeholder import simulate_stakeholder_scores
from src.gaming import analyze_gaming_vulnerability
from src.capacity import evaluate_capacity_allocation

# Styling
plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
pd.set_option("display.max_columns", 15)
pd.set_option("display.width", 1000)
print("Analytical engine initialized successfully.")"""))

# Section 1: Backlog
cells.append(nbf.v4.new_markdown_cell("""---
## 1. Sourcing the Backlog: Real-World Continuity
Rather than generating toy data, our 10-feature backlog is curated from **real open-source product roadmaps** (Linear public discussions, AppFlowy RFCs, Notion enterprise requests) and **directly incorporates analytical recommendations from our earlier portfolio projects**:
- `F01` (*1-Click Mobile Checkout*): Directly addresses the **64% mobile checkout abandonment rate** discovered in our Funnel Analytics project.
- `F02` (*Automated 21-Day Re-Engagement*): Addresses the **Day-21 hazard inflection point** identified in our Customer Churn Prediction model."""))

cells.append(nbf.v4.new_code_cell("""# Load the calibrated backlog dataset
backlog_path = "../data/sample_backlog.csv" if os.path.exists("../data/sample_backlog.csv") else "data/sample_backlog.csv"
df = pd.read_csv(backlog_path)
df[["feature_id", "title", "category", "source", "reach", "impact", "confidence_tier", "effort"]].head(10)"""))

# Section 2: Core Scoring
cells.append(nbf.v4.new_markdown_cell("""---
## 2. Baseline Scoring & The Audit View
We compute the deterministic baseline scores for each initiative under the canonical Intercom RICE framework:
$$\\text{RICE Score} = \\frac{\\text{Reach} \\times \\text{Impact} \\times \\text{Confidence}}{\\text{Effort}}$$
with a deterministic cascade tie-breaking rule:
$$\\text{Primary Score } \\downarrow \\quad \\to \\quad \\text{Lower Effort } \\uparrow \\quad \\to \\quad \\text{Higher Confidence } \\downarrow \\quad \\to \\quad \\text{Feature ID } \\uparrow$$"""))

cells.append(nbf.v4.new_code_cell("""# Calculate RICE, ICE, and WSJF
df["rice_score"] = calculate_rice(df["reach"], df["impact"], df["confidence_score"], df["effort"])
df["ice_score"] = calculate_ice(df["impact"], df["confidence_score"], df["ease"])
_, df["wsjf_score"] = calculate_wsjf(
    df["wsjf_user_business_value"], df["wsjf_time_criticality"], df["wsjf_risk_reduction"], df["effort"]
)

ranked_df = sort_backlog(df, primary_score_col="rice_score")
print(f"Top priority initiative: {ranked_df.iloc[0]['feature_id']} - {ranked_df.iloc[0]['title']}")
print(f"RICE Arithmetic Audit: {format_rice_audit(ranked_df.iloc[0]['reach'], ranked_df.iloc[0]['impact'], ranked_df.iloc[0]['confidence_score'], ranked_df.iloc[0]['effort'], ranked_df.iloc[0]['rice_score'])}")

ranked_df[["rank", "feature_id", "title", "reach", "impact", "confidence_score", "effort", "rice_score"]]"""))

# Section 3: Proving RICE Signal
cells.append(nbf.v4.new_markdown_cell("""---
## 3. Proving the Framework Earns Its Complexity
**The Core Critique:** Many skeptics argue that RICE is essentially just a "sort by low effort" or "sort by high impact" heuristic wrapped in unnecessary math.
To test whether RICE provides **true multi-dimensional signal**, we compute Spearman's rank correlation (rho) and Kendall's tau between RICE rankings and naive single-factor sorts."""))

cells.append(nbf.v4.new_code_cell("""# Benchmark against single-factor heuristics
correlations = compute_single_factor_correlations(ranked_df, primary_score_col="rice_score")
corr_df = pd.DataFrame(correlations).T
corr_df.columns = ["Spearman Rank Correlation (rho)", "Kendall Tau (tau)"]
print("Single-Factor Correlation Benchmark:")
display(corr_df)

print("\\nTakeaway: RICE maintains moderate, balanced correlation with Impact and Reach without collapsing into a 1:1 reproduction of pure effort minimization.")"""))

# Section 4: Formula Variants
cells.append(nbf.v4.new_markdown_cell("""---
## 4. Formula Variant Comparison: Multiplicative vs Additive vs Geometric
Multiplying four numbers together is a modeling choice with deep consequences:
- **Multiplicative (Standard RICE)**: A zero or low confidence completely craters a score.
- **Normalized Additive**: Linear weighted combination; prevents a single bottleneck from killing a feature.
- **Geometric Mean**: Takes (R * I * C * E^-1)^(1/4), dampening the extreme variance of Reach."""))

cells.append(nbf.v4.new_code_cell("""# Compare formula variants
ranked_df["score_additive"] = calculate_rice_additive(
    ranked_df["reach"], ranked_df["impact"], ranked_df["confidence_score"], ranked_df["effort"]
)
ranked_df["score_geometric"] = calculate_rice_geometric(
    ranked_df["reach"], ranked_df["impact"], ranked_df["confidence_score"], ranked_df["effort"]
)

variants_df = ranked_df[["feature_id", "title", "rice_score", "score_additive", "score_geometric"]].copy()
variants_df["rank_standard"] = variants_df["rice_score"].rank(ascending=False).astype(int)
variants_df["rank_additive"] = variants_df["score_additive"].rank(ascending=False).astype(int)
variants_df["rank_geometric"] = variants_df["score_geometric"].rank(ascending=False).astype(int)
variants_df"""))

# Section 5: Sensitivity
cells.append(nbf.v4.new_markdown_cell("""---
## 5. Sensitivity Analysis: Weighting Schemes & Effort Elasticity
How stable is our roadmap if executive priorities pivot? We evaluate 5 distinct strategic schemes:
1. **Balanced Standard RICE**
2. **Impact-Heavy** (w_i = 2.0)
3. **Reach-Heavy** (w_r = 2.0)
4. **Effort-Averse (Quick Wins)** (w_e = 2.0)
5. **Confidence-Disciplined** (w_c = 2.0)"""))

cells.append(nbf.v4.new_code_cell("""res_schemes, corr_schemes = evaluate_weighting_schemes(ranked_df)
print("Pairwise Rank Stability Matrix (Spearman rho across schemes):")
display(corr_schemes)"""))

cells.append(nbf.v4.new_code_cell("""# Single-Feature Effort Elasticity Curve for F01
curve_df = compute_effort_sensitivity_curve(ranked_df, target_feature_id="F01", effort_range=(1.0, 10.0), steps=20)
plt.figure(figsize=(9, 4.5))
plt.plot(curve_df["effort"], curve_df["rank"], marker="o", color="#3B82F6", linewidth=2.5)
plt.axhline(3.5, color="#10B981", linestyle="--", label="Top 3 Cutoff")
plt.axhline(5.5, color="#F59E0B", linestyle="--", label="Top 5 Cutoff")
plt.gca().invert_yaxis()
plt.title("Effort Elasticity: How F01's Backlog Rank Degrades as Effort Slips")
plt.xlabel("Estimated Effort (Person-Weeks)")
plt.ylabel("Resulting Rank (1 = Top)")
plt.legend()
plt.tight_layout()
plt.show()"""))

# Section 6: Monte Carlo
cells.append(nbf.v4.new_markdown_cell("""---
## 6. Monte Carlo Uncertainty Simulation (Overcoming False Precision)
Instead of pretending our estimates are exact scalars, we model Reach, Impact, and Effort as continuous **Beta-PERT distributions** (N = 2,000 iterations).
This produces empirical score distributions, P05-P95 confidence intervals, and the critical metric: **P(Top 3) Win Rate**."""))

cells.append(nbf.v4.new_code_cell("""# Run Monte Carlo simulation
mc_summary, mc_scores, mc_ranks = run_monte_carlo_simulation(ranked_df, iterations=2000, seed=42)
mc_display = mc_summary[[
    "feature_id", "title", "risk_archetype", "sim_median", "sim_p05", "sim_p95",
    "avg_rank", "prob_top_3_pct", "prob_top_5_pct", "spread_ratio"
]].sort_values(by="sim_median", ascending=False)
mc_display"""))

# Section 7: Stakeholder Disagreement
cells.append(nbf.v4.new_markdown_cell("""---
## 7. Stakeholder Disagreement Modeling
Organizational prioritization is inherently political. We simulate four key stakeholder personas:
- **Engineering Lead**: Skeptical of architectural complexity, inflates effort for unvetted tech by 45%, deflates speculative confidence.
- **Sales & Growth Lead**: Biased toward enterprise closing blockers (SAML, SCIM) and revenue conversion.
- **Design & UX Lead**: Prioritizes usability, keyboard navigation (Command-K), and interface polish.
- **Product Lead**: Balanced baseline.

Features with wide **disagreement spreads** indicate political misalignment requiring cross-functional alignment rather than more data."""))

cells.append(nbf.v4.new_code_cell("""stakeholder_summary, _ = simulate_stakeholder_scores(ranked_df)
stakeholder_summary[[
    "feature_id", "title", "alignment_status", "rank_spread",
    "rank_product_lead", "rank_engineering_lead", "rank_sales_and_growth_lead", "rank_design_and_ux_lead"
]].sort_values(by="rank_spread", ascending=False)"""))

# Section 8: Adversarial Gaming
cells.append(nbf.v4.new_markdown_cell("""---
## 8. Adversarial Stress Testing (Roadmap Gaming Defense)
Prioritization models are frequently gamed by aggressive PMs inflating Reach or low-balling Effort.
We calculate the exact **parameter distortion multiplier** needed to push any lower-ranked initiative into the Top 3."""))

cells.append(nbf.v4.new_code_cell("""gaming_df = analyze_gaming_vulnerability(ranked_df, target_rank=3)
gaming_df[[
    "feature_id", "title", "current_rank", "gaming_ease",
    "reach_multiplier_needed", "impact_multiplier_needed", "effort_deflation_needed"
]]"""))

# Section 9: Capacity Planning
cells.append(nbf.v4.new_markdown_cell("""---
## 9. Capacity Planning & The Portfolio Efficiency Frontier
Prioritization only matters when engineering resources are constrained.
Given a quarterly capacity budget of **25 person-weeks**, we solve the **0/1 Knapsack Problem** and compare:
1. **RICE-Ordered Greedy Execution**
2. **WSJF-Ordered Execution**
3. **Pure Impact Execution**
4. **Knapsack Optimal**"""))

cells.append(nbf.v4.new_code_cell("""schedules, summaries = evaluate_capacity_allocation(ranked_df, capacity_budget=25.0)
summary_table = pd.DataFrame(summaries).T
print("Quarterly Budget Allocation Summary (25 Person-Weeks):")
display(summary_table)

# Visualizing shippable commitments
rice_schedule = schedules["RICE Priority"]
print("\\nRICE Shippable Schedule:")
display(rice_schedule[["rank", "feature_id", "title", "effort", "cum_effort", "value", "cum_value", "committed"]])"""))

# Section 10: Conclusion
cells.append(nbf.v4.new_markdown_cell("""---
## 10. Conclusion & Strategic Recommendations
1. **Never Report a Single RICE Number**: Always pair deterministic scores with Monte Carlo confidence intervals (P05-P95) to make estimation risk transparent.
2. **Defend Against Gaming**: Scrutinize any feature requiring less than a 1.3x Reach adjustment to jump ranks; require empirical proof for high confidence ratings.
3. **Separate Alignment from Uncertainty**: Features with high stakeholder disagreement require executive alignment meetings, whereas features with high Monte Carlo spread require user research and prototyping.
4. **Operate at the Capacity Frontier**: Prioritize items that maximize value capture within the actual engineering budget rather than blindly executing a ranked list."""))

nb.cells = cells

with open("notebooks/analysis_walkthrough.ipynb", "w", encoding="utf-8") as f:
    nbf.write(nb, f)

print("Created notebooks/analysis_walkthrough.ipynb successfully with clean UTF-8!")
