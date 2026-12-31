# DeliveryIQ recalibration

[Inspect the monitor](https://saumyadeep-gain.onrender.com/delivery.html) · [Reproduce scoring](../../studio/README.md) · [Olist source](../../studio/docs/SOURCES.md)

After rebuilding the Olist holdout locally using studio/src/train.py, run the following command from the repository root in the same environment.

```sh
python studies/delivery/recalibrate.py studio/reports/holdout.csv > monitoring.json
```

The fitted transform uses June only. Put the original probability on the logit scale, multiply by 1.57567, subtract 0.28860 and apply the sigmoid. The positive slope leaves rank-based review decisions unchanged. July and August have 12,507 eligible orders. The corrected probability reduced pooled Brier score from 0.05266 to 0.04675. In August it still underpredicted lateness by 2.20 percentage points.

This is a retrospective replay with fully matured labels and prior model selection on the wider interval. Before using a probability cutoff, refit on history available as of scoring, evaluate on fresh months and monitor the gap, PSI, Brier score and recall at fixed capacity. The web study presents adjustable alerts on historical aggregates. No live order feed or automatic intervention runs here.
