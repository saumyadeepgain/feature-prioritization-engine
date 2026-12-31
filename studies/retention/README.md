# 60-day repeat purchase

[Open the standalone dashboard](https://saumyadeep-gain.onrender.com/retention.html) · [Static HTML with embedded aggregate results](../../web/retention.html) · [Source data and licence notes](../../studio/docs/SOURCES.md)

The snapshot uses earlier order attempts, including cancellations. Repeat means at least one order attempt in the next 60 days. This definition measures demand, and a deployment would also need a fulfilled-order outcome. The February 2018 training cohort has 50,512 buyers. June has 77,194 with 314 repeats. Average precision was 0.0171 versus 0.00646 for recency alone. Absolute response remains very low. A buyer can appear in both snapshots. This evaluates later scoring of existing customers.

Run in a new folder with the Olist orders, order_items and customers CSVs. Both upstream and short filenames work. Only aggregates are saved.

```sh
python -m pip install numpy pandas scikit-learn
python run.py /path/to/olist
```

Open retention.json to compare the saved evaluation. The reminder calculation assumes an absolute lift and a net margin per incremental order. The UCI segmentation and Hillstrom randomized experiment linked in the dashboard use different populations.
