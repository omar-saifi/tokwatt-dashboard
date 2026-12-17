# Publishing the TokWatt lab notebook on Kaggle

The notebook is finished and verified: `TokWatt_Lab.ipynb` (61 cells, 28 figures,
3 interactive Plotly dashboards, 0 execution errors, all integrity checks passing).
Section 8 adds a compact visual-methods gallery without changing the analysis.

This guide gets it onto the dataset page as a public English notebook.

---

## 1. Before you publish

These are the brief's account requirements. They cannot be automated.

- [ ] Kaggle account uses your **real first name and last name**.
- [ ] Account is **verified** (phone verification in *Settings → Account*).
- [ ] You are signed in as that account.

---

## 2. Recommended public metadata

**Title** (specific, not generic):

```
From a Chat Answer to a Coding Agent: Decoding the 100x Spread in AI Inference Energy
```

**Subtitle** (optional, if the UI asks):

```
A boundary-aware visual analysis of 134 published estimates across 20 AI tasks
```

**Description / first markdown cell** already contains the abstract, data citation
and paper DOI. Keep it.

**Tags:** `artificial intelligence`, `energy`, `data visualization`, `climate`,
`environment`, `sustainability`, `plotly`, `data analysis`.

**Settings:**

| Setting | Value | Why |
|---|---|---|
| Visibility | **Public** | Required by the brief |
| Accelerator | **None / CPU** | The notebook is pure pandas + Plotly |
| Internet | **Off** | Everything is in the attached dataset |
| Persistence | *Files only* (optional) | Nothing is written |
| Language | Python | — |

---

## 3. Publish through the Kaggle UI (recommended)

1. Open the dataset:
   <https://www.kaggle.com/datasets/abderaoufbahi/tokwatt-ai-inference-energy-database>
2. Click **Code → New Notebook**. This attaches the dataset automatically.
3. Delete the starter cell.
4. **File → Import Notebook → Upload** `TokWatt_Lab.ipynb`.
5. Confirm the dataset appears under **Input** as
   `tokwatt-ai-inference-energy-database`.
6. **Run all** (≈ 1–2 minutes). Check that every figure renders and the last cell
   finishes without error.
7. Top-right **Save Version → Save & Run All (Commit)**. Wait for *Successful*.
8. Open the saved version → **Edit** → set **Visibility = Public** → **Save**.
9. On the dataset page, open the **Code** tab and confirm the notebook is listed.

> If the notebook cannot find the CSVs, set the environment variable
> `TOKWATT_DATA` to the folder that contains `estimates.csv`, or rely on the
> built-in recursive fallback that searches `/kaggle/input`.

---

## 4. Publish through the Kaggle CLI (alternative)

Install and authenticate once:

```bash
pip install kaggle
mkdir -p ~/.kaggle
# put your kaggle.json from Account → Create New API Token here
mv ~/Downloads/kaggle.json ~/.kaggle/kaggle.json
chmod 600 ~/.kaggle/kaggle.json
```

Edit `kernel-metadata.json` in this folder and replace
`YOUR_KAGGLE_USERNAME` with your username. Then:

```bash
cd /home/saifiomarelkhatab/Documents/TokWatt
kaggle kernels push -p .
```

The notebook is public because `"is_private": false`. Check status with:

```bash
kaggle kernels status YOUR_KAGGLE_USERNAME/tokwatt-ai-inference-energy
```

To update after an edit:

```bash
kaggle kernels push -p .          # new version
kaggle kernels output YOUR_KAGGLE_USERNAME/tokwatt-ai-inference-energy -p ./out
```

---

## 5. Post-publish checklist

- [ ] Notebook title matches the recommended specific title.
- [ ] Visibility is **Public**.
- [ ] Dataset is attached (visible under *Input*).
- [ ] "Run All" completes with no errors.
- [ ] All 28 figures render (no blank Plotly frames).
- [ ] The three dropdown dashboards respond.
- [ ] The notebook appears on the dataset's **Code** tab.
- [ ] Citation and DOI are present in the final cells.
- [ ] You can open the notebook in a private/incognito window.

---

## 6. What the notebook contains

| Section | Figures | Main insight |
|---|---:|---|
| 0. Integrity checks | — | Data reproduces `task_defaults.csv` independently |
| 1. Evidence base | 3 | 68% of rows come from one study; 13/20 tasks are single-source |
| 2. Measurement boundary | 3 | Only 7 estimates from 2 sources cover all four operational components |
| 3. Energy ladder | 2 | Six orders of magnitude; chat → agent = ~440× |
| 4. Drivers | 5 | Model tier 4–6×; reasoning 2–3× at matched prompt; tokens R² ≈ 0.36 |
| 5. Carbon & equivalents | 3 | Same task up to ~19× more CO₂e on a high-carbon grid |
| 6. Grid scale-up | 3 | Default day 176 Wh → 7.3 GW / 64 TWh/yr per 1e9 people |
| 6.2 Sensitivity | 1 | F moves no reference value; PUE moves at most ~12% |
| 7. Interactive dashboard | 3 | Ladder filter, profile explorer, carbon explorer |
| 8. Visual methods | 7 | Histogram, strip, density, heatmaps, box/strip, treemap, SPLOM, parallel coordinates, 3D |
| 9–11. Conclusions, limits, citation | — | 10 findings, 8 limitations, full references |
