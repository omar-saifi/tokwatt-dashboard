# TokWatt — 4th-year data-visualization deliverable

Two presentations of the same database, both built from the released
**TokWatt v0.1.0** CSVs:

1. **`TokWatt_Lab.ipynb`** — public Kaggle notebook, Plotly only, 61 cells,
   28 figures and 3 interactive dashboards. Narrative analysis with integrity
   checks, plus Section 8, a compact visual-methods gallery.
2. **`streamlit_app/`** — seven-section interactive dashboard. Every chart is
   recomputed at read time; filters, a usage-profile builder, F/PUE sliders,
   and a new **Methods gallery** re-run the analysis live.

## Run the dashboard

```bash
python3 -m pip install -r streamlit_app/requirements.txt
cd streamlit_app
streamlit run app.py
```

See [`streamlit_app/README.md`](streamlit_app/README.md) for architecture,
method notes and deployment.

## Publish the notebook

Follow [`KAGGLE_PUBLISH.md`](KAGGLE_PUBLISH.md). The notebook is attached to
the TokWatt dataset and ready to upload; publishing itself requires a verified
Kaggle account (no credentials are stored in this folder).

## Repository map

| Path | Contents |
|------|----------|
| `TokWatt_Lab.ipynb` | Kaggle notebook (English, Plotly, executed) |
| `streamlit_app/` | Streamlit dashboard (entry point `app.py`) |
| `repo/data/` | Canonical 10 CSVs used by both deliverables |
| `looker/` | Looker Studio data package + build guide (alternative) |
| `KAGGLE_PUBLISH.md`, `kernel-metadata.json` | Kaggle publishing package |
| `LAB_PLAN.md` | Plan, paper summary, chart specifications |
| `2610.39846v1.pdf`, `TokWatt_lab_project_4th_year.pdf` | Paper and lab brief |

## Headline results

- 134 estimates, 13 contributing sources, 20 tasks, six orders of magnitude.
- Short chat answer **0.34 Wh**; one developer-day of coding agents **2,150 Wh**
  (~6,300×).
- All short-chat rows span **103×**, but the 7-row reference set collapses to
  **4.0×** and five production estimates agree to **1.8×**.
- Only **7 estimates from 2 sources** cover all four operational boundary
  components; embodied hardware is absent from every per-task value.
- The same chat answer emits **~19×** more on the Indian grid than on the
  Swedish grid.

## Visual methods

The chart types are used as a checklist, not as extra complexity. The notebook's
Section 8 and the dashboard's **Methods gallery** add one-variable histograms and strip
plots; two-variable scatter/density, source × family heatmaps, grouped box-and-strip
distributions and a correlation matrix; and multidimensional treemaps, bubble charts,
scatterplot matrices, normalized parallel coordinates and a 3D scatter. Bar, pie, line,
stacked-bar and choropleth examples remain in the original story pages. PCA/t-SNE are
deliberately omitted — there are only four usable numeric fields per estimate.

## Citation

Bahi, A. (2026). *TokWatt: a curated database of AI inference energy
estimates.* arXiv:2610.39846. CC BY 4.0.
