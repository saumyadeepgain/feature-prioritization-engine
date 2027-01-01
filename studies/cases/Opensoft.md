# Opensoft synthetic replay

[Updated evaluation](../validation.md) · The RP GC slides preserve the original single-step generator and LSTM snippets. This monthly reconstruction is a separate experiment.

The portfolio prototype reconstructs an employee check-in project using a newly written NumPy LSTM. Names, measures, weights and records are illustrative. No original employee data, production use or validated psychological instrument is involved.

## Run

Install Python 3.11 or later and NumPy. The reference build used NumPy 2.3.5. Run these commands in the folder containing the script.

```sh
python -m pip install numpy==2.3.5
python opensoft.py
```

The script writes forecasts.js in the current folder. Use the optional --out argument to choose a different location. From the source tree in studies/cases, run the following to update the portfolio.

```sh
python opensoft.py --out ../../web/cases/assets/forecasts.js
```

The accompanying metrics in this note describe the deterministic reference run. Small numerical differences can arise across numerical libraries.

## Design

A seed of 202504 generates 500 profiles over 20 months, with a stable individual baseline, a shared current state across measures, and measurement noise. Each of 13 dimensions has two equally weighted indicators, scored from 0 to 100. The script provides separate sets of dimension weights for empathy and resilience. Stage membership is synthetic and never enters the model. The first profile in each stage is shown in the dashboard, with that profile excluded from the peer average.

Each input contains five consecutive observed months of both composite scores. The model predicts one month of empathy. It has one layer of 10 LSTM units and a linear output. Gradients are checked numerically before fitting. Adam minimises mean squared error on standardised inputs and labels. Scale statistics use training windows only.

| Target months | Examples | Use |
| --- | ---: | --- |
| 6–14 | 4,500 | Parameter fitting |
| 15–16 | 1,000 | Select the best epoch by validation MAE |
| 17–20 | 2,000 | One-step rolling evaluation |

This is a time split on the same profiles. For example, month 18 can use observed month 17. The test does not evaluate new hires or predictions four months ahead.

| Method | Mean absolute error, points |
| --- | ---: |
| Previous month | 4.0973 |
| Mean of previous five months | 3.9907 |
| LSTM at epoch 14 | 3.6965 |

The test root mean squared error was 4.6513 points and validation mean absolute error was 3.6034. The simulation includes temporal correlation by design. The results cannot establish accuracy on real people. Do not use these scores for employment decisions.
