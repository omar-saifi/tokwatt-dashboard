# TokWatt on Looker Studio — complete build guide

This folder turns the TokWatt database into a **Looker Studio (formerly Data Studio)**
report with the same argument as the Kaggle notebook: *the 100× spread in AI
inference energy is mostly a boundary and unit-of-work story.*

Everything is pre-joined and pre-aggregated. **You do not need blends, SQL, or a
database.** Each CSV is a small, flat table that becomes one data source.

> **What I can and cannot do:** I cannot sign into your Google account, so the
> report itself must be created in the Looker Studio UI. This guide is written so
> that every click is specified. Budget **45–75 minutes** for the full report, or
> **20 minutes** for the fast path at the end.

---

## 0. What you get

```
looker/
├── prepare_looker_data.py          # regenerates every table from repo/data
├── TokWatt_Looker_Data.xlsx        # all tables, one sheet each
├── LOOKER_BUILD_GUIDE.md           # this file
├── CALCULATED_FIELDS.md            # copy-paste formulas
└── data/
    ├── ls_kpis.csv                 # 1 row — scorecards
    ├── ls_ladder.csv               # 19 tasks — energy ladder
    ├── ls_spread.csv               # 3 scopes — 103× / 4.0× / 1.8×
    ├── ls_estimates.csv            # 134 estimates — evidence, drivers, tokens
    ├── ls_chat_harmonization.csv   # 33 rows — before/after boundary
    ├── ls_boundary.csv             # 5 components × 5 states — completeness
    ├── ls_prompt_reasoning.csv     # 3 prompt sizes — reasoning premium
    ├── ls_token_factors.csv        # 6 factors — Wh per million tokens
    ├── ls_carbon_focus.csv         # 4 tasks × 7 grids — carbon bars/heatmap
    ├── ls_carbon_geo.csv           # 4 tasks × 212 countries — filled map
    ├── ls_equivalents.csv          # 8 tasks × 4 equivalents
    ├── ls_macro_curated.csv        # 12 rows — grid-scale trajectories
    ├── ls_profiles.csv             # 6 profiles × tasks — daily-use stack
    ├── ls_profiles_total.csv       # 6 rows — profile scorecards
    ├── ls_sensitivity.csv          # 19 tasks × 5 scenarios
    ├── ls_qa.csv                   # 10 integrity checks
    └── ls_macro.csv / ls_sources.csv / ls_method.csv / ls_coverage.csv
                                      # backups used by the notebook logic
```

Regenerate at any time:

```bash
python3 looker/prepare_looker_data.py
```

The script reads `repo/data/` (or the project root), writes `looker/data/`, and
rebuilds the Excel workbook. The largest table is 848 rows, far below any Looker
limit.

---

## 1. Before you start

- A Google account (the free Looker Studio tier is enough).
- The `looker/data/` folder, or the Excel workbook.
- Decide **how the report will be shared**:
  - **File upload** embeds the data in the report. Best for a public, one-off
    report; viewers do not need access to your Drive.
  - **Google Sheets** is easier to refresh, but you must share the sheet
    (Viewer) if the report is public.
  - **BigQuery** is the cleanest for a live report, but needs a GCP project.

This guide uses **File upload** by default and notes the Sheets alternative.

---

## 2. Load the data

### Option A — CSV upload (recommended)

For each table you need (15 of them, listed in §2.1):

1. Go to <https://lookerstudio.google.com> → **Create** → **Report**.
2. In the *Add data to report* panel choose **File upload**.
3. Drag the CSV in, name the data source exactly as the file (e.g. `ls_ladder`),
   click **Add**.
4. Repeat with **Add data** for each new table.

> **Important:** the File upload connector appends files that share a schema. Do
> **not** upload several different CSVs into one dataset. Create a **separate
> data source per CSV**.

### Option B — Google Sheets

1. Upload `TokWatt_Looker_Data.xlsx` to Google Drive.
2. Open it with Google Sheets (File → Save as Google Sheets).
3. In Looker Studio choose **Google Sheets** → pick the workbook → pick the tab.
4. Repeat for each tab.
5. Share the sheet as **Anyone with the link → Viewer** if the report is public.

### Option C — BigQuery (optional)

```bash
bq mk --dataset YOUR_PROJECT:tokwatt
for f in looker/data/ls_*.csv; do
  bq load --autodetect --skip_leading_rows=1 \
    YOUR_PROJECT:tokwatt.$(basename "$f" .csv) "$f"
done
```

Then add one BigQuery data source per table. See §9 for the live-refresh note.

### 2.1 The 15 data sources actually used

| Data source | Rows | Used on |
|---|---:|---|
| `ls_kpis` | 1 | Scorecards (page 1) |
| `ls_ladder` | 19 | Energy ladder, range table (page 1) |
| `ls_spread` | 3 | Spread decomposition (page 1) |
| `ls_estimates` | 134 | Sources, method, coverage, model tier, tokens (pages 1 & 3) |
| `ls_chat_harmonization` | 33 | Before/after boundary (page 2) |
| `ls_boundary` | 25 | Boundary completeness (page 2) |
| `ls_prompt_reasoning` | 3 | Prompt/reasoning line (page 3) |
| `ls_token_factors` | 6 | Wh per million tokens (page 3) |
| `ls_carbon_focus` | 28 | Carbon bars/heatmap (page 4) |
| `ls_carbon_geo` | 848 | Filled country map (page 4) |
| `ls_equivalents` | 32 | Everyday equivalents (page 4) |
| `ls_macro_curated` | 12 | Grid-scale charts (page 5) |
| `ls_profiles` | 16 | Daily-use stack (page 5) |
| `ls_sensitivity` | 95 | Sensitivity heatmap (page 6) |
| `ls_qa` | 10 | Integrity table (page 6) |

The remaining CSVs (`ls_macro`, `ls_sources`, `ls_method`, `ls_coverage`,
`ls_profiles_total`, `ls_data_dictionary`) are optional backups.

---

## 3. Field setup (do this once per source)

Looker Studio usually guesses types correctly, but check these:

| Field | Where | Type | Role / aggregation |
|---|---|---|---|
| `iso_code` | `ls_carbon_geo` | Text | **Geo → Country** (ISO-3 works) |
| `year_num` | `ls_macro_curated` | Number | Dimension (not Date) |
| `task_label`, `source_name`, `family`, `method_label`, `scenario`, `profile`, `country`, `equivalent`, `component_label` | all | Text | Dimension |
| `central_wh`, `low_wh`, `high_wh`, `energy_harmonized_wh`, `energy_published_wh`, `gco2e`, `value`, `wh_per_million_tokens`, `change_pct` | all | Number | Metric, **AVG** unless noted |
| `n_estimates`, `count`, `n_rows`, `share_pct` | aggregate tables | Number | Metric, **SUM** |
| `is_reference`, `is_baseline`, `is_region` | various | Text `Yes`/`No` | Dimension (filter) |
| `log10_*` | various | Number | Metric, AVG (only if a log colour scale is needed) |

**Rule of thumb:** if the table has one row per chart category, use **AVG**. If
the table stores a pre-summed component (profiles, boundary shares), use
**SUM**.

---

## 4. Report theme

**Theme and layout → Theme → Custom:**

| Token | Hex | Use |
|---|---|---|
| Ink | `#1A1A1A` | Titles, body |
| Muted | `#6B6B6B` | Captions, axis labels |
| Grid | `#E5E5E5` | Gridlines, borders |
| Text family | `#2C7FB8` | Chat / text tasks |
| Image family | `#E6A23C` | Image tasks |
| Video family | `#7B3294` | Video tasks |
| Agentic family | `#D7301F` | Agents, coding |
| Classic family | `#1B9E77` | Classic ML |
| Hazard | `#F2C200` | Key callouts |

- Canvas: **1440 × 900**, background `#FFFFFF` (or `#F7F7F5` for a paper feel).
- Font: **Roboto** (body 11–12, chart titles 15–16 bold, page titles 26–30 bold).
- Charts: no 3-D, no shadows, thin gridlines, legend at the bottom or top-right.
- Put the **insight in the chart title**, not just the variable name
  (e.g. *“One agent task is ~440× a short chat answer”*).

---

## 5. Page-by-page build

### Page 1 — Overview: the energy ladder

**Header text box:**  
*“From a chat answer to a coding agent — decoding the 100× spread in AI inference energy.”*  
Subtitle: *“134 published estimates, 13 sources, 20 tasks, 2023–2026.”*

**Scorecards (row of four, data source `ls_kpis`):**

| Scorecard | Metric | Format |
|---|---|---|
| Published estimates | `n_estimates` (MAX) | `134` |
| Contributing sources | `n_sources` (MAX) | `13` |
| Tasks covered | `n_tasks` (MAX) | `20` |
| Orders of magnitude | `orders_of_magnitude` (MAX) | `6.0` |

**Chart 1 — The energy ladder**  
- Data: `ls_ladder`
- Type: **Bar chart** (horizontal)
- Dimension: `task_label`
- Metric: `central_wh` (AVG)
- Sort: `central_wh` **ascending**
- Style:
  - **X-axis → Scale → Logarithmic** (this is the value axis for a horizontal bar)
  - X-axis title: *“Energy per task (Wh, log scale)”*
  - Data labels: on, 3 significant digits, suffix ` Wh`
  - Colour: by `family` using the palette in §4
  - Gridlines: light
- Expected: 19 bars from `Text classification` (0.0023 Wh) to
  `One developer-day of coding agents` (2,150 Wh).

> **Looker note:** log scale is only available when *Series positioning* is
> **Grouped** or **Overlay**. A single metric is fine. If Looker refuses the log
> axis, switch the metric to `log10_central` and retitle the axis
> *“log₁₀(Wh)”*.

**Chart 2 — The 100× spread, decomposed**  
- Data: `ls_spread`
- Type: **Bar chart** (horizontal)
- Dimension: `scope`
- Metric: `spread_x` (AVG)
- Sort: `spread_x` descending
- Style: linear X-axis, data labels (`103×`, `4.0×`, `1.8×`), X title
  *“Spread within the same task (max ÷ min)”*
- Insight title: *“Comparable estimates agree to 4×; the raw set spans 100×.”*

**Chart 3 — Reference values table**  
- Data: `ls_ladder`
- Type: **Table**
- Dimensions: `task_label`, `central_display`, `range_display`, `x_short_chat`,
  `high_low_ratio`, `n_estimates`, `n_sources`
- Sort: `central_wh` ascending
- Style: hide row numbers; right-align numbers; add a light heatmap on
  `x_short_chat`

**Control:** Drop-down list on `family` from `ls_ladder` → **Apply to → All
charts on this page**. Label it *“Task family”*.

---

### Page 2 — The measurement boundary

**Intro text box:** explain the five boundary components and the harmonization
target (accelerators + host + facility overhead), with the ×1.72 and ×1.13
factors.

**Chart 4 — Boundary completeness**  
- Data: `ls_boundary`
- Type: **100% stacked bar** (horizontal)
- Dimension: `component_label`
- Breakdown: `state`
- Metric: `share_pct` (**SUM**)
- Sort: `component_order` ascending (or keep the numeric prefix)
- Style: state colours — `yes` `#1B9E77`, `approx` `#66C2A5`, `partial` `#F6C141`,
  `no` `#D7301F`, `unknown` `#BDBDBD`
- Insight title: *“Idle capacity is counted in 1 estimate; embodied hardware in 0.”*

**Chart 5 — Before / after harmonization**  
- Data: `ls_chat_harmonization`
- Type: **Bar chart** (horizontal, grouped)
- Dimension: `row_label`
- Metrics: `energy_published_wh` (AVG) and `energy_harmonized_wh` (AVG)
- Sort: `energy_harmonized_wh` ascending
- Style:
  - **X-axis → Logarithmic**
  - Series positioning: **Grouped** (required for log)
  - Colours: published `#BDBDBD`, harmonized `#2C7FB8`
  - Data labels: off (33 bars × 2 series is dense); tooltips on
- Insight title: *“Published values span 92×; harmonized values span 103× —
  the multiplier moves four rows, it does not explain the spread.”*

**Chart 6 — Three scopes of short-chat evidence**  
- Data: `ls_kpis`
- Type: three **Scorecards** side by side
- Metrics: `chat_spread_x` (103×), `reference_spread_x` (4.0×),
  `production5_spread_x` (1.8×)
- Captions: *“All 33 rows”*, *“7-row reference set”*, *“5 production estimates”*

**Chart 7 — Harmonization detail table**  
- Data: `ls_chat_harmonization`
- Type: **Table**
- Dimensions: `row_label`, `source_name`, `model`, `method_label`, `scaled`
- Metrics: `energy_published_wh`, `harmonization_factor`, `energy_harmonized_wh`
- Sort: `energy_harmonized_wh` ascending

---

### Page 3 — What drives energy within a task

**Chart 8 — How the values were produced**  
- Data: `ls_estimates`
- Type: **Bar chart**
- Dimension: `method_label`
- Metric: `COUNT(estimate_id)` (rename *“Estimates”*)
- Sort: count descending
- Insight title: *“The evidence is mostly modelled (98 of 134 rows), not measured.”*

**Chart 9 — Model tier: same task, three sizes**  
- Data: `ls_estimates`
- Type: **Column chart** (grouped)
- Dimension: `task_label`
- Breakdown: `model`
- Metric: `energy_harmonized_wh` (AVG)
- Sort: metric ascending (gives short → medium → long)
- Filter (chart-level): `source_name` = `Jegham et al. 2025` **and**
  `model` contains `GPT-4.1`
- Style: **Y-axis → Logarithmic**, data labels on
- Insight title: *“The same task costs 4–6× more at full size than at nano.”*

**Chart 10 — Prompt length and reasoning**  
- Data: `ls_prompt_reasoning`
- Type: **Line chart**
- Dimension: `prompt_label` (already ordered `1 short`, `2 medium`, `3 long`)
- Metrics: `standard_wh` (AVG), `reasoning_wh` (AVG)
- Style: **Y-axis → Logarithmic**, markers on, straight lines
- Insight title: *“Reasoning adds 2–3× at a matched prompt size.”*

**Chart 11 — Tokens versus energy**  
- Data: `ls_estimates`
- Type: **Scatter chart**
- Dimension: `estimate_id` (one point per estimate)
- X: `tokens_total` (AVG)
- Y: `energy_harmonized_wh` (AVG)
- Colour: `family`
- Filter (chart-level): `tokens_total` > 0
- Style: **both axes Logarithmic**, point opacity 70%
- Insight title: *“Tokens explain part of it (log–log R² ≈ 0.36, slope ≈ 0.6).”*
- Looker has no scatter trend line, so state the fit in the title/caption.

**Chart 12 — Energy per million tokens**  
- Data: `ls_token_factors`
- Type: **Bar chart** (horizontal)
- Dimension: `label`
- Metric: `wh_per_million_tokens` (AVG)
- Colour: `token_type`
- Sort: metric ascending
- Style: **X-axis → Logarithmic**, data labels
- Insight title: *“Output tokens cost ~5× fresh input; cache reads are assumed.”*

**Controls:** Drop-downs on `family`, `source_name` and `method_label` from
`ls_estimates`, applied to the charts that use `ls_estimates`.

---

### Page 4 — Carbon and everyday equivalents

**Chart 13 — Carbon intensity of the grid (map)**  
- Data: `ls_carbon_geo`
- Type: **Geo chart** (or Google Maps → Filled map)
- Dimension: `iso_code` — **Geo role = Country**
- Metric: `gco2e` (AVG)
- Style: colour scale `RdYlGn` reversed (green = low, red = high),
  zoom = World
- Chart-level filter: `task_label` = `Short chat answer` (or expose a control)
- Insight title: *“The same task emits ~19× more on the Indian grid than on the Swedish grid.”*

> **Looker note:** if the map is blank, open the data source, select `iso_code`,
> and set **Type → Geo → Country**. ISO-3 codes are accepted.

**Chart 14 — Carbon by grid and task**  
- Data: `ls_carbon_focus`
- Type: **Column chart** (grouped)
- Dimension: `country`
- Breakdown: `task_label`
- Metric: `gco2e` (AVG)
- Sort: `focus_order` ascending
- Style: **Y-axis → Logarithmic** (chat is 0.01 g, an agent task is 100 g)
- Insight title: *“Grid choice can matter more than the task.”*

**Chart 15 — Carbon heatmap**  
- Data: `ls_carbon_focus`
- Type: **Heatmap**
- Row dimension: `task_label`
- Column dimension: `country`
- Metric: `gco2e` (AVG) — or `log10_gco2e` if the colour scale is too skewed
- Style: colour scale min 0, max auto; show values
- Insight title: *“Same task, different grid: up to ~19×.”*

**Chart 16 — Everyday equivalents**  
- Data: `ls_equivalents`
- Type: **Bar chart** (horizontal)
- Dimension: `task_label`
- Metric: `value` (AVG)
- Chart-level filter: `equivalent` = `Smartphone charges`
- Sort: metric ascending
- Style: **X-axis → Logarithmic**, data labels
- Add a **Drop-down list** on `equivalent` (apply to this chart) so viewers can
  switch to LED-hours, litres boiled or e-bike km.
- Insight title: *“One agent task is ~7 smartphone charges; one chat is 1.5% of a charge.”*

**Control:** Drop-down on `task_label` from `ls_carbon_geo` (or
`ls_carbon_focus`) applied to charts 13–15.

---

### Page 5 — From one task to the grid

**Chart 17 — World data-centre electricity**  
- Data: `ls_macro_curated`
- Type: **Line chart**
- Dimension: `year_num`
- Breakdown: `series`
- Metric: `value` (**SUM**)
- Chart-level filter: `series_group` = `World data-centre electricity`
- Style: Y-axis title *“TWh”*, markers on
- Insight title: *“Data-centre demand roughly doubles by 2030 on both IEA and Gartner.”*

**Chart 18 — AI vs conventional servers**  
- Data: `ls_macro_curated`
- Type: **Stacked column chart**
- Dimension: `year_label`
- Breakdown: `series`
- Metric: `value` (**SUM**)
- Chart-level filter: `series_group` = `Server electricity`
- Style: AI `#D7301F`, conventional `#9ECAE1`
- Insight title: *“AI-optimised servers are the growth; conventional demand is flat.”*

**Chart 19 — Daily-use profiles**  
- Data: `ls_profiles`
- Type: **Stacked bar chart** (horizontal)
- Dimension: `profile`
- Breakdown: `task_label`
- Metric: `twh_yr_component` (**SUM**)
- Sort: `profile_order` ascending
- Style: linear X-axis, legend bottom, data labels off (use tooltips)
- Insight title: *“At 1 billion people, agents dominate the total.”*

**Chart 20 — Profile totals (magnitude)**  
- Data: `ls_profiles_total` (or `ls_profiles` with MAX totals)
- Type: **Bar chart** (horizontal)
- Dimension: `profile`
- Metric: `twh_yr_at_1e9` (AVG)
- Sort: metric ascending
- Style: **X-axis → Logarithmic**, data labels
- Insight title: *“From 0.6 TWh/yr (occasional chat) to 550 TWh/yr (agent-heavy).”*

**Scorecards:**  
- *Calculator default:* filter `profile` = `Calculator default`; metrics
  `gw_at_1e9` (7.35 GW) and `twh_yr_at_1e9` (64 TWh/yr).
- *Agent-assisted dev:* filter `profile` = `Agent-assisted dev`; metrics
  `gw_at_1e9` (62.8 GW) and `twh_yr_at_1e9` (550 TWh/yr).

**Control:** Drop-down on `profile` from `ls_profiles`, applied to charts 19–20.

---

### Page 6 — Sensitivity, integrity and conclusions

**Chart 21 — Sensitivity to F and PUE**  
- Data: `ls_sensitivity`
- Type: **Heatmap**
- Row dimension: `task_label`
- Column dimension: `scenario`
- Metric: `change_pct` (AVG)
- Chart-level filter: `is_baseline` = `No`
- Style: diverging colour scale centred on 0 (−15% to +15%)
- Insight title: *“F moves no reference value; PUE moves at most ~12%.”*

**Chart 22 — Integrity checks**  
- Data: `ls_qa`
- Type: **Table**
- Dimension: `check`
- Metric: `value` (MAX)
- Style: hide row numbers, compact

**Text boxes:**
- *Conclusions* — the 10 findings from the notebook (see §8).
- *Limitations* — curated not systematic; boundary excludes idle and embodied;
  agentic evidence is thin; derived carbon is not reported carbon.
- *Citation* — TokWatt v0.1.0 (CC BY 4.0), arXiv:2610.39846, OWID/Ember grid data.

---

## 6. Filters, controls and interactions

| Page | Control | Field | Apply to |
|---|---|---|---|
| 1 | Task family | `family` (ls_ladder) | All charts on page |
| 2 | — | — | — |
| 3 | Family / Source / Method | `family`, `source_name`, `method_label` (ls_estimates) | `ls_estimates` charts |
| 4 | Task | `task_label` (ls_carbon_geo) | carbon charts |
| 4 | Equivalent | `equivalent` (ls_equivalents) | equivalents chart |
| 5 | Profile | `profile` (ls_profiles) | profile charts |
| 6 | Scenario | `scenario` (ls_sensitivity) | sensitivity heatmap |

**Cross-filtering:** *File → Report settings → Cross filtering* (on by default).
Clicking a bar filters the other charts on the page. Keep it on for pages 1, 3,
4 and 5.

**Drill-down:** on the ladder or profile chart, enable *Drill down* and add
`task_label` (ladder) or `task_id` (profiles) as the second level.

**Reset:** Looker Studio has no native “reset all” button. Add a text box:
*“Clear the controls to reset the view.”*

---

## 7. Calculated fields

Most derived columns are already in the CSVs. Add these only if you want them
live in the report:

```
-- Orders of magnitude vs a short chat answer
Wh vs short chat   = energy_harmonized_wh / 0.34
Log10 energy       = LOG10(energy_harmonized_wh)

-- Boundary label
Reference row      = IF(is_reference = 1, "Reference set", "Other evidence")
Boundary complete  = IF(boundary_operational_count = 4, "All four", "Partial")

-- Carbon and grid scale (already precomputed, shown for transparency)
gCO2e              = energy_wh / 1000 * intensity_gco2e_per_kwh
GW at 1e9 people   = wh_day_person / 24
TWh/yr at 1e9      = wh_day_person * 0.365
Share of 2026 DC   = twh_yr_at_1e9 / 565 * 100

-- Range
High/low ratio     = high_wh / low_wh
```

See `CALCULATED_FIELDS.md` for a copy-paste list with the exact field names.

---

## 8. The ten conclusions (for the final text box)

1. **The spread is mostly definitional.** Harmonized short-chat estimates span
   103× (0.032–3.3 Wh); the 7-row reference set spans 4.0×; five independent
   production estimates span 1.8× (0.24–0.42 Wh).
2. **Inference energy spans six orders of magnitude** — from 0.0023 Wh for a
   classic text-classification inference to 2,150 Wh for a developer-day of
   coding agents.
3. **The multipliers are the useful number.** Reasoning ~14×, long-document chat
   ~8.5×, image ~3.6×, video ~360×, one agent task ~440× a short chat answer.
   A short chat is ~150× a classic inference.
4. **Boundary reporting is the weak link.** Only 7 estimates from 2 sources count
   all four operational components; zero per-task estimates include embodied
   hardware; idle capacity is fully counted in one estimate.
5. **The evidence is concentrated.** One study supplies 68% of the rows;
   12 of 19 reference values rest on a single source.
6. **Model size matters within a task.** The same GPT-4.1 task costs 4–6× more at
   full size than at nano.
7. **Carbon is geography.** The same chat answer emits ~19× more on the Indian
   grid than on the Swedish grid (~13× China vs France).
8. **Chat is small; agents and video are not.** One billion chat messages/day
   ≈ 14 MW. The calculator's default day ≈ 7.3 GW / 64 TWh/yr at one billion
   people (11% of 2026 data-centre demand); heavy agent use ≈ 63 GW / 550 TWh/yr.
9. **Harmonization parameters are not the uncertainty.** Changing F moves no
   reference value; PUE moves at most ~12%. Source disagreement spans 6–220×.
10. **Efficiency is a moving target.** Google reports a 33× reduction in median
    text-prompt energy in one year. State the efficiency assumption.

---

## 9. Looker Studio limitations and workarounds

| Limitation | Workaround used here |
|---|---|
| No error bars / range whiskers | Bar for the central value + table with `low_wh` and `high_wh`; the range is also a column in the ladder table |
| No dumbbell chart | Grouped horizontal bar for before/after harmonization |
| Log scale unavailable on stacked bars | Use 100% stacked for shares, or linear for absolute totals |
| Heatmap colour scale is linear | Use the `log10_*` metric when values span orders of magnitude |
| No scatter trend line | State the fit (R², slope) in the title; the fit is computed in the notebook |
| Blends limited to 5 sources and aggregate before join | Everything is pre-joined; **no blends are required** |
| File-upload datasets are not shareable | The data source (and report) is shareable; the dataset itself stays private |
| File upload: 100 MB per dataset | Largest table is 848 rows (< 1 MB) |
| Extract: 750,000 rows / 100 MB | Not relevant at this size |
| Google Sheets freshness 15 min | Use **File upload** for a static public report |
| `LOG(X)` base varies by connector | Use `LOG10(X)` for base-10 |
| Geo field must be typed | Set `iso_code` → Geo → Country (ISO-3 accepted) |

---

## 10. Publish and share

1. **View** the report, then **Share → Manage access**.
2. Set **Anyone with the link → Viewer** (public).
3. Copy the report link.
4. To embed on a website:
   **Share → Embed report → copy the iframe**, width 1440, height 900.
5. Add the link to the Kaggle dataset page and notebook description:
   *“Interactive Looker Studio version: <link>.”*
6. Keep the report title specific:
   **“From a Chat Answer to a Coding Agent: Decoding the 100× Spread in AI Inference Energy.”**

> **Public-report check:** open the link in an incognito window. If charts are
> empty, the data source credentials are not shared — switch the source to
> **File upload** or share the underlying Sheet as Viewer.

---

## 11. Notebook → Looker map

| Notebook figure | Looker chart |
|---|---|
| Estimates per source | Page 1 or 3: stacked bar `source_name` × `family` |
| Method split | Chart 8 |
| Evidence thinness scatter | Scatter `COUNT(estimate_id)` vs `COUNT_DISTINCT(source_id)` from `ls_estimates` |
| Boundary completeness | Chart 4 |
| Before/after harmonization | Chart 5 |
| All vs reference vs production | Chart 2 + Chart 6 |
| Energy ladder | Chart 1 + Chart 3 |
| Model tier | Chart 9 |
| Prompt/reasoning | Chart 10 |
| Tokens vs energy | Chart 11 |
| Wh per million tokens | Chart 12 |
| Carbon map | Chart 13 |
| Carbon heatmap | Chart 15 |
| Equivalents | Chart 16 |
| Macro trajectory | Charts 17–18 |
| Daily profiles | Charts 19–20 |
| Sensitivity | Chart 21 |
| Integrity | Chart 22 |

---

## 12. Fast path (20 minutes, 8 charts)

If you are short on time, build only this:

1. **Page 1:** 4 scorecards (`ls_kpis`) + energy ladder (`ls_ladder`).
2. **Page 2:** boundary completeness (`ls_boundary`) + before/after bar
   (`ls_chat_harmonization`).
3. **Page 3:** model tier (`ls_estimates`) + tokens scatter (`ls_estimates`).
4. **Page 4:** carbon map (`ls_carbon_geo`).
5. **Page 5:** daily profiles (`ls_profiles`) + two scorecards.
6. **Page 6:** conclusions text.

That is enough to satisfy “interactive dashboard” while keeping the strongest
insights.

---

## 13. QA checklist

- [ ] Each chart shows data (no “No data” or blank frames).
- [ ] Log axes are actually logarithmic (check 0.0023 → 2,150 spacing).
- [ ] `iso_code` has the **Country** geo role and the map renders.
- [ ] The task filter changes every carbon chart on page 4.
- [ ] The profile filter changes both profile charts on page 5.
- [ ] Colours match the family palette on every page.
- [ ] Numbers match the notebook: 134 / 13 / 20, 0.34 Wh, 150 Wh,
      103× / 4.0× / 1.8×, 7/2 boundary rows/sources, 176 Wh, 7.3 GW, 64 TWh.
- [ ] Public link works in incognito.
- [ ] Title is specific, not “Untitled report”.
- [ ] Citation and limitations are visible.

---

## 14. Troubleshooting

| Symptom | Fix |
|---|---|
| “No data” on a chart | Check the metric aggregation; a text field may have been chosen as a metric |
| Log axis greyed out | Set Series positioning to **Grouped**; log is unavailable for stacked |
| Map is blank | Set `iso_code` type to **Geo → Country**; filter out blank codes |
| Values are 1,000× too large | The CSV field was parsed as text with separators; check the data source type |
| Ladder bars all start at 0 | Log axis with a bar baseline is awkward; switch to a **scatter** with `log10_central` or use the table |
| Table shows duplicate rows | Add `estimate_id` / `task_id` as the dimension or use the pre-aggregated table |
| Filter does not affect a chart | Set **Apply to → Selected charts** and tick that chart |
| Public viewer sees no data | Share the underlying Sheet, or use **File upload** |

---

*Data: TokWatt v0.1.0, CC BY 4.0 — <https://github.com/AraoufBh/tokwatt>. Paper:
Bahi, A. (2026), arXiv:2610.39846. Grid carbon: Our World in Data / Ember.*
