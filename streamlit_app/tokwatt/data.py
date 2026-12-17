"""Data layer for the TokWatt Streamlit dashboard.

Everything is derived from the released TokWatt v0.1.0 CSVs at read time, so the
dashboard and the notebook can never drift apart. The only file that knows where
the data lives is this one.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = APP_DIR.parents[1]

DATA_CANDIDATES = [
    os.environ.get("TOKWATT_DATA"),
    PROJECT_ROOT / "repo" / "data",
    PROJECT_ROOT / "data",
    Path.cwd() / "repo" / "data",
    Path.cwd() / "data",
]

FAMILIES = ["text", "image", "video", "agentic", "classic", "other"]
METHOD_ORDER = [
    "modeled",
    "measured",
    "measured_gpu_x2_heuristic",
    "estimated_from_tokens",
    "disclosed",
    "lca",
    "secondary_report",
]
METHOD_LABEL = {
    "modeled": "Modeled",
    "measured": "Measured",
    "measured_gpu_x2_heuristic": "Measured GPU x2",
    "estimated_from_tokens": "From token logs",
    "disclosed": "Disclosed",
    "lca": "LCA",
    "secondary_report": "Secondary report",
}

# The paper's harmonization parameters.
F_DEFAULT = 1.72
PUE_DEFAULT = 1.13

# 2026 world data-centre electricity demand used as the denominator (IEA 2025).
DC_2026_TWH = 565.0


def data_dir() -> Path:
    for cand in DATA_CANDIDATES:
        if cand and (Path(cand) / "estimates.csv").exists():
            return Path(cand)
    for root in (PROJECT_ROOT, Path.cwd()):
        hit = next(iter(sorted(root.rglob("estimates.csv"))), None)
        if hit:
            return hit.parent
    raise FileNotFoundError(
        "TokWatt CSVs not found. Run from the project folder or set TOKWATT_DATA."
    )


def _num(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    for c in cols:
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


@st.cache_data(show_spinner="Loading the TokWatt database...")
def load_bundle() -> dict[str, pd.DataFrame | Path]:
    src = data_dir()
    E = pd.read_csv(src / "estimates.csv", dtype={"in_reference_set": str})
    S = pd.read_csv(src / "sources.csv")
    T = pd.read_csv(src / "tasks.csv")
    D = pd.read_csv(src / "task_defaults.csv")
    K = pd.read_csv(src / "token_factors.csv")
    M = pd.read_csv(src / "macro.csv")
    G = pd.read_csv(src / "grid_carbon.csv")
    Q = pd.read_csv(src / "equivalents.csv")
    B = pd.read_csv(src / "boundary_components.csv")

    E = _num(E, ["energy_wh", "energy_wh_low", "energy_wh_high", "energy_wh_sd",
                 "harmonization_factor", "energy_wh_harmonized", "tokens_in",
                 "tokens_out", "co2e_g", "water_ml"])
    D = _num(D, ["central_wh", "low_wh", "high_wh", "geomean_wh",
                 "median_all_rows_wh", "n_estimates", "n_sources", "n_all_rows"])
    K = _num(K, ["wh_per_million_tokens"])
    M = _num(M, ["year", "value", "value_low", "value_high"])
    Q = _num(Q, ["energy_wh"])
    G = _num(G, ["carbon_intensity_gco2e_per_kwh"])

    E = E.merge(
        S[["source_id", "short_name", "source_type", "peer_reviewed", "year"]]
        .rename(columns={"year": "source_year"}),
        on="source_id", how="left",
    )
    E = E.merge(T[["task_id", "family", "label"]], left_on="task", right_on="task_id", how="left")
    E["family"] = E["family"].fillna("other")
    E["label"] = E["label"].fillna(E["task"])
    E["is_ref"] = E["in_reference_set"].astype(str).str.upper().eq("TRUE")
    E["source_name"] = E["short_name"].fillna(E["source_id"])
    E["method_label"] = E["method"].map(METHOD_LABEL).fillna(E["method"])
    E["family_order"] = E["family"].map({f: i for i, f in enumerate(FAMILIES)}).fillna(99).astype(int)
    E["source_type_label"] = (E["source_type"].astype(str)
                              .str.replace("_", " ").str.capitalize())
    E["peer_reviewed_bool"] = E["peer_reviewed"].astype(str).str.lower().isin(["yes", "true", "1"])

    p, sd, f = E.energy_wh, E.energy_wh_sd, E.harmonization_factor
    lo = E.energy_wh_low.copy()
    hi = E.energy_wh_high.copy()
    lo = lo.where(lo.notna(), np.where(sd.notna(), (p - sd).clip(lower=0), p))
    hi = hi.where(hi.notna(), np.where(sd.notna(), p + sd, p))
    E["low_h"] = lo * f
    E["high_h"] = hi * f
    E["tokens"] = E.tokens_in.fillna(0) + E.tokens_out.fillna(0)
    E["data_year"] = E.data_period.astype(str).str.extract(r"(20\d{2})").astype(float)
    E["operational_count"] = sum(
        E[c].isin(["yes", "approx"]).astype(int)
        for c in ["incl_accelerator", "incl_host", "incl_idle", "incl_overhead_pue"]
    )
    E["is_production"] = E.estimate_id.isin(["TWE0001", "TWE0003", "TWE0004", "TWE0007", "TWE0038"])

    chat_base = float(D.loc[D.task_id == "chat_short", "central_wh"].iloc[0])
    D["x_short_chat"] = D.central_wh / chat_base
    D["high_low_ratio"] = D.high_wh / D.low_wh
    D["short_label"] = D.label.str.replace(" (~10k tokens in)", "", regex=False)
    D["family_order"] = D.family.map({f: i for i, f in enumerate(FAMILIES)}).fillna(99).astype(int)
    D["log10_central"] = np.log10(D.central_wh)

    # Evidence coverage per task.
    cov = (E.groupby(["task", "label", "family"], as_index=False)
             .agg(n_rows=("estimate_id", "size"),
                  n_with_energy=("energy_wh", "count"),
                  n_sources=("source_id", "nunique"),
                  n_ref=("is_ref", "sum")))
    cov["family_order"] = cov.family.map({f: i for i, f in enumerate(FAMILIES)}).fillna(99).astype(int)
    cov["single_source"] = cov.n_sources.eq(1)
    cov = cov.sort_values(["family_order", "n_rows"])

    # Sources x family for the stacked bar.
    by_src = (E.groupby(["source_id", "source_name", "family"], as_index=False)
                .size().rename(columns={"size": "n"}))
    order = E.groupby("source_id").size().sort_values(ascending=False).index.tolist()
    by_src["source_order"] = by_src.source_id.map({s: i for i, s in enumerate(order)})
    by_src["source_total"] = by_src.source_id.map(E.source_id.value_counts())

    # Boundary completeness (share of rows with an energy value).
    Eb = E.dropna(subset=["energy_wh"])
    comps = {
        "incl_accelerator": "Accelerators",
        "incl_host": "Host server",
        "incl_idle": "Idle capacity",
        "incl_overhead_pue": "Facility overhead (PUE)",
        "incl_embodied": "Hardware manufacturing",
    }
    rows = []
    for i, (col, lab) in enumerate(comps.items(), start=1):
        vc = Eb[col].value_counts()
        for st_name in ["yes", "approx", "partial", "no", "unknown"]:
            n = int(vc.get(st_name, 0))
            rows.append({"component": lab, "component_order": i, "state": st_name,
                         "n": n, "share": 100 * n / len(Eb)})
    boundary = pd.DataFrame(rows)

    # Macro series.
    M["year_label"] = M.year.astype(str)
    M["indicator_label"] = (M.indicator.str.replace("_", " ")
                            .str.replace("data centre", "data-centre"))
    M["source_name"] = M.source_id

    return {
        "dir": src, "E": E, "S": S, "T": T, "D": D, "K": K,
        "M": M, "G": G, "Q": Q, "B": B,
        "cov": cov, "by_src": by_src, "boundary": boundary,
        "chat_base": chat_base,
    }


# --------------------------------------------------------------------------- #
# Live recomputation
# --------------------------------------------------------------------------- #
def harmonization_factor(df: pd.DataFrame, f_accel: float = F_DEFAULT,
                         pue_ref: float = PUE_DEFAULT) -> pd.Series:
    """Mirror of scripts/build.py::factor_for, applied to a whole frame."""
    f = pd.Series(1.0, index=df.index)
    gpu2 = df.method.eq("measured_gpu_x2_heuristic")
    accel_only = df.incl_accelerator.eq("yes") & df.incl_host.eq("no")
    host_no_pue = df.incl_host.isin(["yes", "approx"]) & df.incl_overhead_pue.eq("no")
    f = f.mask(accel_only, f_accel)
    f = f.mask(host_no_pue & ~accel_only, pue_ref)
    f = f.mask(gpu2, 1.0)
    f = f.where(df.energy_wh.notna() | df.energy_wh_low.notna())
    return f


def recompute_defaults(E: pd.DataFrame, f_accel: float = F_DEFAULT,
                       pue_ref: float = PUE_DEFAULT) -> pd.DataFrame:
    """Recompute one central value + interval per task from the raw rows."""
    out = []
    for tid, g in E.groupby("task"):
        g = g.dropna(subset=["energy_wh"])
        if g.empty:
            continue
        ref = g[g.is_ref]
        if ref.empty:
            continue
        f = harmonization_factor(ref, f_accel, pue_ref)
        p, sd = ref.energy_wh, ref.energy_wh_sd
        lo = ref.energy_wh_low.where(ref.energy_wh_low.notna(),
                                     np.where(sd.notna(), (p - sd).clip(lower=0), p))
        hi = ref.energy_wh_high.where(ref.energy_wh_high.notna(),
                                      np.where(sd.notna(), p + sd, p))
        out.append({
            "task_id": tid,
            "central": float(np.median(p * f)),
            "low": float((lo * f).min()),
            "high": float((hi * f).max()),
            "n": int(len(ref)),
            "n_sources": int(ref.source_id.nunique()),
        })
    return pd.DataFrame(out)


# --------------------------------------------------------------------------- #
# Scaling identities
# --------------------------------------------------------------------------- #
def scale_up(wh_per_person_day: float, people: float = 1e9) -> dict[str, float]:
    """TokWatt's exact identity: 24 Wh/person/day at 1e9 people == 1 GW."""
    gw = wh_per_person_day / 24 * people / 1e9
    twh = wh_per_person_day * 0.365 * people / 1e9
    return {"gw": gw, "twh_yr": twh, "share_dc": 100 * twh / DC_2026_TWH}


PRESET_PROFILES: dict[str, dict] = {
    "Occasional chat": {
        "description": "5 chat messages a day",
        "counts": {"chat_short": 5},
    },
    "Daily chat": {
        "description": "20 short chats + 3 reasoning answers",
        "counts": {"chat_short": 20, "chat_reasoning": 3},
    },
    "Knowledge work": {
        "description": "30 short chats + 10 reasoning answers + 5 long documents",
        "counts": {"chat_short": 30, "chat_reasoning": 10, "long_document": 5},
    },
    "Calculator default": {
        "description": "20 short chats, 3 reasoning answers, 1 long document, 1 agent task, 2 images",
        "counts": {"chat_short": 20, "chat_reasoning": 3, "long_document": 1,
                   "agentic_task": 1, "image_generation": 2},
    },
    "Image & video": {
        "description": "20 short chats + 20 images + 2 videos",
        "counts": {"chat_short": 20, "image_generation": 20, "video_generation": 2},
    },
    "Agent-assisted dev": {
        "description": "20 short chats + 10 agent tasks",
        "counts": {"chat_short": 20, "agentic_task": 10},
    },
}

PROFILE_TASKS = ["chat_short", "chat_reasoning", "long_document",
                 "agentic_task", "image_generation", "video_generation"]


def profile_frame(counts: dict[str, int], D: pd.DataFrame) -> pd.DataFrame:
    """Wh/day, GW at 1e9 people and TWh/yr for a mix of task counts."""
    idx = D.set_index("task_id")
    rows = []
    for tid, n in counts.items():
        if not n or tid not in idx.index:
            continue
        r = idx.loc[tid]
        wh = n * float(r.central_wh)
        rows.append({
            "task_id": tid, "task": r.label, "family": r.family, "count": int(n),
            "wh": wh, "low": n * float(r.low_wh), "high": n * float(r.high_wh),
        })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    total = df.wh.sum()
    df["share_pct"] = 100 * df.wh / total
    df.attrs["total_wh"] = total
    df.attrs["total_low"] = df.low.sum()
    df.attrs["total_high"] = df.high.sum()
    return df


PRESET_ORDER = list(PRESET_PROFILES)


def preset_summary(D: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, spec in PRESET_PROFILES.items():
        df = profile_frame(spec["counts"], D)
        total = df.attrs.get("total_wh", 0.0)
        sc = scale_up(total)
        rows.append({
            "profile": name, "description": spec["description"],
            "wh_day": total,
            "low": df.attrs.get("total_low", 0.0),
            "high": df.attrs.get("total_high", 0.0),
            "gw": sc["gw"], "twh_yr": sc["twh_yr"], "share_dc": sc["share_dc"],
        })
    out = pd.DataFrame(rows)
    out["order"] = range(len(out))
    return out


# --------------------------------------------------------------------------- #
# Carbon
# --------------------------------------------------------------------------- #
def carbon_frame(G: pd.DataFrame, D: pd.DataFrame) -> pd.DataFrame:
    idx = D.set_index("task_id")
    tasks = ["chat_short", "image_generation", "video_generation", "agentic_task"]
    rows = []
    for _, g in G.iterrows():
        for t in tasks:
            wh = float(idx.loc[t, "central_wh"])
            rows.append({
                "task_id": t, "task": idx.loc[t, "label"], "family": idx.loc[t, "family"],
                "country": g.region, "iso_code": g.iso_code, "year": g.year,
                "intensity": g.carbon_intensity_gco2e_per_kwh,
                "energy_wh": wh, "gco2e": wh / 1000 * g.carbon_intensity_gco2e_per_kwh,
            })
    df = pd.DataFrame(rows)
    df["log10_gco2e"] = np.log10(df.gco2e.where(df.gco2e > 0))
    return df


def country_intensity(G: pd.DataFrame) -> pd.Series:
    return G.set_index("region").carbon_intensity_gco2e_per_kwh
