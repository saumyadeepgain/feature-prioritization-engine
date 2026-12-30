# Data and code provenance

## Olist orders

[Official repository](https://github.com/olist/work-at-olist-data/tree/master/datasets) and [public dataset card](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Credit to Olist and its dataset contributors. Use for noncommercial portfolio research under the data provider's terms. Retain attribution and applicable share-alike terms for adaptations. Do not publish exported records without reviewing the applicable licence. Saved results here contain transformed, de-identified features and aggregates. No customer or seller identifiers are included in the serving files.

Upstream CSV filenames follow olist_NAME_dataset.csv. In raw use NAME.csv. The source Git blob identifiers below record the run.

| NAME | Rows | Blob |
|---|---:|---|
| orders | 99,441 | 8133513ba3bcf576837c47aedd7fd81c5bb110fc |
| order_items | 112,650 | 469094c4785f82d594796efe376fd18fdd1596b4 |
| customers | 99,441 | 247b44f6c4836b354fb90b89f0fb8927a670fa38 |
| sellers | 3,095 | 173500dec733fff76e2d4ca9eaee8995c481ea34 |

DeliveryIQ uses one row per eligible, delivered order. No delivery date, final status, review, actual transit time or post-purchase history is in the predictor matrix. The promised date is assumed to be set at checkout. Multiple sellers are represented by the first origin alphabetically, a seller count and a same-state indicator. Label an order late only if its delivery calendar date is later than its estimated date. The 96,470 eligible rows split into 71,023 training cases, 6,844 outside the windows and 18,603 test cases. Status-conditioned sampling and historical regime change restrict generalisation. The retrospective operating point was read from the same held-out period used to compare the models. Independent validation is still due.

Retention uses all purchase attempts with item rows, counting one order once. Raw customer_unique_id links attempts across snapshots. The label is a subsequent purchase attempt during the next 60 days. Features use events strictly before the cutoff. Existing buyers can occur at both snapshots, appropriate for re-scoring existing customers. Do not describe the exercise as independent customer generalisation or realised campaign uplift.

## Electricity

[Clayton Miller and Forrest Meggers, The Building Data Genome Project](https://github.com/buds-lab/the-building-data-genome-project) · [Research article](https://www.sciencedirect.com/science/article/pii/S1876610217330047). The run uses the original release, data/raw/temp_open_utc.csv, Git blob 3db3934e0591592e6e207874faafc4bbc4e1f7c0. Keep timestamp and the first 40 meter columns, from 2014-12-01 00:00 through 2015-11-30 23:00 UTC, as raw/energy40.csv. The first meter is PrimClass_Jolie. The import example is a contiguous 720-hour excerpt. The reference comparison reports native hourly meter units. Imports interpret kw as average kilowatts for the hour.

Eligibility requires the target and observed values 1, 24 and 168 hours back. These past readings can come from the evaluation period because the task is rolling one-hour prediction. No future rows are used to normalise the series. Excluded hours can bias the comparison if missing readings concentrate around peaks. Forecast errors have no direct conversion to avoided cost.

## Existing project materials

- [Saumyadeep Gain, construction of the RAG evaluation set](https://github.com/saumyadeepgain/agentic-rag-eval-pipeline/tree/main/data/ragbench_samples). Input files are finance_10.json, biomedical_10.json and legal_10.json in raw. Original examples come from RAGBench. Retain the terms for the original domains. The app distributes only numeric document ranks and labels. The previous BM25 score comes from the original repository. Three separate TF-IDF and fusion metrics were recomputed in this package. Tokenisation and table handling can differ across implementations.
- [Cartscope](https://github.com/saumyadeepgain/feature-prioritization-engine/tree/main/web) supplies analysis.js, the simulated funnel and a GA4 query template. Its default visitor counts use a simulation, independent from Olist.
- [Meterdesk](https://github.com/saumyadeepgain/building-energy-forecasting/tree/main/meter) supplies the local CSV reader and persistence baseline calculations.
- Sitefold's ten packages, Hisaab entries, experiment counts, roadmap and 25 classifier examples are illustrative. Roles in the research scripts are hypotheses. No participant evidence has been collected.
