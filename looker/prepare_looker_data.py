#!/usr/bin/env python3
"""
Build the Looker Studio (Data Studio) data package for the TokWatt lab.

Reads the released CSVs (repo/data or the current folder), pre-joins and
pre-aggregates everything so the report needs *no blends* and no SQL, and
writes one small CSV per Looker data source plus a single Excel workbook
with one sheet per table.

Run:  python3 looker/prepare_looker_data.py
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "data"
OUT.mkdir(parents=True, exist_ok=True)

CANDIDATES = [ROOT / "repo" / "data", ROOT, Path("repo/data"), Path(".")]
DATA = next((p for p in CANDIDATES if (p / "estimates.csv").exists()), None)
if DATA is None:
    raise SystemExit("Could not find estimates.csv — run from the project folder.")

# --------------------------------------------------------------------------- #
# Load
# --------------------------------------------------------------------------- #
E = pd.read_csv(DATA / "estimates.csv", dtype={"in_reference_set": str})
S = pd.read_csv(DATA / "sources.csv")
T = pd.read_csv(DATA / "tasks.csv")
D = pd.read_csv(DATA / "task_defaults.csv")
K = pd.read_csv(DATA / "token_factors.csv")
M = pd.read_csv(DATA / "macro.csv")
G = pd.read_csv(DATA / "grid_carbon.csv")
Q = pd.read_csv(DATA / "equivalents.csv")

for col in ["energy_wh", "energy_wh_low", "energy_wh_high", "energy_wh_sd",
            "harmonization_factor", "energy_wh_harmonized", "tokens_in", "tokens_out",
            "co2e_g", "water_ml"]:
    if col in E:
        E[col] = pd.to_numeric(E[col], errors="coerce")
for col in ["central_wh", "low_wh", "high_wh", "geomean_wh", "median_all_rows_wh",
            "n_estimates", "n_sources", "n_all_rows"]:
    if col in D:
        D[col] = pd.to_numeric(D[col], errors="coerce")
M["value"] = pd.to_numeric(M["value"], errors="coerce")
M["value_low"] = pd.to_numeric(M["value_low"], errors="coerce")
M["value_high"] = pd.to_numeric(M["value_high"], errors="coerce")

E = E.merge(S[["source_id", "short_name", "source_type", "peer_reviewed", "year"]]
            .rename(columns={"year": "source_year"}), on="source_id", how="left")
E = E.merge(T[["task_id", "family", "label"]], left_on="task", right_on="task_id", how="left")
E["family"] = E.family.fillna("other")
E["is_ref"] = E["in_reference_set"].astype(str).str.upper().eq("TRUE")
E["tokens_total"] = E.tokens_in.fillna(0) + E.tokens_out.fillna(0)
E["energy_log10"] = np.where(E.energy_wh_harmonized > 0,
                             np.log10(E.energy_wh_harmonized), np.nan)
E["source_name"] = E.short_name.fillna(E.source_id)
E["task_label"] = E.label.fillna(E.task)
E["data_year"] = E.data_period.astype(str).str.extract(r"(20\d{2})").astype(float)

FAMILY_ORDER = {"text": 1, "image": 2, "video": 3, "agentic": 4, "classic": 5, "other": 9}
STATE_ORDER = {"yes": 1, "approx": 2, "partial": 3, "no": 4, "unknown": 5}
METHOD_LABEL = {
    "modeled": "Modeled",
    "measured": "Measured",
    "measured_gpu_x2_heuristic": "Measured GPU x2",
    "estimated_from_tokens": "From token logs",
    "disclosed": "Disclosed",
    "lca": "LCA",
    "secondary_report": "Secondary report",
}

# --------------------------------------------------------------------------- #
# 1. estimates detail — powers most evidence charts
# --------------------------------------------------------------------------- #
def yesno(series):
    return series.map({True: "Yes", False: "No", "TRUE": "Yes", "FALSE": "No"})


operational = ["incl_accelerator", "incl_host", "incl_idle", "incl_overhead_pue"]
bcount = sum(
    E[c].isin(["yes", "approx"]).astype(int) for c in operational
)

est = pd.DataFrame({
    "row_key": E.estimate_id,
    "estimate_id": E.estimate_id,
    "source_id": E.source_id,
    "source_name": E.source_name,
    "source_type": E.source_type,
    "peer_reviewed": E.peer_reviewed.map(
        lambda v: "Yes" if str(v).lower() in ("yes", "true", "1") else "No"),
    "source_year": E.source_year,
    "task_id": E.task,
    "task_label": E.task_label,
    "family": E.family,
    "family_order": E.family.map(FAMILY_ORDER).fillna(9).astype(int),
    "model": E.model,
    "provider": E.provider,
    "host": E.host,
    "model_access": E.model_access,
    "hardware": E.hardware,
    "prompt_size": E.prompt_size,
    "method": E.method,
    "method_label": E.method.map(METHOD_LABEL).fillna(E.method),
    "functional_unit": E.functional_unit,
    "energy_wh": E.energy_wh,
    "energy_low_wh": E.energy_wh_low,
    "energy_high_wh": E.energy_wh_high,
    "energy_sd_wh": E.energy_wh_sd,
    "harmonization_factor": E.harmonization_factor,
    "energy_harmonized_wh": E.energy_wh_harmonized,
    "energy_log10": E.energy_log10,
    "tokens_in": E.tokens_in,
    "tokens_out": E.tokens_out,
    "tokens_total": E.tokens_total,
    "boundary_accelerator": E.incl_accelerator,
    "boundary_host": E.incl_host,
    "boundary_idle": E.incl_idle,
    "boundary_pue": E.incl_overhead_pue,
    "boundary_embodied": E.incl_embodied,
    "boundary_operational_count": bcount,
    "co2e_g": E.co2e_g,
    "water_ml": E.water_ml,
    "data_year": E.data_year,
    "in_reference_set": yesno(E.is_ref),
    "is_reference": E.is_ref.astype(int),
    "notes": E.notes.fillna(""),
})
est.to_csv(OUT / "ls_estimates.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 2. energy ladder — one row per task
# --------------------------------------------------------------------------- #
chat_wh = float(D.loc[D.task_id == "chat_short", "central_wh"].iloc[0])
lad = D.copy()
lad["task_label"] = lad.label
lad["family_order"] = lad.family.map(FAMILY_ORDER).fillna(9).astype(int)
lad["is_in_app"] = lad.in_app.map({"yes": "Yes", "no": "No"}).fillna("No")
lad["x_short_chat"] = lad.central_wh / chat_wh
lad["high_low_ratio"] = lad.high_wh / lad.low_wh
lad["range_width_wh"] = lad.high_wh - lad.low_wh
lad["log10_central"] = np.log10(lad.central_wh)
lad["reference_share_pct"] = 100 * lad.n_estimates / lad.n_all_rows
lad["rank_central"] = lad.central_wh.rank(method="first").astype(int)
lad["central_display"] = lad.central_wh.map(lambda v: f"{v:,.3g} Wh")
lad["range_display"] = [f"{lo:,.3g} to {hi:,.3g} Wh" for lo, hi in zip(lad.low_wh, lad.high_wh)]
lad = lad.rename(columns={"task_id": "task_id"})[
    ["task_id", "task_label", "family", "family_order", "is_in_app", "central_wh",
     "low_wh", "high_wh", "log10_central", "x_short_chat", "high_low_ratio",
     "range_width_wh", "central_display", "range_display",
     "n_estimates", "n_sources", "n_all_rows",
     "median_all_rows_wh", "reference_share_pct", "rank_central"]
]
lad.to_csv(OUT / "ls_ladder.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 2b. spread decomposition — all rows vs reference set vs production 5
# --------------------------------------------------------------------------- #
_chat = E[(E.task == "chat_short") & E.energy_wh_harmonized.notna()].copy()
_ref = _chat[_chat.is_ref]
_prod = _chat[_chat.estimate_id.isin(["TWE0001", "TWE0003", "TWE0004", "TWE0007", "TWE0038"])]
spread = pd.DataFrame([
    {"scope": "All short-chat estimates", "scope_order": 1,
     "n_rows": len(_chat), "spread_x": _chat.energy_wh_harmonized.max() / _chat.energy_wh_harmonized.min(),
     "min_wh": _chat.energy_wh_harmonized.min(), "max_wh": _chat.energy_wh_harmonized.max(),
     "range_display": f"{_chat.energy_wh_harmonized.min():,.3g} to {_chat.energy_wh_harmonized.max():,.3g} Wh"},
    {"scope": "Reference set", "scope_order": 2,
     "n_rows": len(_ref), "spread_x": _ref.energy_wh_harmonized.max() / _ref.energy_wh_harmonized.min(),
     "min_wh": _ref.energy_wh_harmonized.min(), "max_wh": _ref.energy_wh_harmonized.max(),
     "range_display": f"{_ref.energy_wh_harmonized.min():,.3g} to {_ref.energy_wh_harmonized.max():,.3g} Wh"},
    {"scope": "Five independent production estimates", "scope_order": 3,
     "n_rows": len(_prod), "spread_x": _prod.energy_wh_harmonized.max() / _prod.energy_wh_harmonized.min(),
     "min_wh": _prod.energy_wh_harmonized.min(), "max_wh": _prod.energy_wh_harmonized.max(),
     "range_display": f"{_prod.energy_wh_harmonized.min():,.3g} to {_prod.energy_wh_harmonized.max():,.3g} Wh"},
])
spread.to_csv(OUT / "ls_spread.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 3. short-chat harmonization — before / after
# --------------------------------------------------------------------------- #
c = E[(E.task == "chat_short") & E.energy_wh_harmonized.notna()].copy()
c = c.sort_values("energy_wh_harmonized")
c["row_label"] = c.source_name + " - " + c.estimate_id
c["scaled"] = np.where(c.harmonization_factor != 1, "Yes", "No")
chat = pd.DataFrame({
    "row_key": c.estimate_id,
    "row_label": c.row_label,
    "source_name": c.source_name,
    "model": c.model,
    "method_label": c.method.map(METHOD_LABEL).fillna(c.method),
    "energy_published_wh": c.energy_wh,
    "energy_harmonized_wh": c.energy_wh_harmonized,
    "harmonization_factor": c.harmonization_factor,
    "scaled": c.scaled,
    "is_reference": c.is_ref.astype(int),
    "in_reference_set": yesno(c.is_ref),
}).sort_values("energy_harmonized_wh")
chat.to_csv(OUT / "ls_chat_harmonization.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 4. sources × family — stacked bar
# --------------------------------------------------------------------------- #
src = (E.groupby(["source_id", "source_name", "family"], as_index=False)
         .size().rename(columns={"size": "n_estimates"}))
src["family_order"] = src.family.map(FAMILY_ORDER).fillna(9).astype(int)
tot = src.groupby("source_id").n_estimates.transform("sum")
src["source_total"] = tot
src["source_order"] = src.source_id.map(
    src.groupby("source_id").source_total.first().sort_values(ascending=False)
       .reset_index().assign(r=lambda d: range(1, len(d) + 1)).set_index("source_id").r)
peermap = E.groupby("source_id").peer_reviewed.first()
typemap = E.groupby("source_id").source_type.first()
src["peer_reviewed"] = src.source_id.map(
    lambda s: "Yes" if str(peermap.get(s)).lower() in ("yes", "true", "1") else "No")
src["source_type"] = src.source_id.map(typemap)
src.to_csv(OUT / "ls_sources.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 5. method counts
# --------------------------------------------------------------------------- #
meth = (E.assign(method_label=E.method.map(METHOD_LABEL).fillna(E.method))
          .groupby("method_label", as_index=False).size()
          .rename(columns={"size": "n_estimates"})
          .sort_values("n_estimates", ascending=False))
meth.to_csv(OUT / "ls_method.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 6. boundary completeness — component × state
# --------------------------------------------------------------------------- #
Eb = E.dropna(subset=["energy_wh"])
COMP = {"incl_accelerator": "Accelerators", "incl_host": "Host server",
        "incl_idle": "Idle capacity", "incl_overhead_pue": "Facility overhead (PUE)",
        "incl_embodied": "Hardware manufacturing"}
rows = []
for i, (col, lab) in enumerate(COMP.items(), start=1):
    vc = Eb[col].value_counts()
    for st, order in STATE_ORDER.items():
        n = int(vc.get(st, 0))
        rows.append({"component": lab, "component_label": f"{i} {lab}",
                     "component_order": i, "state": st,
                     "state_order": order, "n_estimates": n,
                     "share_pct": round(100 * n / len(Eb), 2)})
pd.DataFrame(rows)[["component", "component_label", "component_order", "state",
                    "state_order", "n_estimates", "share_pct"]].to_csv(
    OUT / "ls_boundary.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 7. coverage per task — evidence thinness
# --------------------------------------------------------------------------- #
cov = (E.groupby(["task", "task_label", "family"], as_index=False)
         .agg(n_rows=("estimate_id", "size"),
              n_with_energy=("energy_wh", "count"),
              n_sources=("source_id", "nunique"),
              n_ref=("is_ref", "sum")))
cov["family_order"] = cov.family.map(FAMILY_ORDER).fillna(9).astype(int)
cov["single_source"] = np.where(cov.n_sources == 1, "Yes", "No")
cov["single_estimate"] = np.where(cov.n_with_energy <= 1, "Yes", "No")
cov = cov.rename(columns={"task": "task_id"})
cov.to_csv(OUT / "ls_coverage.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 8. prompt length × reasoning (Jegham)
# --------------------------------------------------------------------------- #
j = E[E.source_id == "JEGHAM2025"].copy()
med = j.pivot_table(index="prompt_size", columns="task",
                    values="energy_wh_harmonized", aggfunc="median")
cnt = j.pivot_table(index="prompt_size", columns="task",
                    values="energy_wh_harmonized", aggfunc="count")
sizes = [("short", 1), ("medium", 2), ("long", 3)]
prows = []
for s, o in sizes:
    std_task = {"short": "chat_short", "medium": "chat_medium", "long": "long_document"}[s]
    prows.append({
        "prompt_size": s, "prompt_label": f"{o} {s}", "prompt_order": o,
        "standard_wh": med.loc[s, std_task],
        "reasoning_wh": med.loc[s, "chat_reasoning"],
        "n_standard": int(cnt.loc[s, std_task]),
        "n_reasoning": int(cnt.loc[s, "chat_reasoning"]),
    })
pr = pd.DataFrame(prows)
pr["reasoning_x"] = pr.reasoning_wh / pr.standard_wh
pr[["prompt_size", "prompt_label", "prompt_order", "standard_wh", "reasoning_wh",
    "n_standard", "n_reasoning", "reasoning_x"]].to_csv(
    OUT / "ls_prompt_reasoning.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 9. token factors
# --------------------------------------------------------------------------- #
k = K.copy()
k["model_short"] = k.model.str.replace(r"\s*\(.*\)", "", regex=True)
k["label"] = k.model_short + " - " + k.token_type
k["log10_wh"] = np.log10(k.wh_per_million_tokens)
k.to_csv(OUT / "ls_token_factors.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 10–11. carbon: six focus grids + every country
# --------------------------------------------------------------------------- #
TASKS = ["chat_short", "image_generation", "video_generation", "agentic_task"]
FOCUS = ["Sweden", "France", "United States", "Germany", "China", "India", "World"]
g = G.copy()
g["intensity"] = g.carbon_intensity_gco2e_per_kwh
D_idx = D.set_index("task_id")
central = D_idx["central_wh"]

gsrc = g[g.region.isin(FOCUS)].copy()
crows = []
for _, r in gsrc.iterrows():
    for t in TASKS:
        wh = float(central.loc[t])
        co2 = wh / 1000 * r.intensity
        crows.append({
            "task_id": t, "task_label": D_idx.loc[t, "label"],
            "country": r.region, "iso_code": r.iso_code,
            "is_region": "Yes" if pd.isna(r.iso_code) else "No",
            "grid_year": int(r.year), "intensity_gco2e_per_kwh": r.intensity,
            "task_energy_wh": wh, "gco2e": co2,
            "log10_gco2e": math.log10(co2) if co2 > 0 else np.nan,
            "gco2e_display": (f"{co2:.3g} g" if co2 >= 1 else f"{co2 * 1000:.1f} mg"),
            "focus_order": FOCUS.index(r.region) + 1,
        })
pd.DataFrame(crows).to_csv(OUT / "ls_carbon_focus.csv", index=False, encoding="utf-8")

geo = g[g.iso_code.notna()].copy()
grows = []
for _, r in geo.iterrows():
    for t in TASKS:
        wh = float(central.loc[t])
        co2 = wh / 1000 * r.intensity
        grows.append({
            "task_id": t, "task_label": D_idx.loc[t, "label"],
            "country": r.region, "iso_code": r.iso_code,
            "grid_year": int(r.year), "intensity_gco2e_per_kwh": r.intensity,
            "task_energy_wh": wh, "gco2e": co2,
            "log10_gco2e": math.log10(co2) if co2 > 0 else np.nan,
        })
pd.DataFrame(grows).to_csv(OUT / "ls_carbon_geo.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 12. everyday equivalents — long format
# --------------------------------------------------------------------------- #
EQ = {"TWQ01": "Smartphone charges", "TWQ04": "Hours of 10 W LED",
      "TWQ08": "Litres of water boiled", "TWQ06": "E-bike kilometres"}
EQI = Q.set_index("eq_id")
EQ_TASKS = ["text_classification", "chat_short", "chat_reasoning", "long_document",
            "image_generation", "video_generation", "agentic_task", "agentic_coding_day"]
erows = []
for ti, t in enumerate(EQ_TASKS, start=1):
    wh = float(central.loc[t])
    for ei, (eid, elab) in enumerate(EQ.items(), start=1):
        ewh = float(EQI.loc[eid, "energy_wh"])
        val = wh / ewh
        erows.append({
            "task_id": t, "task_label": D_idx.loc[t, "label"], "task_order": ti,
            "equivalent": elab, "equivalent_order": ei,
            "value": val, "log10_value": math.log10(val) if val > 0 else np.nan,
            "value_display": f"{val:,.3g}",
            "task_energy_wh": wh, "equivalent_energy_wh": ewh,
        })
pd.DataFrame(erows).to_csv(OUT / "ls_equivalents.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 13–14. macro: full + curated chart series
# --------------------------------------------------------------------------- #
m = M.copy()
m["year_label"] = m.year.astype(str)
m["year_num"] = pd.to_numeric(m.year_label.str.extract(r"^(\d{4})$")[0], errors="coerce")
m["indicator_label"] = (m.indicator.str.replace("_", " ")
                         .str.replace("data centre", "data-centre")
                         .str.replace("ai ", "AI-"))
m["source_name"] = m.source_id
m.to_csv(OUT / "ls_macro.csv", index=False, encoding="utf-8")

curated = []
for sid, name, label, years in [
    ("IEA2025", "IEA 2025", "IEA 2025", [2024, 2030, 2035]),
    ("GARTNER2026", "Gartner 2026", "Gartner 2026", [2025, 2026, 2030]),
]:
    d = m[(m.indicator == "data_centre_electricity") & (m.region == "World")
          & (m.source_id == sid) & m.year_num.isin(years)]
    for _, r in d.iterrows():
        curated.append({"series_group": "World data-centre electricity",
                        "series": label, "year_label": str(int(r.year_num)),
                        "year_num": int(r.year_num), "value": r.value,
                        "value_low": r.value_low, "value_high": r.value_high,
                        "unit": r.unit, "kind": r.kind, "source_id": sid})
for ind, label, color in [
    ("ai_optimized_server_electricity", "AI-optimised servers", "ai"),
    ("conventional_server_electricity", "Conventional servers", "conv"),
]:
    d = m[(m.indicator == ind) & (m.source_id == "GARTNER2026")]
    for _, r in d.iterrows():
        curated.append({"series_group": "Server electricity", "series": label,
                        "year_label": str(int(r.year_num)), "year_num": int(r.year_num),
                        "value": r.value, "value_low": r.value_low,
                        "value_high": r.value_high, "unit": r.unit,
                        "kind": r.kind, "source_id": "GARTNER2026"})
pd.DataFrame(curated).to_csv(OUT / "ls_macro_curated.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 15–16. daily-use profiles
# --------------------------------------------------------------------------- #
PROFILES = [
    ("Occasional chat", "5 chat", {"chat_short": 5}),
    ("Daily chat", "20 chat + 3 reasoning", {"chat_short": 20, "chat_reasoning": 3}),
    ("Knowledge work", "30 chat + 10 reasoning + 5 long docs",
     {"chat_short": 30, "chat_reasoning": 10, "long_document": 5}),
    ("Calculator default",
     "20 chat + 3 reasoning + 1 long doc + 1 agent + 2 images",
     {"chat_short": 20, "chat_reasoning": 3, "long_document": 1,
      "agentic_task": 1, "image_generation": 2}),
    ("Image & video", "20 chat + 20 images + 2 videos",
     {"chat_short": 20, "image_generation": 20, "video_generation": 2}),
    ("Agent-assisted dev", "20 chat + 10 agent tasks",
     {"chat_short": 20, "agentic_task": 10}),
]
DC_2026 = 565.0
prow = []
ptot = []
for pi, (pname, pdesc, counts) in enumerate(PROFILES, start=1):
    wh = sum(n * float(central.loc[t]) for t, n in counts.items())
    lo = sum(n * float(D_idx.loc[t, "low_wh"]) for t, n in counts.items())
    hi = sum(n * float(D_idx.loc[t, "high_wh"]) for t, n in counts.items())
    gw = wh / 24
    twh = wh * 0.365
    ptot.append({"profile": pname, "profile_order": pi, "profile_description": pdesc,
                 "wh_day_person": wh, "gw_at_1e9": gw, "twh_yr_at_1e9": twh,
                 "share_of_2026_dc_pct": 100 * twh / DC_2026,
                 "low_wh_day_person": lo, "high_wh_day_person": hi})
    for t, n in counts.items():
        comp = n * float(central.loc[t])
        prow.append({"profile": pname, "profile_order": pi,
                     "profile_description": pdesc, "task_id": t,
                     "task_label": D_idx.loc[t, "label"], "family": D_idx.loc[t, "family"],
                     "count": n, "wh_day_component": comp,
                     "gw_component": comp / 24, "twh_yr_component": comp * 0.365,
                     "component_share_pct": 100 * comp / wh,
                     "profile_total_wh_day": wh, "profile_total_gw": gw,
                     "profile_total_twh_yr": twh,
                     "share_of_2026_dc_pct": 100 * twh / DC_2026})
pd.DataFrame(prow).to_csv(OUT / "ls_profiles.csv", index=False, encoding="utf-8")
pd.DataFrame(ptot).to_csv(OUT / "ls_profiles_total.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 17. sensitivity to F and PUE
# --------------------------------------------------------------------------- #
def factor_for(row, f_accel=1.72, pue_ref=1.13):
    if pd.isna(row["energy_wh"]) and pd.isna(row["energy_wh_low"]):
        return np.nan
    if row["method"] == "measured_gpu_x2_heuristic":
        return 1.0
    if row["incl_accelerator"] == "yes" and row["incl_host"] == "no":
        return f_accel
    if row["incl_host"] in ("yes", "approx") and row["incl_overhead_pue"] == "no":
        return pue_ref
    return 1.0


def recompute(est, f_accel, pue_ref):
    out = {}
    for tid, grp in est.groupby("task"):
        grp = grp.dropna(subset=["energy_wh"]).copy()
        ref = grp[grp.is_ref]
        if ref.empty:
            continue
        f = ref.apply(lambda r: factor_for(r, f_accel, pue_ref), axis=1)
        out[tid] = float(np.median(ref.energy_wh * f))
    return out


SCENARIOS = [
    ("Baseline (F=1.72, PUE=1.13)", 1.72, 1.13),
    ("F = 2.0", 2.0, 1.13),
    ("PUE = 1.09", 1.72, 1.09),
    ("PUE = 1.27", 1.72, 1.27),
    ("No harmonization", 1.0, 1.0),
]
base = recompute(E, 1.72, 1.13)
srows = []
for si, (name, fa, pu) in enumerate(SCENARIOS):
    alt = recompute(E, fa, pu)
    for t, v in alt.items():
        srows.append({"task_id": t, "task_label": D_idx.loc[t, "label"],
                      "scenario": name, "scenario_order": si,
                      "is_baseline": "Yes" if si == 0 else "No",
                      "central_recomputed_wh": v,
                      "change_pct": 100 * (v - base[t]) / base[t]})
pd.DataFrame(srows).to_csv(OUT / "ls_sensitivity.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 18. QA checks
# --------------------------------------------------------------------------- #
valid = E.dropna(subset=["energy_wh", "harmonization_factor", "energy_wh_harmonized"])
_iv = E.dropna(subset=["energy_wh"])
qa = [
    ("Rows", len(E)),
    ("Unique estimate_id", int(E.estimate_id.is_unique)),
    ("Source IDs resolve", int(set(E.source_id) <= set(S.source_id))),
    ("Task IDs resolve", int(set(E.task) <= set(T.task_id))),
    ("Estimates with an energy value", int(E.energy_wh.notna().sum())),
    ("Reference-set rows", int(E.is_ref.sum())),
    ("Reference rows equal task_defaults n",
     int(int(E.is_ref.sum()) == int(D.n_estimates.sum()))),
    ("Interval contains point", int(
        ((_iv.energy_wh_low.isna()) | (_iv.energy_wh_low <= _iv.energy_wh + 1e-12)).all()
        and ((_iv.energy_wh_high.isna()) | (_iv.energy_wh <= _iv.energy_wh_high + 1e-12)).all())),
    ("Harmonized = energy x factor", int(np.allclose(
        valid.energy_wh * valid.harmonization_factor,
        valid.energy_wh_harmonized, rtol=1e-5, atol=1e-9))),
    ("Pending verification", int((E.verification != "human_verified").sum())),
]
pd.DataFrame(qa, columns=["check", "value"]).to_csv(
    OUT / "ls_qa.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 19. KPI scorecard row
# --------------------------------------------------------------------------- #
pc = E[(E.task == "chat_short") & E.energy_wh_harmonized.notna()]
refc = pc[pc.is_ref]
prod_ids = ["TWE0001", "TWE0003", "TWE0004", "TWE0007", "TWE0038"]
prod5 = pc[pc.estimate_id.isin(prod_ids)]
four = E[(E.incl_accelerator == "yes")
         & (E.incl_host.isin(["yes", "approx"]))
         & (E.incl_idle.isin(["yes", "approx"]))
         & (E.incl_overhead_pue.isin(["yes", "approx"]))]
kpi = {
    "n_estimates": len(E),
    "n_sources": E.source_id.nunique(),
    "n_tasks": E.task.nunique(),
    "n_reference_values": len(D),
    "chat_short_wh": float(central.loc["chat_short"]),
    "agent_task_wh": float(central.loc["agentic_task"]),
    "coding_day_wh": float(central.loc["agentic_coding_day"]),
    "chat_spread_x": float(pc.energy_wh_harmonized.max() / pc.energy_wh_harmonized.min()),
    "reference_spread_x": float(refc.energy_wh_harmonized.max() / refc.energy_wh_harmonized.min()),
    "production5_spread_x": float(prod5.energy_wh_harmonized.max() / prod5.energy_wh_harmonized.min()),
    "orders_of_magnitude": float(np.log10(
        central.loc["agentic_coding_day"] / central.loc["text_classification"])),
    "boundary_full_rows": int(len(four)),
    "boundary_full_sources": int(four.source_id.nunique()),
    "single_source_reference_values": int((D.n_sources == 1).sum()),
    "largest_share_source_pct": float(100 * E.source_id.value_counts().iloc[0] / len(E)),
}
pd.DataFrame([kpi]).to_csv(OUT / "ls_kpis.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# 20. data dictionary
# --------------------------------------------------------------------------- #
dd = [
    ("ls_estimates.csv", "one row per published estimate", "Use for evidence, method, boundary, token and harmonization charts"),
    ("ls_ladder.csv", "one row per task", "Energy ladder bar + range table"),
    ("ls_spread.csv", "three scopes of short-chat evidence", "Spread decomposition bar"),
    ("ls_chat_harmonization.csv", "one row per short-chat estimate", "Before/after harmonization grouped bar"),
    ("ls_sources.csv", "one row per source x family", "Who supplies the evidence (stacked bar)"),
    ("ls_method.csv", "one row per method", "Methods used (bar)"),
    ("ls_boundary.csv", "one row per component x state", "Boundary completeness (stacked bar)"),
    ("ls_coverage.csv", "one row per task", "Evidence thinness (scatter)"),
    ("ls_prompt_reasoning.csv", "one row per prompt size", "Prompt length and reasoning (line)"),
    ("ls_token_factors.csv", "one row per token factor", "Wh per million tokens (bar)"),
    ("ls_carbon_focus.csv", "task x 7 focus grids", "Carbon bar/heatmap"),
    ("ls_carbon_geo.csv", "task x 212 countries", "Filled geo map"),
    ("ls_equivalents.csv", "task x equivalent", "Everyday equivalents (heatmap/table)"),
    ("ls_macro.csv", "full macro table", "Macro reference"),
    ("ls_macro_curated.csv", "curated macro series", "Grid-scale line/column charts"),
    ("ls_profiles.csv", "profile x task components", "Daily-use stacked bar"),
    ("ls_profiles_total.csv", "one row per profile", "Profile scorecards"),
    ("ls_sensitivity.csv", "task x scenario", "Parameter sensitivity"),
    ("ls_qa.csv", "one row per check", "Integrity scorecard/table"),
    ("ls_kpis.csv", "one row", "KPI scorecards"),
]
pd.DataFrame(dd, columns=["file", "grain", "use"]).to_csv(
    OUT / "ls_data_dictionary.csv", index=False, encoding="utf-8")

# --------------------------------------------------------------------------- #
# Excel workbook (one sheet per table) for a one-step Google Sheets import
# --------------------------------------------------------------------------- #
XLSX = HERE / "TokWatt_Looker_Data.xlsx"
with pd.ExcelWriter(XLSX, engine="openpyxl") as xw:
    for csv in sorted(OUT.glob("ls_*.csv")):
        sheet = csv.stem[:31]
        pd.read_csv(csv).to_excel(xw, sheet_name=sheet, index=False)

# --------------------------------------------------------------------------- #
# Manifest
# --------------------------------------------------------------------------- #
print(f"Data directory : {DATA}")
print(f"Output         : {OUT}")
print(f"Workbook       : {XLSX}")
print()
for csv in sorted(OUT.glob("ls_*.csv")):
    df = pd.read_csv(csv)
    print(f"{csv.name:32s} {len(df):5d} rows  {len(df.columns):2d} cols")
print(f"\nKPI snapshot: {kpi}")
