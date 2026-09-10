"""
Script: generate_assets.py
Purpose: Generates publication-ready visualizations saved to images/ for inclusion
         in the repository README and documentation.
"""

import os
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import pandas as pd

from src.scoring import calculate_rice, calculate_wsjf, sort_backlog, classify_quadrant
from src.monte_carlo import run_monte_carlo_simulation
from src.sensitivity import evaluate_weighting_schemes
from src.stakeholder import simulate_stakeholder_scores
from src.gaming import analyze_gaming_vulnerability
from src.capacity import evaluate_capacity_allocation

# Global aesthetic styling
plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
plt.rcParams["font.sans-serif"] = "DejaVu Sans"
plt.rcParams["font.size"] = 10
plt.rcParams["axes.titlesize"] = 12
plt.rcParams["axes.labelsize"] = 11
plt.rcParams["figure.dpi"] = 300

os.makedirs("images", exist_ok=True)


def plot_quadrant_matrix(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(10, 7))

    med_impact = df["impact"].median()
    med_effort = df["effort"].median()

    # Draw quadrant backgrounds
    x_min, x_max = 0.0, df["effort"].max() * 1.15
    y_min, y_max = 0.0, df["impact"].max() * 1.15

    ax.fill_between([x_min, med_effort], med_impact, y_max, color="#10B981", alpha=0.08)  # Quick Wins
    ax.fill_between([med_effort, x_max], med_impact, y_max, color="#3B82F6", alpha=0.08)  # Big Bets
    ax.fill_between([x_min, med_effort], y_min, med_impact, color="#6B7280", alpha=0.08)  # Fill-ins
    ax.fill_between([med_effort, x_max], y_min, med_impact, color="#EF4444", alpha=0.08)  # Money Pits

    # Quadrant Labels
    ax.text(x_min + 0.3, y_max - 0.2, "QUICK WINS\n(High Impact, Low Effort)", fontsize=11, fontweight="bold", color="#065F46", va="top")
    ax.text(x_max - 0.3, y_max - 0.2, "BIG BETS\n(High Impact, High Effort)", fontsize=11, fontweight="bold", color="#1E40AF", ha="right", va="top")
    ax.text(x_min + 0.3, y_min + 0.1, "FILL-INS\n(Low Impact, Low Effort)", fontsize=11, fontweight="bold", color="#374151", va="bottom")
    ax.text(x_max - 0.3, y_min + 0.1, "MONEY PITS\n(Low Impact, High Effort)", fontsize=11, fontweight="bold", color="#991B1B", ha="right", va="bottom")

    # Dotted median separators
    ax.axvline(med_effort, color="#9CA3AF", linestyle="--", alpha=0.7, linewidth=1.2)
    ax.axhline(med_impact, color="#9CA3AF", linestyle="--", alpha=0.7, linewidth=1.2)

    # Color map for confidence
    conf_colors = {
        1.0: "#10B981",  # High - Green
        0.8: "#3B82F6",  # Medium - Blue
        0.5: "#F59E0B",  # Low - Amber
        0.2: "#EF4444",  # Moonshot - Red
    }

    # Plot bubbles: size = reach, color = confidence
    for _, row in df.iterrows():
        size = np.sqrt(row["reach"]) * 3.5
        c = conf_colors.get(row["confidence_score"], "#3B82F6")
        ax.scatter(row["effort"], row["impact"], s=size, color=c, alpha=0.75, edgecolors="#1F2937", linewidth=1.5, zorder=4)
        
        # Label each bubble
        short_title = row["title"][:22] + "..." if len(row["title"]) > 22 else row["title"]
        ax.annotate(
            f"{row['feature_id']}: {short_title}",
            (row["effort"], row["impact"]),
            textcoords="offset points",
            xytext=(7, 7),
            fontsize=8.5,
            fontweight="semibold",
            color="#111827",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#D1D5DB", alpha=0.85),
            zorder=5,
        )

    ax.set_xlabel("Estimated Effort (Person-Weeks)", fontweight="bold")
    ax.set_ylabel("Impact Rating (Standard Scale 0.25 - 3.0)", fontweight="bold")
    ax.set_title("Portfolio 2×2 Prioritization Matrix (Bubble Size = Reach, Color = Confidence)", fontweight="bold", pad=15)
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    plt.tight_layout()
    plt.savefig("images/quadrant_matrix.png")
    plt.close()
    print("Saved images/quadrant_matrix.png")


def plot_monte_carlo_distribution(df: pd.DataFrame):
    df_copy = df.copy()
    df_copy["rice_score"] = calculate_rice(df_copy["reach"], df_copy["impact"], df_copy["confidence_score"], df_copy["effort"])
    summary_df, _, _ = run_monte_carlo_simulation(df_copy, iterations=2000, seed=42)

    # Sort by simulated median descending
    summary_df = summary_df.sort_values(by="sim_median", ascending=True).reset_index(drop=True)

    fig, ax = plt.subplots(figsize=(11, 7))

    y_pos = np.arange(len(summary_df))

    # Error bars: p05 to p95 as thin line, p25 to p75 as thick line
    for i, row in summary_df.iterrows():
        # p05 to p95
        ax.plot([row["sim_p05"], row["sim_p95"]], [i, i], color="#94A3B8", linewidth=2.5, zorder=2)
        # IQR: p25 to p75
        ax.plot([row["sim_p25"], row["sim_p75"]], [i, i], color="#3B82F6", linewidth=6.5, zorder=3)
        # Median marker
        ax.scatter(row["sim_median"], i, color="#1E3A8A", s=80, zorder=4, label="Simulated Median" if i == 0 else "")
        # Deterministic score marker
        ax.scatter(row["det_score"], i, color="#EF4444", marker="D", s=70, zorder=5, label="Deterministic RICE Score" if i == 0 else "")

    clean_archetypes = {
        "🟢 Safe Win": "Safe Win",
        "🚀 High-Variance Bet": "High-Variance Bet",
        "🧩 Reliable Fill-In": "Reliable Fill-In",
        "⚠️ Fragile Bet": "Fragile Bet",
    }
    labels = [f"{row['feature_id']} ({clean_archetypes.get(row['risk_archetype'], row['risk_archetype'])})" for _, row in summary_df.iterrows()]
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontweight="semibold")
    ax.set_xlabel("RICE Score Distribution (Log Scale)", fontweight="bold")
    ax.set_xscale("log")
    ax.set_title("Monte Carlo Uncertainty Bounds: Empirical Distribution vs Single-Point RICE\n(Thin bar = P05–P95, Thick bar = IQR, Diamond = Deterministic Point Estimate)", fontweight="bold", pad=15)
    ax.legend(loc="lower right", frameon=True, facecolor="white", framealpha=0.9)
    plt.tight_layout()
    plt.savefig("images/monte_carlo_distribution.png")
    plt.close()
    print("Saved images/monte_carlo_distribution.png")


def plot_sensitivity_slope(df: pd.DataFrame):
    res_df, corr_mat = evaluate_weighting_schemes(df)

    schemes = [
        ("rank_balanced_standard_rice", "Balanced RICE"),
        ("rank_impact-heavy", "Impact-Heavy"),
        ("rank_reach-heavy", "Reach-Heavy"),
        ("rank_effort-averse_quick_wins", "Effort-Averse"),
    ]

    fig, ax = plt.subplots(figsize=(11, 7))

    x_coords = [0, 1, 2, 3]
    x_labels = [name for _, name in schemes]

    # Palette
    colors = sns.color_palette("tab10", len(res_df))

    for idx, row in res_df.iterrows():
        y_ranks = [row[col] for col, _ in schemes]
        c = colors[idx]
        ax.plot(x_coords, y_ranks, marker="o", linewidth=2.5, markersize=8, color=c, alpha=0.85, label=f"{row['feature_id']}: {row['title'][:18]}...")
        # Annotate rank numbers on endpoints
        ax.text(-0.12, y_ranks[0], f"#{int(y_ranks[0])}", ha="right", va="center", fontsize=8.5, fontweight="bold", color=c)
        ax.text(3.12, y_ranks[-1], f"#{int(y_ranks[-1])}", ha="left", va="center", fontsize=8.5, fontweight="bold", color=c)

    ax.set_xticks(x_coords)
    ax.set_xticklabels(x_labels, fontweight="bold", fontsize=11)
    ax.set_ylabel("Backlog Rank (1 = Top Priority)", fontweight="bold")
    ax.set_ylim(len(res_df) + 0.6, 0.4)  # Inverted: rank 1 on top
    ax.set_title("Rank Migration Slope Chart Across 4 Weighting Schemes\n(Showing how priorities shift under Impact- vs Reach- vs Effort-biased strategies)", fontweight="bold", pad=15)
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    ax.legend(bbox_to_anchor=(1.15, 1), loc="upper left", frameon=True, fontsize=8.5)
    plt.tight_layout()
    plt.savefig("images/sensitivity_slope.png")
    plt.close()
    print("Saved images/sensitivity_slope.png")


def plot_efficiency_frontier(df: pd.DataFrame):
    schedules, summaries = evaluate_capacity_allocation(df, capacity_budget=25.0, value_metric="effective_value")

    fig, ax = plt.subplots(figsize=(10, 6.5))

    styles = {
        "Knapsack Optimal": {"color": "#10B981", "linestyle": "-", "linewidth": 3.0, "marker": "o"},
        "RICE Priority": {"color": "#3B82F6", "linestyle": "--", "linewidth": 2.2, "marker": "s"},
        "WSJF Priority": {"color": "#8B5CF6", "linestyle": "-.", "linewidth": 2.0, "marker": "^"},
        "Pure Impact Priority": {"color": "#EF4444", "linestyle": ":", "linewidth": 2.0, "marker": "x"},
    }

    for name, sched in schedules.items():
        st = styles.get(name, {"color": "gray", "linestyle": "-", "linewidth": 1.5, "marker": "."})
        eff_pts = [0.0] + sched["cum_effort"].tolist()
        val_pts = [0.0] + sched["cum_value"].tolist()
        ax.plot(eff_pts, val_pts, label=f"{name} (Captured: {summaries[name]['total_value_captured']} pts)", **st)

    # Capacity cutoff vertical line
    ax.axvline(25.0, color="#B91C1C", linestyle="-", linewidth=2.0, alpha=0.85)
    ax.text(25.3, 15, "Quarterly Capacity Budget (25 Person-Weeks Cutoff)", color="#B91C1C", fontweight="bold", rotation=90, va="bottom")
    ax.axvspan(0, 25.0, color="#10B981", alpha=0.06, label="Shippable within Quarter")
    ax.axvspan(25.0, ax.get_xlim()[1] if ax.get_xlim()[1] > 30 else 40, color="#EF4444", alpha=0.04, label="Backlog / Deferred")

    ax.set_xlabel("Cumulative Engineering Effort (Person-Weeks Spent)", fontweight="bold")
    ax.set_ylabel("Cumulative Value Captured (Impact × Confidence Points)", fontweight="bold")
    ax.set_title("Portfolio Efficiency Frontier: Cumulative Value vs Capacity Budget\n(Demonstrating why framework selection dictates shippable quarterly ROI)", fontweight="bold", pad=15)
    ax.legend(loc="lower right", frameon=True, facecolor="white", framealpha=0.95)
    plt.tight_layout()
    plt.savefig("images/efficiency_frontier.png")
    plt.close()
    print("Saved images/efficiency_frontier.png")


def plot_stakeholder_disagreement(df: pd.DataFrame):
    summary_df, _ = simulate_stakeholder_scores(df)

    # Sort by rank spread descending
    summary_df = summary_df.sort_values(by="rank_spread", ascending=False).reset_index(drop=True)

    fig, ax = plt.subplots(figsize=(11, 6.5))
    y_pos = np.arange(len(summary_df))

    personas = [
        ("rank_product_lead", "Product Lead", "#3B82F6", "o"),
        ("rank_engineering_lead", "Engineering Lead", "#10B981", "s"),
        ("rank_sales_and_growth_lead", "Sales Lead", "#F59E0B", "^"),
        ("rank_design_and_ux_lead", "Design Lead", "#EC4899", "D"),
    ]

    for i, row in summary_df.iterrows():
        # Connect min to max rank with line
        ax.plot([row["min_rank"], row["max_rank"]], [i, i], color="#CBD5E1", linewidth=3.5, zorder=2)

        for col, pname, color, marker in personas:
            rank_val = row[col]
            ax.scatter(rank_val, i, color=color, s=70, marker=marker, zorder=4, label=pname if i == 0 else "")

    labels = [f"{row['feature_id']}: {row['title'][:24]}... (Δ={row['rank_spread']})" for _, row in summary_df.iterrows()]
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontweight="semibold", fontsize=9)
    ax.set_xlabel("Rank by Stakeholder Persona (1 = Highest Priority)", fontweight="bold")
    ax.set_xlim(0.5, len(summary_df) + 0.5)
    ax.set_title("Cross-Functional Stakeholder Alignment & Disagreement Spread\n(Features with wide spreads indicate political/strategic misalignment requiring consensus)", fontweight="bold", pad=15)
    ax.legend(loc="lower right", frameon=True, facecolor="white", framealpha=0.9)
    plt.tight_layout()
    plt.savefig("images/stakeholder_disagreement.png")
    plt.close()
    print("Saved images/stakeholder_disagreement.png")


def plot_gaming_tornado(df: pd.DataFrame):
    df_copy = df.copy()
    df_copy["rice_score"] = calculate_rice(df_copy["reach"], df_copy["impact"], df_copy["confidence_score"], df_copy["effort"])
    gaming_df = analyze_gaming_vulnerability(df_copy, target_rank=3)

    # Filter features outside top 3
    outside_df = gaming_df[~gaming_df["already_in_tier"]].copy()
    outside_df = outside_df.sort_values(by="current_rank", ascending=True)

    fig, ax = plt.subplots(figsize=(10, 6))

    y = np.arange(len(outside_df))
    height = 0.25

    # Multipliers needed
    ax.barh(y - height, outside_df["reach_multiplier_needed"], height=height, color="#3B82F6", label="Reach Inflation Needed (x)", alpha=0.85)
    ax.barh(y, outside_df["impact_multiplier_needed"], height=height, color="#10B981", label="Impact Inflation Needed (x)", alpha=0.85)
    ax.barh(y + height, outside_df["effort_deflation_needed"], height=height, color="#EF4444", label="Effort Deflation Needed (x)", alpha=0.85)

    ax.axvline(1.5, color="#F59E0B", linestyle="--", linewidth=1.5, label="High Gaming Risk Cutoff (1.5x)")

    labels = [f"{row['feature_id']} (Rank #{row['current_rank']})" for _, row in outside_df.iterrows()]
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontweight="semibold")
    ax.set_xlabel("Required Parameter Distortion Multiplier to Enter Top 3", fontweight="bold")
    ax.set_title("Adversarial Stress Test: Roadmap Gaming Vulnerability\n(Lower multiplier = highly vulnerable to political exaggeration by a PM)", fontweight="bold", pad=15)
    ax.legend(loc="upper right", frameon=True, facecolor="white")
    plt.tight_layout()
    plt.savefig("images/gaming_tornado.png")
    plt.close()
    print("Saved images/gaming_tornado.png")


if __name__ == "__main__":
    backlog_df = pd.read_csv("data/sample_backlog.csv")
    print("Generating publication assets...")
    plot_quadrant_matrix(backlog_df)
    plot_monte_carlo_distribution(backlog_df)
    plot_sensitivity_slope(backlog_df)
    plot_efficiency_frontier(backlog_df)
    plot_stakeholder_disagreement(backlog_df)
    plot_gaming_tornado(backlog_df)
    print("All visual assets generated successfully!")
