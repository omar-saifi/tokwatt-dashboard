"""Page 6 — robustness, integrity checks and limitations."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .. import ui
from ..data import F_DEFAULT, PUE_DEFAULT, recompute_defaults


def _qa_table(E: pd.DataFrame, D: pd.DataFrame, S: pd.DataFrame,
              T: pd.DataFrame) -> pd.DataFrame:
    valid = E.dropna(subset=["energy_wh", "harmonization_factor", "energy_wh_harmonized"])
    iv = E.dropna(subset=["energy_wh"])
    checks = [
        ("Rows", len(E)),
        ("Unique estimate IDs", int(E.estimate_id.is_unique)),
        ("Source IDs resolve", int(set(E.source_id) <= set(S.source_id))),
        ("Task IDs resolve", int(set(E.task) <= set(T.task_id))),
        ("Rows with an energy value", int(E.energy_wh.notna().sum())),
        ("Reference-set rows", int(E.is_ref.sum())),
        ("Reference rows equal task_defaults n",
         int(int(E.is_ref.sum()) == int(D.n_estimates.sum()))),
        ("Reported interval contains the point", int(
            ((iv.energy_wh_low.isna()) | (iv.energy_wh_low <= iv.energy_wh + 1e-12)).all()
            and ((iv.energy_wh_high.isna()) | (iv.energy_wh <= iv.energy_wh_high + 1e-12)).all())),
        ("Harmonized = energy x factor", int(np.allclose(
            valid.energy_wh * valid.harmonization_factor, valid.energy_wh_harmonized,
            rtol=1e-5, atol=1e-9))),
        ("Rows pending human verification", int((E.verification != "human_verified").sum())),
    ]
    df = pd.DataFrame(checks, columns=["Check", "Value"])
    df["Status"] = np.where(
        df.Check.str.contains("pending"),
        df.Value.map(lambda v: "Review" if v else "Pass"),
        df.Value.map(lambda v: "Pass" if v else "Fail"),
    )
    return df


def _selftest(E: pd.DataFrame, D: pd.DataFrame) -> tuple[bool, float]:
    """Recompute every task default from the raw rows and compare."""
    rec = recompute_defaults(E).set_index("task_id")
    chk = D.set_index("task_id")[["central_wh"]].join(rec[["central"]], how="inner")
    diff = 100 * (chk.central - chk.central_wh) / chk.central_wh
    return bool(diff.abs().max() < 0.1), float(diff.abs().max())


def _live_change(baseline: pd.DataFrame, live: pd.DataFrame, D: pd.DataFrame) -> pd.DataFrame:
    m = baseline.merge(live, on="task_id", suffixes=("_base", "_live"))
    m = m.merge(D[["task_id", "label", "family"]], on="task_id", how="left")
    m["change_pct"] = 100 * (m.central_live - m.central_base) / m.central_base
    return m.sort_values("central_base")


def _lever_reach(E: pd.DataFrame) -> go.Figure:
    """How many rows each harmonization lever can touch at all."""
    low = lambda col: E[col].astype(str).str.strip().str.lower()
    f_rows = (low("incl_accelerator") == "yes") & (low("incl_host") == "no")
    pue_rows = (low("incl_host").isin(["yes", "approx"])) & (low("incl_overhead_pue") == "no")
    touch_f, touch_pue = int(f_rows.sum()), int(pue_rows.sum())
    untouched = int(len(E) - f_rows.sum() - pue_rows.sum())
    rows = [
        ("PUE \u00b7 server rows without overhead", touch_pue, "#e6a23c"),
        ("F \u00b7 accelerator-only rows", touch_f, "#2c7fb8"),
        ("Untouched \u00b7 already at target boundary", untouched, "#cfcfcf"),
    ]
    fig = go.Figure(go.Bar(
        x=[r[1] for r in rows], y=[r[0] for r in rows], orientation="h",
        marker_color=[r[2] for r in rows],
        text=[f"{r[1]} rows \u00b7 {r[1] / len(E):.0%}" for r in rows],
        textposition="outside", cliponaxis=False,
        hovertemplate="%{y}<br>%{x} of " + str(len(E)) + " rows<extra></extra>",
    ))
    fig.update_xaxes(title=f"Rows out of {len(E)}", range=[0, len(E) * 1.22])
    fig.update_yaxes(title="")
    return ui.style_fig(fig, height=210, legend=False, margin=dict(l=8, r=8, t=8, b=8))


def _change_bar(m: pd.DataFrame, f_accel: float, pue: float) -> go.Figure:
    d = m.sort_values("change_pct")
    colors = ["#d7301f" if v > 0.05 else ("#1b9e77" if v < -0.05 else "#bdbdbd")
              for v in d.change_pct]
    fig = go.Figure(go.Bar(
        x=d.change_pct, y=d.label, orientation="h", marker_color=colors,
        text=[f"{v:+.1f}%" for v in d.change_pct],
        textposition="outside", cliponaxis=False,
        customdata=np.stack([d.central_base, d.central_live], axis=-1),
        hovertemplate="%{y}<br>%{customdata[0]:.4g} to %{customdata[1]:.4g} Wh"
                      "<br>%{x:+.2f}%<extra></extra>",
    ))
    fig.add_vline(x=0, line_color=ui.INK, line_width=1)
    lim = max(2.0, float(d.change_pct.abs().max()) * 1.5)
    fig.update_xaxes(title=f"Change vs baseline (%) · F={f_accel:g}, PUE={pue:g}",
                     range=[-lim, lim])
    fig.update_yaxes(title="")
    return ui.style_fig(fig, height=max(320, 80 + 24 * len(d)), legend=False,
                        margin=dict(l=8, r=60, t=8, b=8))


def render(bundle: dict) -> None:
    E, D = bundle["E"], bundle["D"]

    st.markdown(
        '<div class="tw-hero"><div class="tw-kicker">06 / Robustness &amp; integrity</div>'
        '<div class="tw-h1" style="font-size:2rem">The parameters are not the uncertainty</div>'
        '<div class="tw-lede">The paper&rsquo;s key robustness claim is that changing the two '
        'harmonization parameters barely moves the reference values. This page reproduces the '
        'test from the raw rows: move F and PUE and watch every task recompute.</div></div>',
        unsafe_allow_html=True,
    )

    # ------------------------------------------------------------------ live controls
    with st.sidebar:
        st.markdown("### Harmonization")
        f_accel = st.slider("F: accelerator to full boundary", 1.00, 2.00,
                            float(F_DEFAULT), 0.01, key="rb_f",
                            help="1.72 is the Google 2025 production scaling. 2.0 is the MIT "
                                 "Technology Review doubling heuristic.")
        pue = st.slider("PUE: facility overhead", 1.00, 1.27, float(PUE_DEFAULT), 0.01,
                        key="rb_pue", help="1.13 is the median of Google 1.09, Azure 1.12, "
                                           "AWS 1.14 and DeepSeek 1.27.")

        def _reset() -> None:
            st.session_state.rb_f = float(F_DEFAULT)
            st.session_state.rb_pue = float(PUE_DEFAULT)

        st.button("Reset to paper defaults", on_click=_reset, width="stretch")
        st.caption("F only applies to rows that count accelerators but not the host. PUE only "
                   "applies to server-level rows without facility overhead.")

    base = recompute_defaults(E, F_DEFAULT, PUE_DEFAULT)
    live = recompute_defaults(E, f_accel, pue)
    m = _live_change(base, live, D)
    moved = int((m.change_pct.abs() > 0.05).sum())
    max_change = float(m.change_pct.abs().max())
    max_row = m.loc[m.change_pct.abs().idxmax()]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Tasks with a moved value", f"{moved} of {len(m)}")
    c2.metric("Largest change", f"{max_change:.1f}%",
              help=f"Driven by {max_row.label}." if moved else "No reference value moves.")
    c3.metric("F in use", f"{f_accel:.2f}")
    c4.metric("PUE in use", f"{pue:.2f}")

    ui.section("01 / Live recomputation",
               "Change a parameter and every reference value re-derives",
               "First, how far the levers can reach. Only rows that stop at the accelerator or "
               "at the server boundary are candidates for harmonization; everything else is "
               "already at the target.")
    ui.show(_lever_reach(E))

    if moved:
        ui.show(_change_bar(m, f_accel, pue))

    if moved == 0:
        st.markdown(
            """<div class="tw-callout"><b>Nothing moved.</b> Every reference value is the median
            of its reference set, and the median usually falls on a row that already reports the
            harmonization target. The parameters matter for individual rows; they do not
            reorder the ladder.</div>""",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"""<div class="tw-callout"><b>{moved} of {len(m)} tasks move.</b> The largest shift is
            {max_row.change_pct:+.1f}% for <b>{max_row.label}</b>, from
            {max_row.central_base:.3g} to {max_row.central_live:.3g} Wh. That is small next to the
            6&ndash;220x disagreement between sources.</div>""",
            unsafe_allow_html=True,
        )

    # ------------------------------------------------------------------ fixed scenarios
    ui.section("02 / The paper's scenario set",
               "Every parameter change stays inside ~12%")
    scenarios = {
        "F = 2.0": (2.0, PUE_DEFAULT),
        "PUE = 1.09": (F_DEFAULT, 1.09),
        "PUE = 1.27": (F_DEFAULT, 1.27),
        "No harmonization": (1.0, 1.0),
    }
    base_map = base.set_index("task_id").central
    rows = []
    for si, (name, (fa, pu)) in enumerate(scenarios.items(), start=1):
        alt = recompute_defaults(E, fa, pu).set_index("task_id").central
        for tid, v in alt.items():
            rows.append({"task_id": tid, "task": D.set_index("task_id").loc[tid, "label"],
                         "scenario": name, "scenario_order": si,
                         "change_pct": 100 * (v - base_map.loc[tid]) / base_map.loc[tid]})
    sens = pd.DataFrame(rows)
    ui.show(ui.sensitivity_heatmap(sens))
    peak = float(sens.change_pct.abs().max())
    ties = sens[sens.change_pct.abs() >= peak - 1e-9]
    n_tied = int(ties.task.nunique())
    scen_name = ties.scenario.iloc[0]
    scope = (f"shared by {n_tied} tasks" if n_tied > 1 else f"for {ties.task.iloc[0]}")
    ui.note(f"Largest move in this set: {peak:.1f}%, {scope}, under {scen_name}. Compare that "
            f"with the 6&ndash;220x spread between sources reporting the same task.")

    # ------------------------------------------------------------------ integrity
    ui.section("03 / Integrity checks",
               "A public table should be reproducible before it is visualised")
    ok, max_diff = _selftest(E, D)
    st.markdown(
        f"""<div class="tw-callout">
        Independent recomputation of all {len(D)} reference values from the raw estimates:
        <b>maximum deviation {max_diff:.3f}%</b> &mdash; {'pass' if ok else 'FAIL'}.
        The dashboard does not read <code>task_defaults.csv</code> as truth; it re-derives it.
        </div>""",
        unsafe_allow_html=True,
    )
    st.write("")
    st.dataframe(_qa_table(E, D, bundle["S"], bundle["T"]), hide_index=True,
                 width="stretch")
    st.caption("Two rows have no energy value; eight grid rows are regions without an ISO code. "
               "Both are documented in the data dictionary rather than silently dropped.")

    # ------------------------------------------------------------------ limits
    ui.section("04 / Limitations",
               "What would change these conclusions")
    left, right = st.columns(2, gap="large")
    left.markdown(
        "- **Curated, not systematic.** A selection of English-language, web-visible sources. "
        "Absence of a source is not evidence of absence.\n"
        "- **Boundary, not operating conditions.** Harmonization does not correct for "
        "utilization, batching, hardware generation, quantization or serving software.\n"
        "- **No idle and no embodied energy** in the target boundary, so values are lower than "
        "a full life-cycle footprint. Google attributes 10% of per-prompt energy to idle "
        "machines.\n"
    )
    right.markdown(
        "- **Agentic values are the thinnest.** They come from two individuals' logs and "
        "per-token factors; the cache-read ratio is assumed, not disclosed.\n"
        "- **Derived carbon is not reported carbon.** It uses annual average grid intensity and "
        "ignores time of day, PPA contracts and marginal emissions.\n"
        "- **Efficiency is a moving target.** Google reports a 33x reduction in median "
        "text-prompt energy in one year. Any forecast must state its efficiency assumption.\n"
    )

    st.write("")
    st.caption(
        "TokWatt v0.1.0 · CC BY 4.0 · github.com/AraoufBh/tokwatt · Bahi, A. (2026), "
        "arXiv:2610.39846 · grid carbon: Our World in Data / Ember."
    )
