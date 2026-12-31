# Architecture portfolio

The six HTML pages live in `web/architecture`. Open `index.html` in a browser or serve the complete `web` directory. The pages use local CSS, JavaScript, WebP renderings and inline SVG. The models and drawings are newly generated interpretations of the briefs. They are unsuitable for fabrication or engineering decisions.

## Rebuild

Run these commands from the release directory. Python 3.12 and Blender 4.3.2 were used for the build. The first two steps are optional when the packaged renderings and aggregate profiles are present.

```sh
SAMPLES=22 blender -b --factory-startup -t 4 -P studies/architecture/scenes.py -- forest urban school
SAMPLES=15 RES=1280 blender -b --factory-startup -t 3 -P studies/architecture/scenes.py -- concourse
SAMPLES=12 blender -b --factory-startup -t 4 -P studies/architecture/scenes.py -- steel
python studies/architecture/build.py
CHROME=/absolute/path/to/chromium python studies/architecture/check_site.py
```

The page builder uses only the standard library. The browser test requires the Python Playwright package and a Chromium executable. The six pages are checked at four viewport widths, including keyboard focus, the render lightbox, model controls, schedule selection and hour changes.

## Input boundaries

The academic CV and design records establish the project descriptions. No original drawings, registration correspondence, certificates, competition precedent images, names of collaborators or identifying sensor records are included. The renderings and vector diagrams present new studies, distinct from the submissions. The screen perforations, support connections and programme layout are schematic. The forest scenes use open frames to represent transparent glazing.

The Urban Continuum CV gives a development scale of 583,000 m² and FAR 2.75. An extracted design-sheet passage quotes a much larger site boundary. The documents do not reconcile those definitions. The calculator's initial 212,000 m² is an illustrative area inferred from 583,000 ÷ 2.75, assuming the former is counted floor area. It cannot establish a surveyed plot area, regulatory compliance or an approved electrical demand.

## Occupancy analysis

The new model uses two privately held coursework workbooks, IAQ SORTED.xlsx and ENERGY SORTED.xlsx. The deliverable contains only time-of-day profiles, fitted centres, agreement statistics and the analysis program. To replicate the measured results, use a private local copy of the corresponding workbooks. The spreadsheet column order is defined in `occupancy.py`. A seeded example tests the code independently and produces different results.

```sh
python -m pip install numpy==2.3.5 pandas==2.2.3 scikit-learn==1.8.0 openpyxl==3.1.5 threadpoolctl
python studies/architecture/occupancy.py --example --output demo.json
python studies/architecture/occupancy.py --iaq "IAQ SORTED.xlsx" --energy "ENERGY SORTED.xlsx" --output rerun.json
```

Only complete hours from 12 May through 21 November 2023 remain. Exact quarter-hour ticks are averaged when repeated and any hour missing even one required input tick is discarded. Before May, the computer circuit had no usable readings. The remaining 4,604 hours contain no imputed values. All power series represent mean kW.

Two full-covariance, three-component Gaussian mixtures use temperature and CO₂, with and without relative humidity. Standardisation and model fitting use 2,660 pre-September hours only. Components are ranked by mean CO₂. The 1,944 later hours give 10.5% disagreement between most-likely ranks and an adjusted Rand index of 0.642. This is an ablation study of model sensitivity. There is no headcount series to assess accuracy. The first two centres are close in CO₂ and ordering them is sensitive to small changes.

The charts average the posterior of the highest-CO₂ component across all retained hours for each weekday or weekend hour. They do not show the fraction of the room occupied. The underlying CO₂ baseline deserves a calibration check. Neither a causal relationship nor energy savings can be inferred. Any scheduling change should be assessed with facility staff against bookings, actual room use, comfort, outdoor conditions and applicable ventilation requirements.
