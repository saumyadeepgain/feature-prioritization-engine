# Cartscope for e-commerce teams

[Open the workspace](https://saumyadeep-gain.onrender.com/cartscope.html) · [Example CSV](web/funnel.csv) · [GA4 export](web/ga4.sql) · [Calculations](web/analysis.js)

Cartscope connects a funnel review, a controlled experiment and a release plan. Each step can be used independently. A product manager can bring aggregate numbers to a review and leave with a plain-text brief.

## Walk through the simulated store

1. Select **Mobile**. Of 5,598 cart users, 2,320 started checkout. The difference is 3,278 people. Check event tracking, traffic mix and delivery expectations before assuming a cause.
2. Set an absolute lift of three percentage points. The additional buyer count is a scenario. It assumes the same period, audience and downstream conversion rates.
3. Select **Plan an experiment**. For the mobile cart baseline, the normal approximation gives 4,273 eligible users per arm. Set eligible daily traffic from the store. Choose a measurement window in advance and measure a matching baseline.
4. Select **Draft a roadmap item**. The selected step supplies reach. Replace impact, confidence and effort with estimates from your team. Save the item and adjust capacity.
5. Select **Export brief** before leaving. The file includes the active segment, scenario, experiment design, any comparison result and active backlog. Reloading clears this tab’s working data.

## Connect an existing store

A store analyst with an existing Google Analytics 4 export can run [this query](web/ga4.sql) in BigQuery. Replace the project, dataset and date range. Review estimated query costs before executing. Download the result as CSV including the header, then select **Import CSV**. No store credentials are needed in Cartscope.

The query counts each pseudonymous ID once under its first product-view device. It requires later timestamps for cart, checkout and purchase within the same reporting window. A purchase can involve a different product, and a person using multiple browsers can contribute multiple IDs. For a product-specific analysis, enforce item identity in the warehouse. Visitors at the end of the date range have less time to progress. Exclude immature cohorts when designing a test.

Any analytics system can supply the same five columns. Use mutually exclusive device groups with short English labels, no embedded commas and one row per device. Values are counts of distinct users, in decreasing or equal order. Export at most 50 rows and 64 KB. Omit identifiers. The static application reads the file in the current tab and has no upload endpoint.

```csv
device,visitors,carts,checkouts,purchases
Mobile,9025,5598,2320,1054
Desktop,5247,3272,2228,1217
Tablet,728,433,245,104
```

## Interpret results

- **Sizing** assumes equal allocation, independent users, a two-sided 5% significance level and 80% power. The daily volume is an editable assumption. Account for seasonality, outcome lag and repeated monitoring separately.
- **Comparison** uses a pooled two-proportion z test, an unpooled 95% Wald interval for B minus A and a 50/50 allocation check. Review allocation when its p-value is below 0.01. Keep the primary outcome fixed. Review conversion, revenue and latency guardrails before rollout. The game example reproduces the [separate simulated retention study](https://github.com/saumyadeepgain/ab-test-statistical-analysis-simulator).
- **Roadmap** ranks by RICE and solves a separate 0/1 knapsack problem using value points. The browser uses half-week increments. The full [Python dashboard](https://roadmap-sgain.onrender.com/) supports finer capacity increments, additional scoring methods and uncertainty analysis.

## Reproduce the web checks

Run from the project root using Node 22 or later. The calculations use only built-in modules. The interaction tests use jsdom 26.

```bash
node --test web-tests/analysis.test.js
npm install --no-save --no-package-lock jsdom@26
node --test web-tests/flow.test.js
python -m http.server 8000 --directory web --bind 127.0.0.1
```

Open [Cartscope locally](http://127.0.0.1:8000/cartscope.html). Serve only the `web` folder when hosting the static site. The static site and the Python dashboard are separate deployments.
