# Data Dictionary: Backlog Prioritization Schema

This dataset encapsulates a realistic, multi-category backlog representing 10 strategic feature initiatives across Growth, Core UX, Retention, Enterprise, Collaboration, and Platform Infrastructure.

## 1. Column Specifications

| Column Name | Data Type | Description | Valid Range / Allowed Values |
| :--- | :--- | :--- | :--- |
| `feature_id` | String (Categorical) | Unique identifier for the initiative | `F01` - `F10` |
| `title` | String | Feature initiative title | Descriptive text |
| `category` | String (Categorical) | Functional product domain | `Growth & Conversion`, `Retention & CRM`, `Core UX`, `Collaboration`, `Enterprise`, `AI & Innovation`, `Ecosystem`, `Security & Governance`, `Growth & Feedback` |
| `source` | String | Provenance of the request (e.g. Portfolio project, GitHub issue, RFC) | Traceable reference |
| `description` | String | Brief executive summary of the deliverable | Free text |
| `reach` | Integer | Estimated monthly unique users or target accounts impacted | $[0, \infty)$ |
| `reach_min` | Integer | Lower bound (p05) for Monte Carlo uncertainty sampling | $\le \text{reach}$ |
| `reach_likely` | Integer | Most likely value (mode) for PERT / Triangular distribution | Equal to `reach` |
| `reach_max` | Integer | Upper bound (p95) for Monte Carlo uncertainty sampling | $\ge \text{reach}$ |
| `impact` | Float | Qualitative user/business value impact mapped to Intercom scale | `0.25` (Minimal), `0.5` (Low), `1.0` (Medium), `2.0` (High), `3.0` (Massive) |
| `impact_min` | Float | Lower bound for impact uncertainty distribution | $0.1 - 3.0$ |
| `impact_likely` | Float | Mode for impact uncertainty distribution | $0.25 - 3.0$ |
| `impact_max` | Float | Upper bound for impact uncertainty distribution | $0.25 - 3.5$ |
| `confidence_tier` | String | Calibrated qualitative evidence tier | `High (100%)`, `Medium (80%)`, `Low (50%)`, `Moonshot (20%)` |
| `confidence_score`| Float | Quantitative decimal conversion of the confidence tier | `1.0`, `0.8`, `0.5`, `0.2` |
| `effort` | Float | Estimated engineering & design investment in person-weeks | $[0.1, 52.0]$ |
| `effort_min` | Float | Optimistic engineering estimate (person-weeks) | $\le \text{effort}$ |
| `effort_likely` | Float | Most likely engineering estimate (person-weeks) | Equal to `effort` |
| `effort_max` | Float | Pessimistic engineering estimate (person-weeks) | $\ge \text{effort}$ |
| `ease` | Float | Inverse effort proxy for ICE framework (1 = Extreme pain, 10 = Trivial) | $[1.0, 10.0]$ |
| `wsjf_user_business_value` | Integer | Relative business or customer utility in SAFe WSJF framework | $[1, 20]$ Fibonacci-style |
| `wsjf_time_criticality` | Integer | Urgency / cost of waiting in SAFe WSJF framework | $[1, 20]$ Fibonacci-style |
| `wsjf_risk_reduction` | Integer | Risk reduction or future opportunity enablement in SAFe WSJF | $[1, 20]$ Fibonacci-style |

---

## 2. Qualitative Calibration Standards

### Confidence Tiers & Evidence Grounding
To eliminate subjective scoring inflation, confidence is grounded in concrete empirical evidence:

| Tier | Value | Required Evidence Level | Typical Use Case |
| :--- | :--- | :--- | :--- |
| **High** | `1.0` (100%) | Quantified empirical proof: statistically significant A/B test results, high-volume clickstream/funnel analytics, or executed contractual RFP clauses. | Core funnel fixes, validated retention drop-offs, compliance mandates. |
| **Medium** | `0.8` (80%) | Strong qualitative indicators: repeated user research patterns ($>5$ recorded user interviews), customer support volume (>30 tickets), or proven competitor benchmarks. | Keyboard palette, ecosystem webhooks, RBAC workflows. |
| **Low** | `0.5` (50%) | Early signals: anecdotal feedback, sales rep hunches, exploratory prototypes, or unvalidated user surveys. | Complex new architectural paradigms, multiplayer CRDT engines. |
| **Moonshot** | `0.2` (20%) | Speculative hypotheses: novel AI wrappers, unvetted market bets, or high-risk exploratory features with zero prior usage history. | Generative SQL assistants, experimental interaction paradigms. |

### Impact Tiers
- **Massive (3.0)**: Transforms the core metric or unlocks major ARR tier (e.g. enterprise compliance unlocking $1M+ ARR).
- **High (2.0)**: Major step-function improvement in key retention, conversion, or engagement KPI (e.g., eliminating primary checkout drop-off).
- **Medium (1.0)**: Noticeable workflow velocity improvement for daily active users.
- **Low (0.5)**: Minor polish, cosmetic quality-of-life upgrade.
- **Minimal (0.25)**: Negligible behavioral change.
