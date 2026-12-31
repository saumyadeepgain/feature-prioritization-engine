# Competition case studies

The four pages in web/cases use plain HTML, JavaScript, CSS and local assets. They work with a static server or a local browser. Run the following from studies/cases to preview the portfolio.

```sh
python -m http.server 8020 --directory ../../web
```

Open /cases/bihar.html, /cases/opensoft.html, /cases/caresignal.html or /cases/dataverse.html. Each page links to the portfolio hub at /work.html. Interactive state resets on reload. The site needs no credentials, analytics, external APIs or remote scripts.

## Source boundaries

| Case | Source material | Rebuilt elements |
| --- | --- | --- |
| Bihar tourism | Team CaseT’s Business Wars 4.0 deck for IIM Bodh Gaya | A growth model, an 8% comparison path and a sensitivity table. The state figures are historical comparisons in the team deck, with unmatched vintages. |
| Opensoft | Team project scope described in portfolio CVs | A fresh rubric, a deterministic 10,000-observation synthetic panel, a trained NumPy LSTM, a time-based test and a three-tier support plan. Original employee data and weights are absent. |
| CareSignal | HiLabs APM case and CareSignal submission | A five-profile interaction model, simulated case events, a product requirements document and adjustable pilot assumptions. There is no clinical, messaging or record integration. |
| DataVerse | Team analyticsguys’ competition context and the 14-field Myntra case dataset | A new two-view dashboard using aggregate metrics. No original customer or product identifiers or source rows are distributed. The original dashboard was unavailable. |

## Rebuild

- Install Python 3.11 or later. The workbook generator needs XlsxWriter. Run `python bihar.py` for the downloadable two-sheet workbook. The CAGR assumption starts from the proposed 2025 spending base. The budget comparison is a scale ratio and cannot demonstrate incremental economic returns.
- Follow Opensoft.md to train and evaluate the example. The zipped public model contains only that document and opensoft.py. After changing either, rebuild the ZIP with `python -m zipfile -c ../../web/cases/assets/Opensoft-model.zip Opensoft.md opensoft.py`.
- The CareSignal requirements document is in web/cases/assets/CareSignal-PRD.md. State machine transitions are in the case HTML. The demo calls no real services.
- The website already includes the anonymised DataVerse aggregates. An authorised holder of the original source can use Node.js 18 or later and run `node dataverse.mjs < source.csv > ../../web/cases/assets/retail.js`. The transformer expects the original 14 fields in their supplied order and assumes plain comma-separated lines. Keep the source file outside the public directory.

### DataVerse definitions

Each grouped record starts with its segment dimensions. Shopping uses product category, city and browsing band. Checkout uses payment method, quarter, age band and recorded gender. Each record ends in seven additive measures.

1. Shopping-event count.
2. Abandoned-event count, where the abandonment flag is one.
3. Total browsing time over all events, in minutes.
4. Units on completed events, where the flag is zero.
5. Gross item value on completed events, using unit price × quantity.
6. Sum of discount amounts on completed events.
7. Total loyalty points on completed events.

Each view independently contains 3,000 events, 1,486 abandoned events and 4,524 completed units. Compute rates and averages only after summing their component totals. The groupings cannot be joined at row level. Each individual is observed once, so these data do not measure retention.

## Verification

Install Playwright and openpyxl. Run `python verify_cases.py` with a local Chromium executable on PATH or point the CHROMIUM environment variable to one. The tests compare the aggregate totals, inspect formulas through their saved values, recalculate both synthetic composites, exercise the four interfaces and verify CSV downloads. They check 320, 390, 768, 940 and 1,366 pixel browser widths.
