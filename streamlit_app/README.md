# TokWatt — interactive dashboard

A seven-section Streamlit app that turns the **TokWatt v0.1.0** AI-inference
energy database into a live, explorable argument: from a single chat answer to
a developer-day of coding agents, and from one task to the electricity grid.

Every chart is recomputed at read time from the released CSVs, so the dashboard
cannot drift from the notebook or the paper. Nothing is a screenshot.

## Run it

```bash
# from the project root
python3 -m pip install -r streamlit_app/requirements.txt
cd streamlit_app
streamlit run app.py
```

The app opens on <http://localhost:8501>.

The data loader finds the CSVs automatically at `../repo/data`, `../data`, or
`streamlit_app/data`. To point it somewhere else:

```bash
TOKWATT_DATA=/path/to/csvs streamlit run app.py
```

## Sections

| # | Section | Question it answers | What is interactive |
|---|---------|--------------------|---------------------|
| 01 | **Overview · the ladder** | How far apart are published estimates for the same task? | Task-family filter, reported-range toggle, log/linear axis |
| 02 | **Evidence base** | Who says what, how was it measured, and what boundary does it cover? | Source and method filters, reference-set toggle, row explorer with CSV download |
| 03 | **Drivers** | What moves energy *inside* one task: model size, reasoning, tokens? | Task-family filter, token scatter |
| 04 | **Carbon & equivalents** | How much does the grid change the footprint of the same compute? | Task and country selection, everyday-unit selector |
| 05 | **Scale to the grid** | What happens at one billion people? | Preset profiles and a live per-person usage builder |
| 06 | **Robustness & integrity** | Do the harmonization parameters change the conclusions? | Live F and PUE sliders, reset, QA table |
| 07 | **Methods gallery** | Which chart type fits which variable pair? | None by design — a live visual-grammar reference |

Section 07 collects the chart types used across this project: histogram,
one-dimensional strip, 2D density contours, count and correlation heatmaps,
grouped box-and-strip, treemap, bubble chart (on the Evidence page), scatterplot
matrix, normalized parallel coordinates and a 3D scatter. It has no controls so
the narrative pages stay simple; every figure still recomputes from the CSVs.
Colour choices follow the design rules: sequential for ordered values,
diverging for correlations, logged axes labelled, and no pure red/green pair.

## How the numbers are produced

- **Reference value per task** — median of that task's reference set after
  boundary harmonization, re-derived from `estimates.csv` on every run. The app
  never treats `task_defaults.csv` as ground truth; it checks that it can
  reproduce it (maximum deviation is shown on the Robustness page).
- **Harmonization** — `measured_gpu_x2_heuristic` rows stay at ×1.0;
  accelerator-only rows are scaled by **F** (default 1.72); server-level rows
  without facility overhead are scaled by **PUE** (default 1.13).
- **Scale-up** — `P[GW] = Wh per person per day / 24 × N / 1e9`,
  `TWh/yr = 0.365 × Wh`. One billion people is the default population.
- **Carbon** — `gCO₂e = Wh / 1000 × grid intensity` (g/kWh). This is a derived
  estimate using annual average life-cycle intensity, not a reported
  measurement. It ignores time of day, PPAs and marginal emissions.
- **Equivalents** — reference values from `equivalents.csv` (EPA/EIA/physics
  assumptions), used only as illustrations.

## Layout

```
streamlit_app/
├── app.py                 # entry point: page config, top bar, navigation
├── requirements.txt
├── .streamlit/config.toml # light theme with dark navigation
└── tokwatt/
    ├── data.py            # CSV loading, harmonization, scaling, carbon
    ├── theme.py           # global stylesheet and visual language
    ├── ui.py              # palette, chart builders, shared layout helpers
    └── pages/
        ├── overview.py
        ├── evidence.py
        ├── drivers.py
        ├── carbon.py
        ├── scale.py
        ├── robustness.py
        └── methods.py
```

Navigation uses `st.sidebar.radio` rather than `st.navigation`, so the app can
be driven programmatically by `streamlit.testing.v1.AppTest` (this is how the
pages are smoke-tested). The selected section is mirrored into the `page` query
parameter, so `?page=carbon` deep-links to a section.

## Data

TokWatt v0.1.0 · 134 estimates · 13 contributing sources · 20 tasks
(2023–2026). Canonical files live in `../repo/data/`:

`estimates.csv`, `task_defaults.csv`, `tasks.csv`, `sources.csv`,
`grid_carbon.csv`, `macro.csv`, `equivalents.csv`, `token_factors.csv`,
`parameters.csv`, `boundary_components.csv`.

Grid carbon is life-cycle intensity from Our World in Data / Ember.

## Deploy

Streamlit Community Cloud:

1. Push the project so that `streamlit_app/` and `repo/data/` are both in the
   repository.
2. Create an app with entry point `streamlit_app/app.py`.
3. No secrets are required.

If the CSVs must live outside the repo, set `TOKWATT_DATA` in the app's
secrets/environment to the folder that contains `estimates.csv`.

## Related deliverables

- `../TokWatt_Lab.ipynb` — the public Kaggle notebook (Plotly only) covering
  the same analysis in narrative form.
- `../looker/` — a Looker Studio data package and build guide, kept as an
  alternative presentation layer.

## Citation

Bahi, A. (2026). *TokWatt: a curated database of AI inference energy
estimates.* arXiv:2610.39846. Data and code: CC BY 4.0.
