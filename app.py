"""
Feature Prioritization Engine (RICE / ICE / WSJF)
Interactive Streamlit Application
"""

import os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import io

from src.scoring import (
    calculate_rice,
    calculate_ice,
    calculate_wsjf,
    sort_backlog,
    compute_single_factor_correlations,
    format_rice_audit,
    classify_quadrant,
    CONFIDENCE_TIERS,
    IMPACT_TIERS,
)
from src.monte_carlo import run_monte_carlo_simulation
from src.sensitivity import (
    evaluate_weighting_schemes,
    compute_effort_sensitivity_curve,
    WEIGHTING_SCHEMES,
)
from src.stakeholder import simulate_stakeholder_scores
from src.gaming import analyze_gaming_vulnerability
from src.capacity import evaluate_capacity_allocation

# -----------------------------------------------------------------------------
# PAGE CONFIGURATION & CUSTOM STYLING
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Feature Prioritization Engine | RICE • ICE • WSJF",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="auto",
)

st.markdown(
    """
    <style>
    @media (max-width: 640px) {
        [data-testid="stMainBlockContainer"] { padding-top: 4.5rem; }
        [data-testid="stMain"] h1 { font-size: 1.75rem; line-height: 1.18; }
        [data-testid="stMain"] h2 { font-size: 1.45rem; }
    }

    /* Metric Card Polish */
    div[data-testid="stMetricValue"] {
        font-size: 1.8rem;
        font-weight: 700;
        color: #1E3A8A;
    }
    div[data-testid="stMetricLabel"] {
        font-weight: 600;
        color: #4B5563;
    }
    .custom-card {
        background-color: #F8FAFC;
        border-radius: 8px;
        padding: 16px 20px;
        border: 1px solid #E2E8F0;
        margin-bottom: 15px;
    }
    .badge-win {
        background-color: #DEF7EC;
        color: #03543F;
        padding: 4px 8px;
        border-radius: 4px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .badge-bet {
        background-color: #E1EFFE;
        color: #1E429F;
        padding: 4px 8px;
        border-radius: 4px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .badge-risk {
        background-color: #FDE8E8;
        color: #9B1C1C;
        padding: 4px 8px;
        border-radius: 4px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# -----------------------------------------------------------------------------
# SESSION STATE & DATA LOADING
# -----------------------------------------------------------------------------
@st.cache_data
def load_default_backlog() -> pd.DataFrame:
    return pd.read_csv("data/sample_backlog.csv")


if "backlog_df" not in st.session_state:
    st.session_state.backlog_df = load_default_backlog()

# -----------------------------------------------------------------------------
# SIDEBAR CONTROLS
# -----------------------------------------------------------------------------
with st.sidebar:
    st.title("🎯 Prioritization Engine")
    st.caption("Decisions under Capacity & Uncertainty")

    st.markdown("---")
    st.subheader("📁 Backlog Source")
    if os.getenv("PUBLIC_DEMO") == "1":
        st.caption("Explore ten hypothetical sample initiatives. For private backlogs, run the app locally.")
        preset_choice = "Sample"
    else:
        preset_choice = st.selectbox(
            "Load Preset Backlog",
            ["Default: SaaS Portfolio Backlog (10 Initiatives)", "Upload Custom CSV", "Reset to Default"],
            index=0,
        )

    if preset_choice == "Reset to Default":
        st.session_state.backlog_df = load_default_backlog()
        st.success("Reset backlog to default dataset.")

    elif preset_choice == "Upload Custom CSV":
        uploaded_file = st.file_uploader("Choose a CSV file", type="csv")
        if uploaded_file is not None:
            try:
                uploaded_df = pd.read_csv(uploaded_file)
                st.session_state.backlog_df = uploaded_df
                st.success("Uploaded custom backlog!")
            except Exception as e:
                st.error(f"Error loading CSV: {e}")

    st.markdown("---")
    st.subheader("⚖️ Scoring Formula Weights")
    w_reach = st.slider("Reach Weight ($w_r$)", 0.5, 3.0, 1.0, 0.1)
    w_impact = st.slider("Impact Weight ($w_i$)", 0.5, 3.0, 1.0, 0.1)
    w_conf = st.slider("Confidence Weight ($w_c$)", 0.5, 3.0, 1.0, 0.1)
    w_effort = st.slider("Effort Penalty ($w_e$)", 0.5, 3.0, 1.0, 0.1)
    weights = {"reach": w_reach, "impact": w_impact, "confidence": w_conf, "effort": w_effort}

    st.markdown("---")
    st.subheader("📐 Team Capacity Budget")
    capacity_budget = st.slider("Quarterly Capacity (Person-Weeks)", 5.0, 50.0, 25.0, 1.0)

    st.markdown("---")
    st.subheader("🎲 Monte Carlo Settings")
    mc_iterations = st.number_input("Simulations ($N$)", 500, 5000, 2000, 500)
    mc_seed = st.number_input("Random Seed", 1, 9999, 42)


# -----------------------------------------------------------------------------
# CORE RECALCULATION PIPELINE
# -----------------------------------------------------------------------------
df = st.session_state.backlog_df.copy()

# Ensure required columns exist
required_cols = ["feature_id", "title", "reach", "impact", "confidence_score", "effort"]
missing = [c for c in required_cols if c not in df.columns]
if missing:
    st.error(f"Missing required columns in backlog: {missing}")
    st.stop()

# Ensure numeric types
for c in ["reach", "impact", "confidence_score", "effort"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
    if df.empty or not np.isfinite(df[c]).all() or (df[c] < 0).any():
        st.error(f"Enter a finite, nonnegative {c} for every initiative.")
        st.stop()
if (df.effort <= 0).any() or (df.confidence_score > 1).any():
    st.error("Effort must be positive and confidence must be between 0 and 1.")
    st.stop()

# Calculate scores
df["rice_score"] = calculate_rice(df["reach"], df["impact"], df["confidence_score"], df["effort"], weights=weights)

if "ease" in df.columns:
    df["ice_score"] = calculate_ice(df["impact"], df["confidence_score"], pd.to_numeric(df["ease"], errors="coerce").fillna(5.0))
else:
    df["ice_score"] = calculate_ice(df["impact"], df["confidence_score"], np.maximum(10.0 - df["effort"], 1.0))

if "wsjf_user_business_value" in df.columns:
    df["wsjf_cod"], df["wsjf_score"] = calculate_wsjf(
        pd.to_numeric(df["wsjf_user_business_value"], errors="coerce").fillna(10),
        pd.to_numeric(df["wsjf_time_criticality"], errors="coerce").fillna(10),
        pd.to_numeric(df["wsjf_risk_reduction"], errors="coerce").fillna(10),
        df["effort"],
    )
else:
    df["wsjf_cod"] = df["impact"] * 10
    df["wsjf_score"] = df["wsjf_cod"] / np.maximum(df["effort"], 0.1)

# Sort by RICE with tie-breaking
ranked_df = sort_backlog(df, primary_score_col="rice_score")

# -----------------------------------------------------------------------------
# TOP EXECUTIVE HEADER
# -----------------------------------------------------------------------------
st.title("🎯 Prioritization Decision Engine")
st.caption("[← Portfolio](https://saumyadeep-gain.onrender.com/#work) · Open the sidebar to adjust scoring weights and quarterly capacity.")
st.markdown(
    "Rank the sample backlog and choose a release that fits the quarter. Change the assumptions to see which features move up or down."
)

# Metric Row
col1, col2, col3, col4, col5 = st.columns(5)
top_feat = ranked_df.iloc[0]
col1.metric("Total Initiatives", len(ranked_df))
col2.metric("🏆 #1 Priority", f"{top_feat['feature_id']}")
col3.metric("Top RICE Score", f"{top_feat['rice_score']:,.0f}")
col4.metric("Total Backlog Effort", f"{ranked_df['effort'].sum():.1f} wks")
col5.metric("Quarterly Capacity", f"{capacity_budget:.0f} wks")

# -----------------------------------------------------------------------------
# MAIN INTERFACE TABS
# -----------------------------------------------------------------------------
tab_backlog, tab_frameworks, tab_sensitivity, tab_monte_carlo, tab_stakeholders, tab_capacity = st.tabs(
    [
        "📋 Ranked Backlog & Audit",
        "⚖️ Multi-Framework & 2×2 Matrix",
        "🔀 Sensitivity & Weighting",
        "🎲 Monte Carlo Uncertainty",
        "👥 Stakeholder Disagreement & Gaming",
        "📐 Capacity Planning & Frontier",
    ]
)

# =============================================================================
# TAB 1: RANKED BACKLOG & AUDIT VIEW
# =============================================================================
with tab_backlog:
    st.subheader("Interactive Backlog Prioritization Grid")
    st.caption("Edit values directly below to dynamically recalculate scores and rank cascades.")

    # Display clean table
    display_cols = [
        "rank", "feature_id", "title", "category", "reach", "impact",
        "confidence_tier", "confidence_score", "effort", "rice_score"
    ]
    avail_cols = [c for c in display_cols if c in ranked_df.columns]

    st.dataframe(
        ranked_df[avail_cols].style.format({
            "reach": "{:,.0f}",
            "impact": "{:.2f}",
            "confidence_score": "{:.2f}",
            "effort": "{:.1f}",
            "rice_score": "{:,.1f}",
        }).background_gradient(subset=["rice_score"], cmap="Blues"),
        use_container_width=True,
        height=380,
    )

    # Score Audit Drilldown
    st.markdown("---")
    st.subheader("🔍 Mathematical Transparency Audit")
    st.markdown(
        "Click any initiative below to inspect its exact arithmetic formula, provenance, and rationale."
    )

    selected_feat_id = st.selectbox("Select Feature to Audit", ranked_df["feature_id"].tolist())
    audit_row = ranked_df[ranked_df["feature_id"] == selected_feat_id].iloc[0]

    audit_str = format_rice_audit(
        audit_row["reach"], audit_row["impact"], audit_row["confidence_score"],
        audit_row["effort"], audit_row["rice_score"]
    )

    st.markdown(
        f"""
        <div class="custom-card">
            <h4>{audit_row['feature_id']}: {audit_row['title']}</h4>
            <p><strong>Category:</strong> {audit_row.get('category', 'N/A')} | <strong>Source:</strong> {audit_row.get('source', 'N/A')}</p>
            <p><strong>Description:</strong> {audit_row.get('description', 'N/A')}</p>
            <hr/>
            <p style="font-size: 1.15rem; font-family: monospace; color: #1E3A8A;">
                <strong>RICE Formula:</strong> {audit_str}
            </p>
            <p style="font-size: 0.9rem; color: #4B5563;">
                • Reach = {audit_row['reach']:,.0f} users/mo<br/>
                • Impact = {audit_row['impact']} (Scale: 0.25 to 3.0)<br/>
                • Confidence = {audit_row['confidence_score']} ({audit_row.get('confidence_tier', 'N/A')})<br/>
                • Effort = {audit_row['effort']} person-weeks
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Single-Factor Correlation Benchmarks
    st.markdown("---")
    st.subheader("📊 Single-Factor Heuristic Benchmark")
    st.markdown(
        "Does RICE provide true multi-dimensional signal, or does it merely reproduce a naive single-variable sort? "
        "Spearman correlation ($\rho$) demonstrates whether RICE is just low-effort sorting in disguise."
    )

    corr_bench = compute_single_factor_correlations(ranked_df, primary_score_col="rice_score")
    corr_df = pd.DataFrame(corr_bench).T
    corr_df.columns = ["Spearman Correlation (ρ)", "Kendall Tau (τ)"]
    st.table(corr_df.style.format("{:.3f}").background_gradient(cmap="coolwarm", vmin=-1.0, vmax=1.0))

    # Export Section
    st.markdown("---")
    col_csv, col_json = st.columns(2)
    csv_data = ranked_df.to_csv(index=False).encode("utf-8")
    col_csv.download_button(
        "📥 Export Ranked Backlog (CSV)",
        data=csv_data,
        file_name="ranked_backlog_rice.csv",
        mime="text/csv",
    )
    json_data = ranked_df.to_json(orient="records", indent=2)
    col_json.download_button(
        "📥 Export Ranked Backlog (JSON)",
        data=json_data,
        file_name="ranked_backlog_rice.json",
        mime="application/json",
    )


# =============================================================================
# TAB 2: MULTI-FRAMEWORK & 2X2 MATRIX
# =============================================================================
with tab_frameworks:
    st.subheader("Cross-Framework Comparison & 2×2 Prioritization Matrix")
    st.markdown(
        "Different product organizations deploy different scoring philosophies: **RICE** (Intercom product teams), "
        "**ICE** (Sean Ellis growth teams), and **WSJF** (SAFe enterprise agile). Below is how your backlog ranks under each."
    )

    comp_df = ranked_df.copy()
    comp_df["rice_rank"] = comp_df["rank"]
    comp_df["ice_rank"] = comp_df["ice_score"].rank(ascending=False, method="min").astype(int)
    comp_df["wsjf_rank"] = comp_df["wsjf_score"].rank(ascending=False, method="min").astype(int)

    st.dataframe(
        comp_df[[
            "feature_id", "title", "rice_score", "rice_rank", "ice_score", "ice_rank", "wsjf_score", "wsjf_rank"
        ]].style.format({
            "rice_score": "{:,.1f}", "ice_score": "{:.1f}", "wsjf_score": "{:.2f}"
        }),
        use_container_width=True,
    )

    # 2x2 Priority Matrix (Plotly)
    st.markdown("---")
    st.subheader("Classic 2×2 Value vs. Effort Matrix")

    med_impact = ranked_df["impact"].median()
    med_effort = ranked_df["effort"].median()

    fig_matrix = px.scatter(
        ranked_df,
        x="effort",
        y="impact",
        size="reach",
        color="confidence_tier",
        hover_name="title",
        hover_data={"feature_id": True, "reach": True, "impact": True, "effort": True, "rice_score": ":.1f"},
        text="feature_id",
        title=f"2×2 Prioritization Matrix (Dotted lines = Medians: Effort {med_effort:.1f}w, Impact {med_impact:.2f})",
        labels={"effort": "Engineering Effort (Person-Weeks)", "impact": "Impact Scale (0.25 - 3.0)"},
        color_discrete_map={
            "High (100%)": "#10B981",
            "Medium (80%)": "#3B82F6",
            "Low (50%)": "#F59E0B",
            "Moonshot (20%)": "#EF4444",
        },
    )
    fig_matrix.add_vline(x=med_effort, line_dash="dash", line_color="#9CA3AF")
    fig_matrix.add_hline(y=med_impact, line_dash="dash", line_color="#9CA3AF")
    fig_matrix.update_traces(textposition="top center")
    fig_matrix.update_layout(height=520, template="plotly_white")

    st.plotly_chart(fig_matrix, use_container_width=True)


# =============================================================================
# TAB 3: SENSITIVITY & WEIGHTING ANALYSIS
# =============================================================================
with tab_sensitivity:
    st.subheader("Weighting Sensitivity & Rank Stability")
    st.markdown(
        "A robust prioritization engine does not collapse when weights fluctuate. "
        "Below we evaluate the same backlog under 5 distinct strategic lenses."
    )

    res_schemes, corr_schemes = evaluate_weighting_schemes(ranked_df)

    col_slope, col_corr = st.columns([3, 2])

    with col_slope:
        st.markdown("**Rank Migration Slope Chart**")
        scheme_cols = [
            ("rank_balanced_standard_rice", "Balanced"),
            ("rank_impact-heavy", "Impact-Heavy"),
            ("rank_reach-heavy", "Reach-Heavy"),
            ("rank_effort-averse_quick_wins", "Effort-Averse"),
        ]

        fig_slope = go.Figure()
        for _, row in res_schemes.iterrows():
            y_vals = [row[c] for c, _ in scheme_cols]
            fig_slope.add_trace(
                go.Scatter(
                    x=[name for _, name in scheme_cols],
                    y=y_vals,
                    mode="lines+markers+text",
                    name=f"{row['feature_id']}: {row['title'][:16]}",
                    text=[f"#{int(y)}" for y in y_vals],
                    textposition="top center",
                )
            )
        fig_slope.update_layout(
            yaxis=dict(autorange="reversed", title="Backlog Rank (1 = Top)"),
            height=480,
            template="plotly_white",
            showlegend=True,
        )
        st.plotly_chart(fig_slope, use_container_width=True)

    with col_corr:
        st.markdown("**Pairwise Rank Stability Matrix (Spearman ρ)**")
        st.caption("Quantifies how much strategic weighting choices alter overall ranking.")
        st.dataframe(
            corr_schemes.style.background_gradient(cmap="Blues", vmin=0.0, vmax=1.0).format("{:.2f}"),
            use_container_width=True,
            height=300,
        )

    # Single-Feature Effort Elasticity
    st.markdown("---")
    st.subheader("Single-Feature Effort Elasticity Curve")
    st.caption(
        "Effort is the most volatile estimate in software development. "
        "Test how much an engineering slip on a specific feature degrades its rank."
    )

    feat_target = st.selectbox("Select Feature to Stress Test Effort", ranked_df["feature_id"].tolist())
    curve_df = compute_effort_sensitivity_curve(ranked_df, target_feature_id=feat_target, effort_range=(0.5, 12.0), steps=40)

    fig_curve = px.line(
        curve_df,
        x="effort",
        y="rank",
        title=f"Effort Sensitivity: How Rank Degrades for {feat_target} as Effort Expands",
        labels={"effort": "Simulated Effort (Person-Weeks)", "rank": "Resulting Backlog Rank"},
        markers=True,
    )
    fig_curve.update_yaxes(autorange="reversed")
    fig_curve.add_hline(y=3.5, line_dash="dash", line_color="green", annotation_text="Top 3 Cutoff")
    fig_curve.add_hline(y=5.5, line_dash="dash", line_color="orange", annotation_text="Top 5 Cutoff")
    fig_curve.update_layout(height=400, template="plotly_white")
    st.plotly_chart(fig_curve, use_container_width=True)


# =============================================================================
# TAB 4: MONTE CARLO & UNCERTAINTY SIMULATION
# =============================================================================
with tab_monte_carlo:
    st.subheader("Monte Carlo Uncertainty Simulation (Addressing False Precision)")
    st.markdown(
        "> ⚠️ **The False Precision Critique**: Multiplying single-point estimates produces a deceptively precise decimal score "
        "(e.g., 42.67 vs 41.80) that masks deep estimation variance. "
        "Here, each input is modeled as a Beta-PERT continuous probability distribution, revealing empirical score distributions "
        "and win probabilities."
    )

    if st.button("🚀 Run Monte Carlo Simulation", type="primary"):
        with st.spinner("Executing 2,000 PERT iterations per feature..."):
            summary_mc, scores_mc, ranks_mc = run_monte_carlo_simulation(
                ranked_df, iterations=mc_iterations, seed=mc_seed
            )
            st.session_state["mc_summary"] = summary_mc
            st.session_state["mc_scores"] = scores_mc
            st.session_state["mc_ranks"] = ranks_mc

    if "mc_summary" in st.session_state:
        mc_sum = st.session_state["mc_summary"]

        st.dataframe(
            mc_sum[[
                "feature_id", "title", "risk_archetype", "sim_median", "sim_p05", "sim_p95",
                "avg_rank", "prob_top_3_pct", "prob_top_5_pct", "spread_ratio"
            ]].style.format({
                "sim_median": "{:,.1f}", "sim_p05": "{:,.1f}", "sim_p95": "{:,.1f}",
                "avg_rank": "{:.1f}", "prob_top_3_pct": "{:.1f}%", "prob_top_5_pct": "{:.1f}%",
                "spread_ratio": "{:.2f}"
            }),
            use_container_width=True,
        )

        # Plot error bars
        fig_ci = go.Figure()
        sorted_mc = mc_sum.sort_values(by="sim_median", ascending=True)

        for _, r in sorted_mc.iterrows():
            fig_ci.add_trace(
                go.Scatter(
                    x=[r["sim_median"]],
                    y=[f"{r['feature_id']}: {r['title'][:20]}"],
                    error_x=dict(
                        type="data",
                        symmetric=False,
                        array=[r["sim_p95"] - r["sim_median"]],
                        arrayminus=[r["sim_median"] - r["sim_p05"]],
                        color="#3B82F6",
                        thickness=2.5,
                        width=6,
                    ),
                    mode="markers",
                    marker=dict(size=9, color="#1E3A8A"),
                    name=r["feature_id"],
                    showlegend=False,
                )
            )

        fig_ci.update_layout(
            title="Score Confidence Intervals: P05 to P95 Uncertainty Bounds (Thin bar = P05–P95, Dot = Median)",
            xaxis_title="Simulated RICE Score (Log Scale)",
            xaxis_type="log",
            height=460,
            template="plotly_white",
        )
        st.plotly_chart(fig_ci, use_container_width=True)


# =============================================================================
# TAB 5: STAKEHOLDER DISAGREEMENT & ADVERSARIAL GAMING
# =============================================================================
with tab_stakeholders:
    st.subheader("Cross-Functional Disagreement & Roadmap Gaming Defense")

    subtab_stakeholder, subtab_gaming = st.tabs(["👥 Stakeholder Persona Alignment", "🛡️ Adversarial Gaming Stress Test"])

    with subtab_stakeholder:
        st.markdown(
            "Impact and Confidence are inherently subjective. Engineering, Sales, and Design leads view roadmaps "
            "through different organizational incentives. Below is the modeled divergence."
        )
        stakeholder_sum, _ = simulate_stakeholder_scores(ranked_df)

        st.dataframe(
            stakeholder_sum[[
                "feature_id", "title", "alignment_status", "rank_spread",
                "rank_product_lead", "rank_engineering_lead", "rank_sales_and_growth_lead", "rank_design_and_ux_lead"
            ]],
            use_container_width=True,
        )

        # Disagreement visualization
        fig_disagree = go.Figure()
        sorted_st = stakeholder_sum.sort_values(by="rank_spread", ascending=False)
        for _, row in sorted_st.iterrows():
            ranks = [
                row["rank_product_lead"], row["rank_engineering_lead"],
                row["rank_sales_and_growth_lead"], row["rank_design_and_ux_lead"]
            ]
            fig_disagree.add_trace(
                go.Scatter(
                    x=ranks,
                    y=[row["feature_id"]] * 4,
                    mode="markers",
                    marker=dict(size=11),
                    name=row["feature_id"],
                    showlegend=False,
                )
            )
            fig_disagree.add_shape(
                type="line",
                x0=min(ranks), x1=max(ranks),
                y0=row["feature_id"], y1=row["feature_id"],
                line=dict(color="#CBD5E1", width=3),
            )
        fig_disagree.update_layout(
            title="Rank Variance per Feature Across 4 Stakeholder Roles",
            xaxis_title="Assigned Rank (1 = Top Priority)",
            height=450,
            template="plotly_white",
        )
        st.plotly_chart(fig_disagree, use_container_width=True)

    with subtab_gaming:
        st.markdown(
            "> 🛡️ **Roadmap Gaming**: RICE can be gamed by inflating Reach or low-balling Effort. "
            "This adversarial stress test calculates exactly how much parameter distortion is required "
            "to sneak an initiative into the Top 3."
        )
        target_k = st.slider("Target Rank to Breach", 1, 5, 3)
        gaming_df = analyze_gaming_vulnerability(ranked_df, target_rank=target_k)

        st.dataframe(
            gaming_df[[
                "feature_id", "title", "current_rank", "gaming_ease",
                "reach_multiplier_needed", "impact_multiplier_needed", "effort_deflation_needed"
            ]].style.format({
                "reach_multiplier_needed": "{:.2f}x",
                "impact_multiplier_needed": "{:.2f}x",
                "effort_deflation_needed": "{:.2f}x",
            }),
            use_container_width=True,
        )


# =============================================================================
# TAB 6: CAPACITY PLANNING & EFFICIENCY FRONTIER
# =============================================================================
with tab_capacity:
    st.subheader("Quarterly Capacity Planning & Portfolio Efficiency Frontier")
    st.markdown(
        f"Real prioritization operates under a strict budget constraint. With a quarterly budget of **{capacity_budget:.0f} person-weeks**, "
        "how many modeled value points would each prioritization strategy select before capacity runs out?"
    )

    schedules, summaries = evaluate_capacity_allocation(ranked_df, capacity_budget=capacity_budget)

    st.caption("Value points are planning estimates, not delivered impact. Selected does not mean shipped. Value points = 10 × impact × confidence. Ranked plans stop at the first item that does not fit. The optimizer rounds effort up to tenths of a person-week.")
    # Display KPI summary cards
    c1, c2, c3, c4 = st.columns(4)
    for idx, (sname, smetrics) in enumerate(summaries.items()):
        col = [c1, c2, c3, c4][idx]
        col.metric(
            sname,
            f"{smetrics['total_value_captured']:.1f} Value Pts",
            f"{smetrics['features_shipped']} Selected ({smetrics['effort_utilized']}w used)",
        )

    # Plot frontier
    fig_front = go.Figure()
    for sname, sched in schedules.items():
        fig_front.add_trace(
            go.Scatter(
                x=[0.0] + sched["cum_effort"].tolist(),
                y=[0.0] + sched["cum_value"].tolist(),
                mode="lines+markers",
                name=f"{sname} ({summaries[sname]['total_value_captured']:.0f} pts)",
            )
        )

    fig_front.add_vline(
        x=capacity_budget,
        line_dash="dash",
        line_color="#EF4444",
        annotation_text=f"Capacity Budget: {capacity_budget:.0f} wks",
        annotation_position="top right",
    )
    fig_front.update_layout(
        title="Portfolio Efficiency Frontier: Cumulative Value vs Cumulative Effort Spent",
        xaxis_title="Cumulative Engineering Effort (Person-Weeks)",
        yaxis_title="Cumulative Modeled Value (Impact × Confidence Points)",
        height=480,
        template="plotly_white",
    )
    st.plotly_chart(fig_front, use_container_width=True)

    # Detailed shippable schedule
    st.markdown("---")
    st.subheader("Review the proposed roadmap")
    strategy = st.selectbox("Planning method", list(schedules))
    rice_sched = schedules[strategy].copy()
    rice_sched["rank"] = range(1, len(rice_sched) + 1)
    st.download_button("Download selected initiatives", rice_sched.loc[rice_sched["committed"],
                       ["feature_id", "title", "effort", "value"]].to_csv(index=False),
                       "roadmap.csv", "text/csv")
    st.dataframe(
        rice_sched[[
            "rank", "feature_id", "title", "effort", "cum_effort", "value", "cum_value", "committed"
        ]].style.format({
            "effort": "{:.1f}", "cum_effort": "{:.1f}", "value": "{:.1f}", "cum_value": "{:.1f}"
        }).apply(
            lambda col: ["background-color: #DEF7EC" if v else "background-color: #FDE8E8" for v in rice_sched["committed"]],
            subset=["committed"]
        ),
        use_container_width=True,
    )
