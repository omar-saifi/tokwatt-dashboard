# TokWatt — Paper Summary, Data Guide & Lab Execution Plan

> **Lab brief:** *TokWatt: AI Inference Energy Database* — 4th year, Data Visualization.
> Build a public Kaggle notebook + interactive dashboard that extracts as many meaningful insights as possible from the TokWatt database.
>
> **This file:** (1) a structured summary of the research paper, (2) a map of the 10 CSV files and their traps, (3) a week-by-week plan, (4) a concrete notebook/dashboard outline with chart specs and starter code.

---

## 0. The one-paragraph version

Published estimates of the energy of a single AI request differ by **~100×** (0.03–3.3 Wh for a chat answer). The paper shows this is mostly **not physics**: studies count different parts of the system (**measurement boundary**) and measure different units of work (**functional unit**). TokWatt records **134 estimates from 13 sources (2023–2026)**, annotates each with **5 boundary flags**, a method, an interval and a source locator, then **rescales everything to one common boundary** (accelerators + host + facility overhead, excluding idle capacity and embodied hardware). The harmonized per-task medians span **six orders of magnitude**: 0.0023 Wh for a text-classification inference → 0.34 Wh for a short chat answer → 4.7 Wh for reasoning → 124 Wh for a short video → **2,150 Wh for one developer-day of coding agents**. The lab asks you to turn this curated evidence base into visual insight and an interactive dashboard.

---

# PART 1 — Research paper summary

**Citation:** Bahi, A. (2026). *TokWatt: an open, boundary-annotated database of AI inference energy, from chat answers to agents.* arXiv:2610.39846v1 [cs.CY], 29 Oct 2026. Data: github.com/AraoufBh/tokwatt (CC BY 4.0), v0.1.0.

## 1.1 Problem and motivation

- Data centres used **415 TWh in 2024** (~1.5% of global electricity; IEA 2025), projected **945 TWh by 2030**.
- Gartner: **447 TWh (2025) → 565 TWh (2026, +26%) → >1,200 TWh (2030)**; AI-optimized servers = **31% of 2026** data-centre consumption.
- US: **176 TWh in 2023 (4.4%)**, possibly **325–580 TWh by 2028 (6.7–12%)** (LBNL 2024).
- These aggregates do not answer the practical question: **what does one AI task cost in energy?**
- Per-task public figures disagree wildly:
  - de Vries (2023): ~**3 Wh** per ChatGPT request
  - You / Epoch AI (2025): ~**0.3 Wh**
  - Altman / OpenAI (2025): **0.34 Wh**
  - Google (2025): **0.24 Wh** comprehensive boundary, **0.10 Wh** accelerator-only
  - Open-model measurements: **0.03–1.9 Wh**
  - Reasoning models (modeled): tens of Wh
- The paper's thesis: **the spread is mostly boundary + functional-unit disagreement**, not measurement error.

## 1.2 Contributions

1. **A database**: 134 estimates, 13 contributing sources, 20 tasks, **57 distinct models/systems**, 65 proprietary / 69 open-weight rows. Each row stores its functional unit, 5 boundary flags, method, reported interval, token counts where available, data period, and **exact locator** (table/figure/section) in the source. All rows human-verified.
2. **A boundary taxonomy + harmonization procedure** with explicit parameters, checked against a paired measurement and stress-tested for sensitivity.
3. **Reference values with ranges for 19 tasks**, plus scale-up analysis from one answer to population-scale demand.
4. **Open tools**: rebuild/validate scripts (Python standard library only) and a browser calculator that converts a day of AI use into Wh, cost and CO₂e.

## 1.3 The two variables that explain the disagreement

### (a) Functional unit — *what work is being measured?*

| Family | Tasks |
|---|---|
| **Text** | short chat answer (~100–500 in / 250–500 out tokens), longer answer (~1k/1k), reasoning answer (hidden reasoning tokens), chat over a ~10k-token document, very long input (~100k tokens), AI search answer |
| **Agentic** | one task delegated to an agent (all model calls + tool steps), one coding-agent session, one developer-day of coding agents |
| **Image / video** | one generated image, one short video clip |
| **Classic** | 9 single-inference ML tasks (text classification, extractive QA, masked LM, token classification, image classification, object detection, 10-token generation, summarization, image captioning) |

### (b) Measurement boundary — *what parts of the system are counted?*

| Component | Field | What it covers |
|---|---|---|
| Accelerators | `incl_accelerator` | GPUs/TPUs serving the request |
| Host | `incl_host` | CPU, DRAM and other server components |
| Idle capacity | `incl_idle` | Machines provisioned for reliability/peak load but idle |
| Facility overhead | `incl_overhead_pue` | Cooling, power conversion, other facility loads (PUE) |
| Embodied | `incl_embodied` | Hardware manufacturing, amortized |

Each flag takes one of **5 states**: `yes`, `approx`, `partial`, `no`, `unknown`.

### (c) Method

`measured` (metered) · `modeled` (throughput × power × utilization) · `disclosed` (company figure, no method) · `estimated_from_tokens` · `LCA` · `measured_gpu_x2_heuristic` (GPU energy doubled) · `secondary_report`.

## 1.4 Harmonization to a common boundary

**Target boundary:** accelerators + host + facility overhead. **Excludes** idle capacity and embodied energy (rarely measurable; counted by almost nobody).

For each estimate \(E_i\):

\[
E_i^{h} = f_i \cdot E_i
\]

\[
f_i =
\begin{cases}
F = 1.72 & \text{accelerators counted, host not counted}\\
PUE_{ref} = 1.13 & \text{host counted/approx., overhead not counted}\\
1 & \text{otherwise}
\end{cases}
\]

- **F = 1.72 = 1/0.58**, from Google's production measurement: active accelerators are 58% of the comprehensive per-prompt energy (0.14 of 0.24 Wh).
- **PUE_ref = 1.13** = median of Google 1.09, Azure 1.12, AWS 1.14, DeepSeek 1.27.
- In v0.1.0: of 132 estimates with an energy value, **3 scaled by F**, **19 by PUE**, **110 unchanged**.

**Reference value per task** = median of the task's curated **reference set** \(R_t\) (rules in `tasks.csv`); **range** = min(low interval) to max(high interval) over the reference set. The median limits the influence of one extreme row; the range stays deliberately wide.

**Grid identity** (used by the calculator):

\[
P[\text{GW}] = \frac{E[\text{Wh/person/day}]}{24} \quad\text{per 1 billion people}
\]

\[
\text{Annual TWh} = 0.365 \times E[\text{Wh/day}]
\]

So **every 24 Wh/person/day across 1 billion people ≈ 1 GW** average draw (≈ one large reactor).

## 1.5 Key results

### The energy ladder (reference values, harmonized, Wh per task)

| Task | Reference | Range | High/low | Multiplier vs short chat |
|---|---:|---:|---:|---:|
| Text classification | 0.0023 | 0.0011–0.0034 | 3.0 | 1/150 |
| Extractive QA | 0.0034 | 0.0023–0.0045 | 2.0 | — |
| Masked LM | 0.0034 | 0.0023–0.0045 | 2.0 | — |
| Token classification | 0.0045 | 0.0023–0.0068 | 3.0 | — |
| Image classification | 0.0079 | 0.0068–0.0090 | 1.3 | — |
| Object detection | 0.043 | 0.020–0.066 | 3.2 | — |
| Short text generation (10 tok) | 0.053 | 0.019–0.087 | 4.5 | — |
| Summarization | 0.055 | 0.044–0.067 | 1.5 | — |
| Image captioning | 0.071 | 0.049–0.094 | 1.9 | — |
| **Short chat answer** | **0.34** | **0.16–0.99** | **6.2** | **1×** |
| Generate one image | 1.2 | 0.63–13 | 20 | **3.6×** |
| Longer chat answer | 2.3 | 0.97–3.2 | 3.3 | — |
| Chat over a long document | 2.9 | 2.5–6.0 | 2.4 | **8.5×** |
| Reasoning answer | 4.7 | 1.1–34 | 30 | **14×** |
| Very long input (~100k tok) | 40 | — | — | — |
| Generate one short video | 124 | 4.3–944 | **220** | **360×** |
| One task delegated to an agent | 150 | 60–290 | 4.8 | **440×** |
| One coding-agent session | 321 | 41–1,200 | 29 | — |
| One developer-day of coding agents | **2,150** | 1,200–5,900 | 4.9 | — |

> Full values live in `task_defaults.csv` (19 rows, includes `n_estimates`, `n_sources`, `median_all_rows`).

### The 100× spread, resolved

- All **33** harmonized short-chat estimates span **0.032–3.3 Wh (100×)**.
- The **5 independent estimates** for default production assistants (ChatGPT/Gemini/generic frontier) lie within **0.24–0.42 Wh — a factor of 1.8**.
- Adding the 2 remaining reference-set rows widens to **4×**.
- The extremes are explained by model size/method: lowest = an 8B open model; highest = de Vries' 2023 early-assumption estimate.
- **Conclusion:** the residual spread is informative (different systems), not noise.

### Boundary reporting is uneven (n = 132 with an energy value)

| Component | Counted | Approx/partial | Not counted | Not stated |
|---|---:|---:|---:|---:|
| Accelerators | 127 | — | — | 5 |
| Host server | 112 | 12 | 3 | 5 |
| Idle capacity | 1 | 17 | 107 | 7 |
| Facility overhead (PUE) | 94 | 11 | 22 | 5 |
| Hardware manufacturing | 0 | — | 127 | 5 |

- Only **7 estimates from 2 sources** (Google + MIT Technology Review) cover all four operational components.
- **5 estimates state no boundary at all**, including OpenAI's disclosure.
- Google's own data: idle machines = **10%** of comprehensive per-prompt energy.

### Validation

- **Paired measurement:** Google's 0.24 Wh (comprehensive) vs 0.10 Wh (accelerator-only). Applying F gives **0.17 Wh = 0.72 × 0.24**. The residual gap is expected: the narrow measurement samples the **top 10% most efficient** data centres and highly utilized machines; harmonization cannot correct for **utilization**.
- **Sensitivity:** changing F to 2, PUE to 1.09/1.27, or applying **no harmonization** changes 5 of 7 tested reference values **not at all**; the largest change is **12%** (video, text classification). Boundary parameters matter far less than **source disagreement**.
- `validate.py` checks vocabularies, referential integrity, interval consistency, derived columns, and freshness of grid data. v0.1.0 passes with no warnings.

### Macro and scale-up findings

- **Default calculator day** (20 short chat, 3 reasoning, 1 long document, 1 agent task, 2 images) = **176 Wh/day** (70–444); the single agent task is **85%** of it.
- Across 1 billion people: **7.3 GW**, **64 TWh/yr** = **11%** of the 565 TWh projected for all data centres in 2026.
- **Chat alone is small:** 1 billion messages/day × 0.34 Wh ≈ **14 MW** continuous.
- **Heavy agents are not small:** 20 chat + 10 agent tasks/person/day × 1 billion = **~63 GW**, ≈ all projected 2026 data-centre capacity.
- **Image/video creation profile:** 279 Wh/day/person → 12 GW, 100 TWh/yr (18% of 2026).
- **Efficiency moves fast:** Google reports a **33× reduction** in the energy of its median text prompt between May 2024 and May 2025.

## 1.6 Limitations (use these to write a credible "Limitations" section)

1. **Curated, not a systematic review**; English-language, web-visible sources.
2. **One modeling study (Jegham et al. 2025) supplies 91 of 134 rows** — weighting risk; reference rules mitigate but do not remove it.
3. **12 of 19 reference values rest on a single source** — read as indicative.
4. Harmonization corrects **boundary**, not **utilization, batching, hardware generation, quantization or serving software**.
5. Target boundary **excludes idle and embodied**, so values are lower than full footprints.
6. **Agentic values are the least certain**: derived from two individuals' logs + undisclosed cache-read energy (1–25% assumption); session estimates differ by ~15×.
7. **Video values** come from open models at modest resolution; **no provider disclosure** exists for frontier closed video/agent systems.
8. **CO₂e and water are barely reported** (3 and 4 estimates) — any carbon analysis must be **derived** (energy × grid intensity), not treated as reported data.
9. **Efficiency improves quickly** while workloads grow longer — values describe 2023–2026 systems.

## 1.7 What the paper gives you vs. what your lab must add

| Paper already does | Your notebook should add |
|---|---|
| Defines boundary + harmonization | **Visual explanation** of why raw estimates disagree |
| Publishes reference medians/ranges | **Distribution views** of all 134 estimates, not just medians |
| One static energy ladder (Fig. 2) | **Interactive, filterable** ladder + evidence explorer |
| Two static boundary figures | **Boundary completeness heatmap** by source/task/method |
| Static scenario table (Table 6) | **Interactive daily-profile builder** with cost, CO₂, GW |
| Country carbon table (CSV only) | **Map / ranking + per-task carbon across countries** |
| Sensitivity table | **Visual tornado / parameter sweep** |
| — | **Model-size and token-scaling views** (JEGHAM/Luccioni deep-dive) |

---

# PART 2 — The lab brief, decoded

**What is graded (implicitly):**
1. **Understanding of the boundary concept** — the intellectual core; show you can explain and manipulate it.
2. **Breadth of files/variables used** — not just `estimates.csv`.
3. **Quality and variety of visuals** — meaningful, labeled, log-scaled where needed, not decoration.
4. **Depth of insight** — numbers, comparisons, "so what".
5. **Interactivity** — a real dashboard, not only static charts.
6. **Professional publication** — public Kaggle notebook, English, specific title, reproducible, sourced.

**Three research questions to structure the whole notebook:**
- **RQ1 — Measurement:** After harmonizing the boundary, how much do estimates of the *same* task still disagree, and what explains the residual spread?
- **RQ2 — Scaling:** How does energy scale across tasks, model tiers and token volumes — and what is the true multiplier from chat to agents?
- **RQ3 — Consequences:** What does this imply for carbon emissions and grid load at population scale, and how sensitive is that answer?

---

# PART 3 — Data map (10 files) and traps

| File | Rows | Key | Role in the notebook |
|---|---:|---|---|
| `estimates.csv` | **134 × 38** | `estimate_id` | Core evidence table. Join `source_id` → `sources`, `task` → `tasks.task_id`. |
| `sources.csv` | 22 | `source_id` | Source type, peer-review status, year, DOI/URL. 13 contribute estimates; 9 are context. |
| `tasks.csv` | 20 | **`task_id`** | Taxonomy + reference-set rule + family + `in_app`. |
| `task_defaults.csv` | 19 | `task_id` | Derived reference values/ranges. **Recompute and verify; do not blindly plot.** |
| `token_factors.csv` | 6 | `factor_id` | Wh per million input/output/cache-read tokens (Couch 2026, claude-carbon 2026). Enables token-scaling analysis. |
| `macro.csv` | 31 | `macro_id` | Data-centre TWh/GW 2014–2035, AI-server split, regional shares, usage volumes. |
| `grid_carbon.csv` | **220** | (`region`,`year`) | 212 countries + 8 regions; life-cycle carbon intensity, gCO₂e/kWh, 2022–2025. |
| `equivalents.csv` | 10 | `eq_id` | Everyday energies (phone charge, LED-hour, kettle, e-bike km, reactor). |
| `boundary_components.csv` | 5 | `component` | Vocabulary/definitions for the 5 flags. |
| `parameters.csv` | 5 | `parameter` | F=1.72, PUE=1.13, WUE=1.15, price $0.168/kWh, reactor 1 GW. |

### Structural relationships

```
sources ──1:N──> estimates <──N:1── tasks
   │                 │                 │
   │                 └── derived ──> task_defaults (aggregated)
   │
   ├──> macro (context)
   ├──> grid_carbon (OWID)
   └──> token_factors

estimates.energy_wh ──× harmonization_factor──> estimates.energy_wh_harmonized
estimates + grid_carbon.carbon_intensity ──> derived gCO2e (not reported here)
```

### Important traps (check these first — they are part of the analysis)

1. **Join key mismatch:** `tasks.csv` uses **`task_id`**, not `task`. `estimates.task` → `tasks.task_id`.
2. **`in_reference_set` is a string** (`"TRUE"`/`"FALSE"`) — convert to bool.
3. **2 rows have no energy value** (132 usable). Filter for energy charts, keep them for completeness/QA.
4. **Never mix `energy_wh` and `energy_wh_harmonized`.** Show both to demonstrate harmonization.
5. **`reported_value` / `reported_unit` are strings** (e.g., `"0.24"`, `"Wh/prompt"`) — parse only if you need the original units; otherwise use `energy_wh`.
6. **`interval_type` is mostly `SD` (97 rows)**; only 29 have no interval. When no interval, low = high = point.
7. **`data_period` is free text** (`"2025-12/2026-01"`, `"2026 (8 weeks)"`, `"2023"`) — regex-extract a year.
8. **`grid_carbon` mixes countries and regions**; 8 rows have empty `iso_code` (Africa, Asia, Europe, EU27, N. America, Oceania, S. America, World). Don't plot regions on a country choropleth.
9. **`macro.csv` mixes indicators, units and kinds** (TWh, GW, %, messages/day; estimate vs projection vs forecast). Always filter `indicator` + `unit` + `kind` before plotting.
10. **Global carbon from `co2e_g` is impossible** (3 rows). Derive CO₂ = Wh/1000 × gCO₂e/kWh and label it **"derived, not reported"**.
11. **Source imbalance:** Jegham = 91/134. Always display **`n_sources`** next to `n_estimates`; consider weighting or at least sensitivity.
12. **Single-source tasks (12/19):** do not draw box plots as if distributions were sampled; show point + interval and annotate "single source".
13. **Log scale is mandatory** for energy (0.0023 → 2,150 Wh = 6 orders of magnitude). Never a linear bar chart of all tasks.
14. **Version/citation:** v0.1.0, accessed date; cite dataset + paper. Values are not audited product measurements.

### Quick integrity checks to run in the notebook

```python
import pandas as pd, numpy as np
E = pd.read_csv("estimates.csv"); S = pd.read_csv("sources.csv")
T = pd.read_csv("tasks.csv"); D = pd.read_csv("task_defaults.csv")

assert len(E) == 134
assert E.estimate_id.is_unique
assert set(E.source_id) <= set(S.source_id)
assert set(E.task) <= set(T.task_id)
assert E.loc[E.energy_wh.notna(), "energy_wh_harmonized"].notna().all()
# harmonization identity
chk = E.dropna(subset=["energy_wh", "harmonization_factor"])
assert np.allclose(chk.energy_wh * chk.harmonization_factor,
                   chk.energy_wh_harmonized, rtol=1e-9)
# interval containment
iv = E.dropna(subset=["energy_wh_low", "energy_wh_high"])
assert (iv.energy_wh_low <= iv.energy_wh + 1e-12).all()
assert (iv.energy_wh <= iv.energy_wh_high + 1e-12).all()
# reference-set count matches task_defaults
E["_ref"] = E.in_reference_set.astype(str).str.upper().eq("TRUE")
assert E._ref.sum() == 44 == D.n_estimates.sum()
```

---

# PART 4 — Notebook narrative (recommended structure)

> **Suggested title:** *From a Chat Answer to a Coding Agent: Decoding the 100× Spread in AI Inference Energy*
> Alternative: *The Energy Ladder of AI — A Boundary-Aware Exploration of 134 Inference Estimates*

| # | Section | Content | Files |
|---|---|---|---|
| 1 | **Title & framing** | Hook: same question, answers from 0.03 to 3.3 Wh. Two suspects: boundary + functional unit. State RQ1–RQ3. | paper |
| 2 | **Setup & data** | Load 10 tables, data dictionary, join diagram, integrity checks, missingness. | all |
| 3 | **The evidence base** | Sources by type/year/peer-review, rows per source, tasks per family, methods, open vs proprietary. **Show the Jegham concentration.** | estimates, sources, tasks |
| 4 | **Why estimates disagree** | Boundary completeness heatmap; raw vs harmonized dumbbell for `chat_short`; 100× → 1.8× story; method effects. | estimates, boundary, parameters |
| 5 | **The energy ladder** | Log dot-plot of 19 reference values + ranges, colored by family; multipliers vs chat; annotated. | task_defaults, estimates |
| 6 | **What drives energy** | Within-source model/tier comparisons (nano→mini→full), prompt size, reasoning premium, tokens vs Wh, Wh per million tokens. | estimates, token_factors |
| 7 | **Carbon & cost** | Derived CO₂ per task by country (map + top/bottom), price, everyday equivalents. | grid_carbon, equivalents, parameters |
| 8 | **Scaling to the grid** | Macro trajectory + interactive daily-profile builder × 1e9 users → Wh, GW, TWh/yr, share of 2026 DC. | macro, task_defaults, parameters |
| 9 | **Interactive dashboard** | Filterable ladder + evidence explorer + scenario builder + country selector. | all |
| 10 | **Conclusions & limitations** | 6–8 numbered insights with numbers; limitations copied/adapted from paper; reproducibility note. | — |

---

# PART 5 — Visualization plan (chart-by-chart)

Priority: **P0 = must have**, P1 = strong, P2 = bonus.

| # | Chart | Question it answers | Data / encoding | Prio |
|---|---|---|---|---|
| 1 | **Energy ladder** (log dot plot with range bands) | How does energy scale from classic ML to agents? | 19 tasks, x = Wh (log), dot = central, band = low–high, color = family | **P0** |
| 2 | **Boundary completeness heatmap / stacked bars** | Who counts what? | 5 components × source (or task), share of `yes/approx/partial/no/unknown` | **P0** |
| 3 | **Before/after harmonization dumbbell** | Does harmonization reconcile the same task? | `chat_short`: raw `energy_wh` → `energy_wh_harmonized`, color by source/method | **P0** |
| 4 | **Spread decomposition** (strip + annotated reference set) | Is the 100× spread physics or framing? | 33 chat_short rows, highlight reference set (n=7), median line at 0.34 | **P0** |
| 5 | **Method × energy** (strip/box on log scale) | Do measured/modeled/disclosed differ systematically? | method vs harmonized Wh, faceted by family | P1 |
| 6 | **Model tier scaling** (small multiples) | How much does model size matter? | Jegham rows: nano/mini/full families, Wh vs task/prompt size, log y | P1 |
| 7 | **Reasoning premium** | What is the cost of "thinking"? | reasoning/chat ratio per model family | P1 |
| 8 | **Tokens vs energy** (log-log scatter) | Is energy proportional to tokens? | `tokens_in`+`tokens_out` vs Wh, color task; optional regression | P1 |
| 9 | **Wh per million tokens** | Which token type dominates? | `token_factors`: input / output / cache-read, grouped bar (log) | P1 |
| 10 | **Carbon intensity map** | Where is AI use cleanest/dirtiest? | `grid_carbon` choropleth (212 countries), highlight extremes | **P0** |
| 11 | **Carbon per task by country** (top/bottom 15) | What does one task emit where? | derived Wh/1000 × g/kWh for 3–4 tasks | P1 |
| 12 | **Everyday equivalents** | Make Wh intuitive | `equivalents`: phone charges / LED-hours / kettle boils per task | P1 |
| 13 | **Macro trajectory** | How big is the data-centre load? | 2014→2035 TWh, scenario ranges, AI-server stack | **P0** |
| 14 | **Daily-profile scenario builder** | What does my AI day cost? | interactive counts × central/low/high → Wh, $, CO₂e, GW at 1e9 | **P0** |
| 15 | **Sensitivity tornado** | Do F/PUE choices change conclusions? | baseline vs F=2 / PUE 1.09 / 1.27 / none for 7 tasks | P1 |
| 16 | **Provenance explorer** | Can I trust each row? | table: estimate, source, method, boundary flags, locator | P1 |
| 17 | **Evidence imbalance** | How concentrated is the evidence? | rows per source + n_sources per task | P1 |
| 18 | **Uncertainty vs evidence count** | Where is the evidence thinnest? | high/low ratio vs n_sources, bubble = n_estimates | P2 |

### Design rules

- **Log x-axis** for energy; annotate in Wh with human units.
- Never a pie chart; no 3D; no rainbow colormaps. Use one qualitative palette per **family** and keep it consistent everywhere.
- Always **label units**, **cite source** in the caption/footer, and show **n**.
- Show **uncertainty** (band / error bar / range) on every aggregate.
- Prefer **small multiples** over overcrowded scatters.
- Use color for **family/method**, not for decoration; use direct labels on the ladder.
- Accessibility: colorblind-safe palette (Okabe–Ito or Plotly `Safe`), min font 11–12.

---

# PART 6 — Interactive dashboard spec (Kaggle-safe)

**Constraints:** Kaggle notebooks render Plotly fine; **avoid Dash/Streamlit servers**, avoid `ipywidgets` as the primary mechanism (flaky on Kaggle). Build **one Plotly figure with `updatemenus` / `sliders`**, or several linked figures, plus an HTML table.

**Layout (4 panels):**

1. **Energy ladder explorer**
   - Dropdown: all tasks vs one family vs in-app tasks only.
   - Hover: task, central, range, n_estimates, n_sources, contributing sources.
   - Toggle: show/hide individual harmonized estimates behind the medians.

2. **My AI day calculator**
   - Numeric inputs for counts: short chat, reasoning, long doc, image, video, agent task.
   - Output cards: **Wh/day (central + low–high)**, **US$ at 0.168/kWh**, **gCO₂e** (country dropdown from `grid_carbon`), **everyday equivalents**.
   - Scale slider: **1 million → 1 billion users** → **GW** and **TWh/yr**; compare with 565 TWh (2026 projection) as a gauge/bar.

3. **Country carbon panel**
   - Choropleth (`locationmode="country names"`, `locations=region`, `z=carbon_intensity_gco2e_per_kwh`).
   - Highlight selected country; bar of top/bottom 10.

4. **Evidence explorer**
   - Filterable table (task, source, method, model, boundary flags, harmonized Wh, locator, URL).
   - This makes the work **verifiable** and shows mastery of provenance.

**Interactivity checks before publishing:**
- All dropdowns/sliders update in the Kaggle viewer (not just locally).
- No external network calls at runtime (embed data / use uploaded dataset).
- Figure height/width fit Kaggle's output cell; no horizontal scroll.
- A static fallback image or default state is visible on load.

---

# PART 7 — Execution plan (7 working days)

> Deadline: notebooks public on the dataset page **just before the holidays**. Work backwards from your last exam/holiday date; the schedule below assumes ~7 sessions of 2–3 h.

### Day 1 — Understand & set up
- [ ] Download/clone the dataset; **upload it as a Kaggle Dataset** (or use the existing `abderaoufbahi/tokwatt-ai-inference-energy-database` dataset) and attach it to a new notebook.
- [ ] Read `README.md`, `DATA_DICTIONARY.md`, `DATASHEET.md` (fetch from GitHub) + this summary + paper Sections 4–6.
- [ ] Load all 10 CSVs; print shapes, dtypes, head, missingness.
- [ ] Run the integrity checks above. Record discrepancies (paper says 19 PUE-scaled; data has 20 total rows with factor 1.13 — resolve by filtering to 132 energy rows).
- [ ] Write down **3 research questions** and a one-sentence "so what" for each.
- **Output:** notebook Section 1–2 complete, clean dataframes, verified joins.

### Day 2 — Evidence base + boundary analysis
- [ ] Charts 3, 4, 5, 17: sources/methods/tasks/families; boundary heatmap; before/after harmonization; evidence imbalance.
- [ ] Recompute `task_defaults` medians/ranges from `estimates.csv` and compare to the published file. Explain any difference.
- **Output:** notebook Sections 3–4; 4 figures; a paragraph on "the 100× is framing".

### Day 3 — The energy ladder & drivers
- [ ] Chart 1 (ladder), 6 (model tiers), 7 (reasoning premium), 8 (tokens vs energy), 9 (token factors).
- [ ] Compute the multiplier table vs short chat; sanity-check against paper Table 4.
- **Output:** notebook Sections 5–6; the "six orders of magnitude" story with exact multipliers.

### Day 4 — Carbon, cost, equivalents
- [ ] Chart 10 (map), 11 (carbon per task), 12 (equivalents).
- [ ] Derive CO₂ = Wh/1000 × intensity; label as derived. Pick 3 tasks (chat, image, agent task) and 5 countries.
- [ ] Compute cost at $0.168/kWh; compare with an LLM API price? (optional, keep scope tight).
- **Output:** notebook Section 7; map + ranking + equivalents.

### Day 5 — Macro + dashboard
- [ ] Chart 13 (macro trajectory), 14 (daily-profile builder), 15 (sensitivity tornado).
- [ ] Build the 4-panel Plotly dashboard; test default state and every control.
- **Output:** notebook Sections 8–9; interactive dashboard working.

### Day 6 — Narrative, polish, reproducibility
- [ ] Write intro, transitions, and **6–8 numbered conclusions** with numbers.
- [ ] Add limitations (from Part 1.6), data/code availability, citation, version.
- [ ] Restart & Run All; pin library versions; remove dead cells; check every figure has title/axis/units/source.
- [ ] Proofread English; spell-check; consistent capitalization; no TODOs.
- **Output:** final notebook, end-to-end reproducible.

### Day 7 — Publish
- [ ] Kaggle profile uses **real first + last name**, verified.
- [ ] Notebook attached to the dataset; **visibility = Public**.
- [ ] Title specific; description/summary; tags (`energy`, `ai`, `data-visualization`, `sustainability`, `llm`).
- [ ] Open the notebook in an incognito window; verify all outputs render.
- [ ] Add the paper DOI and dataset link; share the URL.

### Time budget (if you have less time)
- **Minimum viable (1–2 days):** Sections 1–5 + charts 1, 2, 3, 4, 10, 13, 14. That already covers boundary, ladder, carbon, macro, dashboard.
- **Cut first:** token-factor regression, sensitivity tornado, model-tier small multiples.
- **Never cut:** boundary explanation, before/after harmonization, energy ladder, scenario builder, limitations.

---

# PART 8 — Starter code snippets

### 8.1 Load + enrich

```python
import pandas as pd, numpy as np
import plotly.express as px
import plotly.graph_objects as go

BASE = "/kaggle/input/tokwatt-ai-inference-energy-database"  # adjust

E = pd.read_csv(f"{BASE}/estimates.csv")
S = pd.read_csv(f"{BASE}/sources.csv")
T = pd.read_csv(f"{BASE}/tasks.csv")
D = pd.read_csv(f"{BASE}/task_defaults.csv")
M = pd.read_csv(f"{BASE}/macro.csv")
G = pd.read_csv(f"{BASE}/grid_carbon.csv")
Q = pd.read_csv(f"{BASE}/equivalents.csv")
K = pd.read_csv(f"{BASE}/token_factors.csv")
P = pd.read_csv(f"{BASE}/parameters.csv")

E = (E.merge(S[["source_id","short_name","source_type","peer_reviewed","year"]],
             on="source_id", how="left")
      .merge(T[["task_id","family","label"]], left_on="task", right_on="task_id", how="left"))

E["in_ref"] = E.in_reference_set.astype(str).str.upper().eq("TRUE")
E["year"] = E.data_period.astype(str).str.extract(r"(20\d{2})").astype(float)
E["family"] = E.family.fillna("other")
```

### 8.2 Energy ladder (P0)

```python
def ladder(df, title="The energy ladder of AI inference"):
    d = df.sort_values("central_wh")
    fig = go.Figure()
    for _, r in d.iterrows():
        fig.add_trace(go.Scatter(
            x=[r.low_wh, r.high_wh], y=[r.label, r.label],
            mode="lines", line=dict(color="#bbb", width=6),
            hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(
        x=d.central_wh, y=d.label, mode="markers",
        marker=dict(size=10, color=d.family.astype("category").cat.codes,
                    colorscale="Safe", showscale=False),
        customdata=np.stack([d.family, d.n_estimates, d.n_sources, d.low_wh, d.high_wh], axis=-1),
        hovertemplate="<b>%{y}</b><br>%{x:.4g} Wh<br>range %{customdata[3]:.3g}–%{customdata[4]:.3g}"
                      "<br>family %{customdata[0]}<br>n=%{customdata[1]} estimates / %{customdata[2]} sources<extra></extra>"))
    fig.update_xaxes(type="log", title="Energy per task (Wh, log scale)",
                     range=[-3.2, 4])
    fig.update_yaxes(title="")
    fig.update_layout(template="plotly_white", height=650, title=title,
                      margin=dict(l=260))
    return fig
```

### 8.3 Before/after harmonization (P0)

```python
c = E[E.task == "chat_short"].dropna(subset=["energy_wh","energy_wh_harmonized"])
c = c.sort_values("energy_wh_harmonized")
fig = go.Figure()
for _, r in c.iterrows():
    fig.add_trace(go.Scatter(
        x=[r.energy_wh, r.energy_wh_harmonized], y=[r.estimate_id, r.estimate_id],
        mode="lines", line=dict(color="#ccc"), showlegend=False, hoverinfo="skip"))
fig.add_trace(go.Scatter(x=c.energy_wh, y=c.estimate_id, mode="markers",
                         name="As published", marker=dict(color="#999", size=7)))
fig.add_trace(go.Scatter(x=c.energy_wh_harmonized, y=c.estimate_id, mode="markers",
                         name="Harmonized", marker=dict(color="#2c7fb8", size=9),
                         customdata=c[["short_name","method"]],
                         hovertemplate="%{y}<br>%{x:.3g} Wh<br>%{customdata[0]} · %{customdata[1]}<extra></extra>"))
fig.add_vline(x=0.34, line_dash="dash", annotation_text="reference 0.34 Wh")
fig.update_xaxes(type="log", title="Wh per short chat answer (log)")
fig.update_layout(template="plotly_white", height=700, title="Harmonizing to a server + facility boundary")
```

### 8.4 Boundary heatmap (P0)

```python
flags = ["incl_accelerator","incl_host","incl_idle","incl_overhead_pue","incl_embodied"]
labels = ["Accelerators","Host","Idle","Facility (PUE)","Embodied"]
H = (E[flags].apply(lambda s: s.map({"yes":4,"approx":3,"partial":2,"no":1,"unknown":0}))
      .T.rename(index=dict(zip(flags, labels))))
# count-based version, easier to read:
B = pd.concat([E.groupby("source_id")[f].apply(lambda s: (s=="yes").mean()) for f in flags], axis=1)
B.columns = labels
fig = px.imshow(B*100, aspect="auto", color_continuous_scale="Blues",
                labels=dict(color="% counted 'yes'"), title="Boundary completeness by source")
fig.update_layout(template="plotly_white", height=520)
```

### 8.5 Daily-profile calculator (P0 logic)

```python
day = {"chat_short":20, "chat_reasoning":3, "long_document":1,
       "agentic_task":1, "image_generation":2}
d = D.set_index("task_id").loc[list(day)]
wh  = (d.central_wh * pd.Series(day)).sum()
lo  = (d.low_wh     * pd.Series(day)).sum()
hi  = (d.high_wh    * pd.Series(day)).sum()

PRICE = float(P.loc[P.parameter=="DEFAULT_PRICE_USD_PER_KWH","value"].iloc[0])
usd = wh/1000 * PRICE

country = "France"
ci = G.query("region == @country").carbon_intensity_gco2e_per_kwh.iloc[0]
gco2 = wh/1000 * ci

for n in [1e9]:
    gw = wh * n / 24 / 1e9      # Wh/day * people / 24h -> W -> GW
    twh = 0.365 * wh            # per person per day -> TWh/yr at 1e9 people
    print(f"{wh:.0f} Wh/day (range {lo:.0f}-{hi:.0f}) | ${usd:.3f} | {gco2:.1f} gCO2e | {gw:.2f} GW | {twh:.0f} TWh/yr")
```

### 8.6 Derived carbon per task by country (P1)

```python
tasks = ["chat_short","image_generation","agentic_task"]
co2 = (D.set_index("task_id").loc[tasks,"central_wh"] / 1000)  # kWh
C = G.dropna(subset=["iso_code"]).copy()
C["gco2e_" + tasks[0]] = C.carbon_intensity_gco2e_per_kwh * co2[tasks[0]]
# ... or melt for a long table
fig = px.choropleth(C, locations="region", locationmode="country names",
                    color="gco2e_chat_short", color_continuous_scale="RdYlGn_r",
                    title="CO2e of one short chat answer (derived from grid intensity)")
```

### 8.7 Sensitivity (P1)

```python
params = {"Baseline (F=1.72, PUE=1.13)": (1.72,1.13),
          "F=2": (2.0,1.13), "PUE=1.09": (1.72,1.09),
          "PUE=1.27": (1.72,1.27), "No harmonization": (1.0,1.0)}
# For each scenario, recompute f_i, E_h, then median of reference set per task.
# Plot grouped bars or a tornado for the 7 tasks used in the paper.
```

---

# PART 9 — Insight checklist (what a strong notebook must say)

Tick these off in the conclusions; each needs a number and a chart reference.

1. **The headline:** AI inference energy spans **six orders of magnitude**, 0.0023 Wh (text classification) → **2,150 Wh** (developer-day of coding agents).
2. **The framing:** raw chat answers span **100×** (0.032–3.3 Wh); after matching the functional unit + boundary, five independent production estimates agree within **1.8×** (0.24–0.42 Wh). **Most disagreement is definitional.**
3. **The boundary gap:** only **7 estimates from 2 sources** cover all four operational components; **zero** per-task estimates include embodied energy; idle capacity is fully counted by **one** estimate.
4. **The ladder:** reasoning **14×**, long document **8.5×**, image **3.6×**, video **360×**, one agent task **440×** a short chat answer; a short chat is **150×** a classic text classification.
5. **Agents change the unit:** one agent task = **150 Wh**, a session = **321 Wh**, a developer-day = **2,150 Wh**; 85% of the calculator's default day comes from one agent task.
6. **Model size matters within a task:** nano→mini→full tiers in the same source differ by roughly an order of magnitude (quantify from Jegham rows).
7. **Carbon is geography:** the same chat answer emits **~10× more** in a coal-heavy grid than in a low-carbon one (compute exact ratio from `grid_carbon` extremes; e.g., 1,306 vs 24 g/kWh ≈ 54×, but pick realistic countries and state the ratio).
8. **Grid scale:** the default 176 Wh/day × 1 billion people = **7.3 GW / 64 TWh/yr ≈ 11%** of 2026 data-centre demand; heavy agent use (~1,510 Wh/day) ≈ **63 GW**, close to all projected 2026 data centres.
9. **Chat alone is not the problem:** 1 billion messages/day ≈ **14 MW**; **agents and video** drive the load.
10. **Uncertainty is dominated by sources, not parameters:** alternative F/PUE change reference values by at most **12%**; source disagreement spans **6.2×–220×**.
11. **Evidence is thin where it matters:** 91/134 rows from one study; 12/19 reference values single-source; agent/video values are the least certain.
12. **Efficiency is a moving target:** Google's median text prompt energy fell **33×** in one year — any forecast must state its efficiency assumption.

---

# PART 10 — Publication checklist (Kaggle)

- [ ] Dataset attached: `abderaoufbahi/tokwatt-ai-inference-energy-database` (or your own uploaded copy, same files).
- [ ] Kaggle account: **real first + last name**, verified (required by the brief).
- [ ] Notebook **public** (Settings → Visibility → Public); appears on dataset page under "Code".
- [ ] **Entirely in English**: titles, comments, markdown, conclusions, figure labels.
- [ ] **Specific title**, not "Data exploration": e.g., *From a Chat Answer to a Coding Agent: Decoding the 100× Spread in AI Inference Energy*.
- [ ] Notebook description + tags.
- [ ] Intro explains the boundary concept in 3–5 sentences (a reader who never saw the paper must understand).
- [ ] Every chart: title, axis labels, units, log scale note, source note, n.
- [ ] Reproducible: **Restart & Run All** passes; no local paths; no hidden state.
- [ ] Data/code availability + paper citation (DOI 10.48550/arXiv.2610.39846) + dataset v0.1.0 + access date.
- [ ] Limitations section (at least 5 items).
- [ ] 6–8 numbered conclusions.
- [ ] No secrets, no external API keys, no runtime downloads.
- [ ] Preview in incognito; check mobile rendering of Plotly figures.
- [ ] Publish **before the holidays**, then copy the URL for submission.

---

# PART 11 — Risks and how to avoid them

| Risk | Mitigation |
|---|---|
| Notebook is a pile of charts with no argument | Anchor every figure to RQ1/RQ2/RQ3; write the conclusion sentence *before* the chart. |
| Log-scale mistakes / misleading linear bars | Use `type="log"` for all energy axes; never compare 6 orders of magnitude linearly. |
| Mixing raw and harmonized values | Prefix every dataframe/column; state which one each chart uses in the subtitle. |
| Overweighting Jegham (91 rows) | Show `n_sources`; for distributions use reference sets; add a sensitivity note. |
| Treating single-source tasks as distributions | Plot point + interval, annotate "single source". |
| Deriving carbon and presenting it as reported | Label "derived: energy × grid carbon intensity"; cite OWID/Ember. |
| Country/region join errors | Drop the 8 region rows (NaN `iso_code`) for maps; keep them for bar comparisons. |
| Dashboard broken on Kaggle | Plotly only; no Dash/Streamlit/server; test in the Kaggle viewer, not just locally. |
| Deadline crunch | Ship the P0 path first (Sections 1–5 + charts 1,2,3,4,10,13,14); polish later. |
| Academic integrity / licensing | CC BY 4.0 data: attribute TokWatt; don't claim the data as yours; your contribution is the analysis + visuals. |

---

## Appendix — Key numbers cheat sheet

| Fact | Value |
|---|---|
| Estimates / sources / tasks / models | 134 / 13 contributing (22 total) / 20 / 57 |
| Methods | modeled 98 · measured 22 · GPU×2 6 · token-based 5 · disclosed 1 · LCA 1 · secondary 1 |
| Access | proprietary 65 · open-weight 69 |
| Peer-reviewed sources | 4 of 13 |
| Intervals / tokens / CO₂e / water rows | 103 / 98 / 3 / 4 |
| Harmonization | F=1.72 (3 rows) · PUE=1.13 (19 rows) · unchanged 110 |
| Reference set rows | 44 across 19 tasks |
| Single-source reference values | 12 of 19 |
| Chat reference | 0.34 Wh (0.16–0.99) |
| Reasoning / long doc / image / video | 4.7 / 2.9 / 1.2 / 124 Wh |
| Agent task / session / dev-day | 150 / 321 / 2,150 Wh |
| All chat rows spread | 0.032–3.3 Wh (100×) |
| 5 production chat estimates | 0.24–0.42 Wh (1.8×) |
| Sensitivity max change | 12% (video, text classification) |
| Google paired values | 0.24 comprehensive vs 0.10 accelerator-only; ×1.72 → 0.17 (0.72×) |
| Google idle share | 10% of comprehensive |
| Google efficiency gain | 33× in one year (May 2024→May 2025) |
| Calculator default day | 176 Wh (70–444); 7.3 GW; 64 TWh/yr; 11% of 565 TWh |
| Heavy agent profile | 1,510 Wh/day; 63 GW; 550 TWh/yr; 97% of 565 TWh |
| 1e9 chat messages/day | ~14 MW |
| Macro 2024 → 2030 (IEA) | 415 → 945 TWh |
| Macro 2025 → 2026 → 2030 (Gartner) | 447 → 565 → >1,200 TWh |
| US 2023 → 2028 (LBNL) | 176 → 325–580 TWh |
| Grid carbon range | 0 → 1,306.3 gCO₂e/kWh (220 rows) |

---

*Prepared for the 4th-year Data Visualization lab. Read the paper sections 3–7 alongside this file; the data dictionary and datasheet from the GitHub repo complete the picture.*
