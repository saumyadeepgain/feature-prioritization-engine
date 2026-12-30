# Project Studio

**[Open Project Studio](https://saumyadeep-gain.onrender.com/studio.html)** or [download the standalone HTML](../web/studio.html) with Download raw file. Open the saved file in a modern browser. All six experiences run without installing Python. No external requests are required.

| Start here | Decision | Source |
|---|---|---|
| **Sitefold** | A window drawing changes. Which approved deliveries have to reopen? | [Revision graph, intent routing and review actions](web/site.js) |
| **DeliveryIQ** | How many orders can we afford to review when the score overestimates absolute risk? | [Model](src/train.py) · [FastAPI service](api.py) · [Diagnostics](web/delivery.js) |
| **Meterdesk** | Which sites do better with the last hour than a pooled forecast? | [Building study](src/energy.py) |
| **Cartscope** | Can the mobile audience support a three-point lift test? Which release fits the time budget? | [Workflow](web/cart.js) · [Repeat buyer model](src/retention.py) |
| **Hisaab** | How can four flatmates settle their expenses without losing a paisa to rounding? | [Ledger and transfer algorithm](web/split.js) |
| **Retrieval Lab** | Which original source documents are absent from the top five results? | [Rankings](src/lab.py) |

## What the evidence supports

- Of 18,603 delivered orders held out in time, the highest-ranked 1,861 contain 134 late deliveries. Inspect the June to August fall in lift before deciding what to automate.
- Across 40 meter series, gradient boosting led at 38. The previous hour won at two. Use the All meters tab to inspect those exceptions.
- A simulated checkout hypothesis needs 4,273 users per arm. Its 5,598 eligible mobile cart users fall short by 2,948. No campaign outcome has been assumed.
- Sitefold and Hisaab are interactive prototypes. Local storage depends on the browser. Only use fictitious tasks and expenses. [Pilot and acceptance plan](docs/REVIEW.md) · [Data sources and limits](docs/SOURCES.md)

## Rebuild the browser edition

From the studio directory with Python 3.12 and Node 20+ run these commands.

~~~sh
python build.py --public
node tests/public.cjs
node tests/product.cjs
node tests/growth.cjs
~~~

The build creates Studio_Public.html using only the standard library. Published queues are cumulative counts at one-percent capacity increments. The public edition omits the individual Olist records and exports a capacity summary. The API, row inspector and complete Python checks below require the full local build.

## Reproduce the analysis

The HTML and service run on saved results. Full source inputs are not bundled. The acquisition script requires network access to GitHub and uses upstream default branches. Inspect source terms in docs/SOURCES.md before using third-party data beyond personal study. Commands below create a local raw directory. To use a local copy instead, put the files described in docs/SOURCES.md under raw. Scripts replace reports, so preserve the supplied results if comparing runs.

~~~sh
python -m pip install -r research.txt
python src/acquire.py all
python src/train.py raw
python src/energy.py raw
python src/lab.py raw
python src/aggregate.py
python build.py
python build.py --public
~~~

Use olist, energy or rag instead of all to download just one group. The original runs used the GitHub connector to read the same source files. The convenience downloader has not been run against the network here. It skips existing files and checks dimensions on downloaded inputs. In PowerShell, setting $env:OMP_NUM_THREADS = '2' and $env:OPENBLAS_NUM_THREADS = '1' before training reproduces the thread limits. The report verification tests expect this snapshot and will flag drift if the inputs change.

## Where to look

- web contains the shared design, navigation and per-project behaviour. The original Meterdesk and Cartscope calculation modules are included alongside new interfaces and analytics.
- sql/delivery.sql joins four tables. sql/ga4.sql takes a GA4 export to the five-column funnel template. Edit project, dataset and date range before running it. BigQuery execution and billing are outside this package.
- src/train.py exports model parameters, anonymous row numbers via CSV order, a 40-case API check and monthly diagnostics. src/retention.py creates the repeat-purchase report.
- src/energy.py trains the pooled forecaster. reports/energy_holdout.csv contains each hourly comparison. The forecaster is rerun from source. Its evaluation is precomputed in the UI.
- src/lab.py generates retrieval ranks, without embedding raw reference answers in the app.
- docs contains research protocols, validation and source notes. examples includes import templates and blank pilot logs.

## Deployment boundary

This is a review build. Before publishing, check data redistribution rights, clear sample user history, add authentication, access controls and server-side persistence for shared deployments, and rerun tests on the target browser. The supplied API is for localhost. 


### Public-only container (review build)

The Dockerfile assembles **Studio_Public.html** with `python build.py --public`, verifies the embedded aggregate-only payload, and copies only the generated HTML as `/site/index.html` into the final non-root image. The build context and COPY instructions allowlist exact inputs: neither the full private HTML, holdout CSV, API, research outputs, source directories outside those inputs, nor raw data enter the final image. This is a static preview, not the private local scoring API.

Optional local container commands from `studio/`:

~~~sh
docker build -t studio-public .
docker run --rm -p 127.0.0.1:8000:8000 studio-public
~~~

Open `http://127.0.0.1:8000/`. This binds the host port to loopback only; no credentials or production services are configured. The private API remains a separate local workflow below. Do not publish the full local HTML or API without the data-rights, privacy and access-control review described above. A container image build requires a Docker-capable environment; source assembly and browser checks do not themselves establish that an image has been built or deployed.

## Local tests and API

After training on source data, run the full set of checks from this folder.

~~~sh
python -m unittest discover -s tests -v
node tests/studio.cjs
node tests/analytics.cjs
python -m uvicorn api:app --host 127.0.0.1 --port 8000
~~~

Visit http://127.0.0.1:8000/docs. Try POST /score with [an example basket](examples/scoring.json). POST /rank accepts up to 250 baskets. The ranking is a research example with no production SLA. Changes to the local board and ledger are browser-only.

## Actual browser QA (30 December 2026)

The aggregate-only edition was exercised in a real Chromium 158 rendering engine offline at 1440×1000 and 390×844. Every 19-subview route, six method dialogs, visible active mobile navigation, legal retrieval filter and capacity-summary download passed. The private local version was separately tested for the full workflow checklist, imports, local storage and exports. The fixed domain handler no longer attempts to set `Document.domain`; keyboard navigation and dialog naming were corrected. The full final cross-interface run had 26 passing grouped checks, no uncaught page errors and no external requests. This is not a deployed-production or accessibility-certification result.

Optional reproduction after `python build.py --public`: install Playwright separately, then `python tests/browser_public.py` with a trusted Chromium (set `CHROMIUM_PATH` when using an existing browser). No private row data has been added to the public build.

Research and data boundary: the published Studio is aggregate-only. The Olist-derived study is intended for noncommercial educational analysis under the source's stated CC BY-NC-SA 4.0 terms; confirm applicable attribution and share-alike obligations before expanded sharing. Do not commercialize this dataset-derived demo or publish private rows. The historical energy study covers 40 meter series, not independently established distinct physical buildings.
