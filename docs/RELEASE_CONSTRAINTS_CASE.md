# Constraint-aware release planning — decision evidence

**Base repository:** `saumyadeepgain/feature-prioritization-engine`, main commit `0f3815395989802a22299d05d44362d689908d40`, tree `350afaa7991ce2616cad86d49768c1ce8f9ce606`.

## Problem

The original application already ranks features using RICE, ICE and WSJF, simulates score uncertainty and selects an impact-based knapsack plan under a capacity limit. The ranking and knapsack operate on individual features; the README explicitly asks the product manager to review dependencies before commitment. A nominally optimal subset can become infeasible when a prerequisite is missing, an item is mandatory or a specialist cannot work on two initiatives in the same release. A separate high-effort stress case can also expose how little contingency the likely-effort plan leaves.

This additive module fills that decision gap without changing the existing Python dashboard, scoring files or Cartscope UI.

## Decision model

The objective is the existing default value definition, `10 × impact × confidence_score`. Value is additive planning points, not revenue or a measured customer impact. Every feature has nonnegative planning value; positive effort is represented in exact decimal person-weeks. For every scenario supplied in the planning input, the chosen features' total effort must not exceed the corresponding hard budget. Direct/indirect prerequisites must ship in the same release; mandatory IDs include their full prerequisite closure; a pair of excluded features cannot coexist. Cycle or unknown-ID inputs are errors. If mandatory closure cannot fit capacity or contains conflicting features, the solver returns an explicit infeasibility result, with no partially selected release.

The exact deterministic branch search is bounded to 20 features and uses an optimistic suffix-value bound. Ties prefer lower effort in alphabetical scenario order and then lexicographically smaller sorted IDs. The search does not schedule calendar dates, individual staff assignments or probability distributions. A high-effort guard requires the release to fit the chosen high effort assumptions simultaneously; it does **not** estimate a probability of on-time delivery and is not the existing Monte Carlo score-ranking model. Because value and effort assumptions are not observed, the result is a decision aid, not an operational commitment.

## Illustration using the existing 10-feature synthetic backlog

The example overlay adds a **hypothetical** governance gate F09, F05/F04/F08 → F09 prerequisites, F06 → F03 prerequisite and F04/F06 staffing exclusion. These assumptions are not audited technical dependencies or customer requirements; change them after discussion with the actual team. The existing sample's descriptive business claims are not repeated or independently verified. The high-effort estimate is the `effort_max` column, not a stated 95th percentile.

| Plan | Selected | Value points | Likely person-weeks | High estimate | Capacity rule |
| --- | ---: | ---: | ---: | ---: | --- |
| Unconstrained likely | 8 | 119 | 24.0 | 37.3 | likely ≤ 25 |
| Constrained likely | 8 | 119 | 24.0 | 37.3 | likely ≤ 25 + dependencies/gates |
| Constrained high guard | 5 | 91 | 16.0 | 24.8 | likely ≤ 25 and high ≤ 25 + dependencies/gates |

The nominal solution is already compatible with these hypothetical prerequisites, so adding constraints doesn't arbitrarily inflate results. However, nominal selection's high estimate is 12.3 person-weeks above the specified 25-week reference. The high-guard plan reduces modelled high effort by 12.5 weeks while trading 28 value points and three selected items. It leaves 9 likely weeks free, but just 0.2 high-estimate weeks free. This is scenario arithmetic, not proof of reduced schedule overrun or money saved.

The high-guard selection is `F01, F02, F05, F07, F09`: F05's prerequisite is included and F09 remains mandatory. Deferred reasons expose the added high-effort cost of each candidate, plus missing closure (F06 needs F03). These are explanations for **adding** an item to the selected plan, not proof that a candidate cannot appear in a different feasible substitution. The original RICE-ranked feature scores are not redefined.

**Product recommendation:** present the 91-point guarded plan as a conservative alternative when the high effort scenario is important. Compare it with the nominal 119-point option, confirm mandatory commitments and dependencies, then consider revising the estimates/capacity or consciously accepting the stress risk. Do not pretend that the guard resolves real dependency or engineering uncertainty.

## Reproduce without touching existing app

Copy the additive files into the repository root. Only Python 3.10+ standard library is required for the new solver, tests, CLI and static review. The script reads the repository's existing illustrative `data/sample_backlog.csv`. The patch does not redistribute the source backlog file or any customer data.

```sh
python -m scripts.plan_release_constraints --output results/release_constraints_demo.json
python -m scripts.render_release_review
python -m unittest discover -s tests -p test_release_constraints.py -v
```

Open `web/release-review.html` as a local file to review the scenarios. The page is a generated snapshot of the JSON results with anchor navigation, capacity bars, feature IDs and deferral explanations; update the overlay JSON then rerun both generation commands to change the assumptions. No server, network, package installation or credentials needed. The existing app is not edited or deployed.

## Verification and limitations

- Source files were read at the pinned main commit; their local Git blob hashes matched the connector responses. `data/sample_backlog.csv` sha `7c823d6f28c7aa075db2c12f21370ee3165b5dd7`; `src/capacity.py` sha `06c6a6175b8f8c31ed588b6f390ef40fbb4031e4`; `src/scoring.py` sha `2b0125e050f44a9e06269241751f987cdeb0be4c`.
- Original capacity solver was run on the original local sample: RICE 88 points / 22.5 weeks; WSJF 119 / 24; impact 101 / 20.5; knapsack 119 / 24 (same eight selected IDs as the README and new likely baseline). The existing 7-test JavaScript calculation suite passed with retained web source and fixture. Full original pytest suite was not run because pytest is not installed; no replacement runner was fabricated.
- Seven new unittest groups pass, including 120 independently enumerated, deterministic random small problem instances. Negative checks cover unknown and duplicate IDs, cycles, invalid budgets/efforts, impossible mandatory closure and scenario mismatch. The planner finds exact decimal feasibility at the 0.1+0.2 boundary. The sample output repeats byte-identically. The generated HTML's anchors and external-resource absence were checked programmatically; real browser rendering was not available at this checkpoint.
- No business data collection, external services, production deployment, real-world results or remote repository writes were performed.

## Resume/interview-safe statement

“Extended a simulated prioritization engine with dependency-aware release planning and scenario-budget constraints. On a 10-item illustrative backlog, a conservative high-effort guard selected 91 value points within 24.8 estimated person-weeks under a 25-week limit. I validated the exact solver against independent enumeration across 120 randomized small cases.”

Clarify that the 91 points and person-weeks are hypothetical estimates. Distinguish this portfolio design from actual professional delivery performance.
