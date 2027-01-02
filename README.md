# Feature prioritization under a capacity constraint

[New model comparisons](studies/round2/README.md) · [Sitefold drawing exercise](https://saumyadeep-gain.onrender.com/sitefold-review.html)

[Updated evaluation](studies/validation.md) · Explore the neural reader, model comparisons, timing checks and two historical commerce datasets.

[**Explore 23 projects**](https://saumyadeep-gain.onrender.com/work.html) · [Sitefold](https://saumyadeep-gain.onrender.com/sitefold.html) · [Architectural portfolio](https://saumyadeep-gain.onrender.com/architecture/index.html) · [Code, data and evaluation notes](studies/README.md)

[Open Project Studio](https://saumyadeep-gain.onrender.com/studio.html) · [Six demos and source](studio/README.md) · [Open OfferLab](https://saumyadeep-gain.onrender.com/offerlab.html)

[Open Cartscope](https://saumyadeep-gain.onrender.com/cartscope.html#roadmap) · [Launch Python dashboard](https://roadmap-sgain.onrender.com) · [Project portfolio](https://saumyadeep-gain.onrender.com/)

The companion [Cartscope workspace](https://saumyadeep-gain.onrender.com/cartscope.html) connects an e-commerce funnel to an experiment and a release plan. It runs in the browser with a simulated shop or a local CSV. See [the store walkthrough](CARTSCOPE.md) for GA4 export, assumptions and tests.

The hosted Python demo uses sample data and may take a minute or two to wake up.

A product team has **25 person-weeks** and ten proposals. Which features should make the next release? Explore how RICE, ICE and WSJF change the order, then compare a ranked roadmap with a combination that fits the budget.

[Sample backlog](data/sample_backlog.csv) · [Scoring formulas](src/scoring.py) · [Capacity solver](src/capacity.py) · [Dashboard](app.py)

## A decision from the sample backlog

Express checkout leads the RICE ranking. Its estimated reach of 24,000, impact of 2, confidence of 100% and effort of three weeks give a score of **16,000**. A ranking alone leaves a separate question open. What is the best combination of features for this quarter?

| Planning method | Features | Person-weeks used | Value points |
| --- | ---: | ---: | ---: |
| RICE order | 7 | 22.5 | 88 |
| WSJF order | 8 | 24.0 | **119** |
| Impact order | 5 | 20.5 | 101 |
| Knapsack optimizer | 8 | 24.0 | **119** |

**Recommendation for this exercise.** Start with the WSJF plan. It selects the same eight items as the optimizer and leaves one week free. Review the two deferred items, F04 and F06, for dependencies before committing.

The figures above come from the [illustrative CSV](data/sample_backlog.csv). Value is defined as **10 × impact × confidence** per feature. This objective omits reach, so a lower RICE total does not establish a worse customer outcome. The scores represent planning assumptions, with no measured revenue attached.

![Sensitivity of feature rankings to changes in effort](images/sensitivity_slope.png)

## Try a different quarter

```bash
git clone https://github.com/saumyadeepgain/feature-prioritization-engine.git
cd feature-prioritization-engine
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

1. Open the capacity tab. Choose a planning method and download the selected initiatives as CSV.
2. Reduce capacity to 20 weeks and compare which features drop out. Ranked plans stop at the first item that cannot fit. The optimizer can skip items and rounds effort up to tenths of a week.
3. Increase the effort penalty or explore the Monte Carlo tab. Use [the input ranges](data/data_dictionary.md) to see which rankings depend on uncertain estimates.

For a custom backlog, copy the sample CSV schema, keep feature IDs unique, use positive effort and express confidence between zero and one. Preserve the low, likely and high estimates for simulation.

## Inspect the analysis

| Question | Implementation |
| --- | --- |
| How do score weights change the order? | [Sensitivity analysis](src/sensitivity.py) |
| How often does a feature finish near the top? | [Monte Carlo simulation](src/monte_carlo.py) |
| Where do stakeholders disagree? | [Stakeholder scenarios](src/stakeholder.py) |
| Which estimates can distort the ranking? | [Estimate stress tests](src/gaming.py) |

Run `python -m pytest -q` for scoring and capacity tests. The [notebook](notebooks/analysis_walkthrough.ipynb) provides a longer walkthrough. The [funnel study](https://github.com/saumyadeepgain/funnel-retention-analysis) and [experiment simulator](https://github.com/saumyadeepgain/ab-test-statistical-analysis-simulator) illustrate how to identify and test a checkout opportunity.

## Constraint-aware release review

[Decision evidence](docs/RELEASE_CONSTRAINTS_CASE.md) and [generated offline review](web/release-review.html) compare the nominal plan against a high-effort guard, prerequisites, mandatory features and exclusions. In the existing ten-item illustrative backlog, the nominal 119 points / 24 likely weeks reaches 37.3 high-estimate weeks; the guarded solution selects 91 planning points within 24.8 high-estimate weeks against a 25-week limit. These are hypothetical planning inputs, not measured value or delivery forecasts. Seven new test groups include independent enumeration of 120 generated small cases. Regenerate locally using the documented commands. This review is distinct from the live capacity dashboard.

## Refresh the public demos

Run `python scripts/publish_demos.py ../rfm-customer-segmentation` from this directory with the [OfferLab source repository](https://github.com/saumyadeepgain/rfm-customer-segmentation/tree/main/offerlab) checked out alongside this repository. The script verifies the public Studio data, adds a portfolio link to the hosted copy of OfferLab and writes both static pages to `web/`. The original OfferLab release used commit `74d365bf876cf18d848af928d826de0854613a85`. Only the public HTML belongs in the static site.
