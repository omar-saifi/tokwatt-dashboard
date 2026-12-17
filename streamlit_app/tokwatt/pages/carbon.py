"""Page 4 — carbon, grid intensity and everyday equivalents."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from .. import ui
from ..data import carbon_frame


EQ_UNITS = {
    "Full smartphone charge (22 Wh)": ("TWQ01", "charges"),
    "10 W LED bulb (10 Wh per hour)": ("TWQ04", "hours"),
    "Boiling one litre of water (93 Wh)": ("TWQ08", "litres"),
    "E-bike (15.5 Wh per km)": ("TWQ06", "km"),
    "Microwave at 1,000 W (17 Wh per min)": ("TWQ03", "minutes"),
}

EQ_TASKS = ["chat_short", "chat_reasoning", "long_document", "image_generation",
            "video_generation", "agentic_task", "agentic_coding_session",
            "agentic_coding_day"]

TASK_CHOICES = {
    "Short chat answer": "chat_short",
    "Generate one image": "image_generation",
    "Generate one short video": "video_generation",
    "One task delegated to an AI agent": "agentic_task",
}

COUNTRIES = ["Sweden", "France", "United States", "Germany", "China", "India", "World"]


def _equiv_chart(D: pd.DataFrame, Q: pd.DataFrame, eq_id: str, unit_word: str) -> go.Figure:
    ewh = float(Q.loc[Q.eq_id == eq_id, "energy_wh"].iloc[0])
    idx = D.set_index("task_id")
    rows = []
    for t in EQ_TASKS:
        if t not in idx.index:
            continue
        rows.append({"task": idx.loc[t, "label"], "wh": float(idx.loc[t, "central_wh"]),
                     "family": idx.loc[t, "family"]})
    d = pd.DataFrame(rows)
    d["value"] = d.wh / ewh
    d = d.sort_values("value")
    fig = go.Figure(go.Bar(
        x=d.value, y=d.task, orientation="h",
        marker_color=[ui.FAM_COLOR[f] for f in d.family],
        text=[f"{v:,.3g}" for v in d.value], textposition="outside", cliponaxis=False,
        customdata=np.stack([d.wh], axis=-1),
        hovertemplate="%{y}<br>%{x:,.3g} " + unit_word + "<br>%{customdata[0]:.3g} Wh"
                      "<extra></extra>",
    ))
    lo = np.log10(max(d.value.min(), 1e-4)) - 0.3
    hi = np.log10(max(d.value.max(), 1e-4)) + 0.8
    fig.update_xaxes(type="log", title=f"{unit_word.capitalize()} per task (log)",
                     range=[lo, hi])
    fig.update_yaxes(title="")
    return ui.style_fig(fig, height=400, legend=False, margin=dict(l=8, r=55, t=8, b=8))


def render(bundle: dict) -> None:
    E, D, G, Q = bundle["E"], bundle["D"], bundle["G"], bundle["Q"]
    carbon = carbon_frame(G, D)

    reported = int(E.co2e_g.notna().sum()) if "co2e_g" in E else 0
    n_countries = int(G.iso_code.notna().sum())

    st.markdown(
        '<div class="tw-hero"><div class="tw-kicker">04 / Carbon</div>'
        '<div class="tw-h1" style="font-size:2rem">The same task, a different grid</div>'
        '<div class="tw-lede">TokWatt reports CO<sub>2</sub>e for only a handful of estimates, so '
        'a global comparison cannot come from the reported column. It can be derived honestly: '
        '<b>gCO<sub>2</sub>e = Wh / 1000 &times; grid intensity</b>. This is an estimate, not a '
        'measurement &mdash; it assumes the average grid of a country and ignores time of day.</div></div>',
        unsafe_allow_html=True,
    )

    st.write("")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Country grids", f"{n_countries}",
              help="Country-level life-cycle intensities; eight regional aggregates are "
                   "stored separately.")
    c2.metric("Rows with reported CO2e", f"{reported}", help="Only these are measured, not derived.")
    chat = carbon[(carbon.task_id == "chat_short") & carbon.country.isin(COUNTRIES)]
    ratio = chat.gco2e.max() / chat.gco2e.min()
    c3.metric("Grid spread, short chat", f"{ratio:.0f}x",
              help="Highest vs lowest among the seven focus grids.")
    c4.metric("World average intensity", f"{carbon[carbon.country == 'World'].intensity.iloc[0]:,.0f} g/kWh")

    with st.sidebar:
        st.markdown("### Carbon controls")
        task_label = st.selectbox("Task", list(TASK_CHOICES), index=0, key="co_task")
        chosen = st.multiselect("Compare these grids", COUNTRIES, default=COUNTRIES, key="co_countries")
        unit_label = st.selectbox("Everyday unit", list(EQ_UNITS), index=0, key="co_unit")

    task_id = TASK_CHOICES[task_label]

    if not chosen:
        st.info("Choose at least one grid in the sidebar to compare carbon footprints.")
        return

    # ------------------------------------------------------------------ map
    ui.section("01 / The map",
               "Grid intensity, not the prompt, sets most of the carbon",
               "Colour is the derived footprint of the selected task on each country's average "
               "grid, on a log scale. The outline marks the grids you selected.")
    ui.show(ui.carbon_map(carbon, task_id, chosen))

    d = carbon[(carbon.task_id == task_id) & carbon.country.isin(chosen)]
    hi, lo = d.loc[d.gco2e.idxmax()], d.loc[d.gco2e.idxmin()]
    st.markdown(
        f"""<div class="tw-callout">
        One <b>{task_label.lower()}</b> emits <b>{ui.fmt_g(hi.gco2e)}</b> on the
        {hi.country} grid and <b>{ui.fmt_g(lo.gco2e)}</b> on the {lo.country} grid &mdash;
        <b>{hi.gco2e / lo.gco2e:.0f}&times;</b> difference for identical compute.
        </div>""",
        unsafe_allow_html=True,
    )

    # ------------------------------------------------------------------ bars + heatmap
    ui.section("02 / Grid by task",
               "Grid choice can matter more than the task")
    left, right = st.columns([0.44, 0.56], gap="large")
    with left:
        ui.show(ui.carbon_bars(carbon, task_id, chosen))
        ui.note("Bars are the selected task, sorted by footprint. Colour is grid intensity on a "
                "colour-blind-safe Cividis scale: light is low-carbon, dark is high-carbon.")
    with right:
        st.write("")
        ui.show(ui.carbon_heatmap(carbon, chosen))
        ui.note("Four tasks on the same axes. Moving from chat to an agent task multiplies the "
                "footprint by ~440x; moving from the Swedish to the Indian grid multiplies it "
                "by ~19x. For video, the grid term dominates the chat-to-image step.")

    # ------------------------------------------------------------------ equivalents
    ui.section("03 / Everyday equivalents",
               "What one task means in units people can picture")
    eq_id, unit_word = EQ_UNITS[unit_label]
    ui.show(_equiv_chart(D, Q, eq_id, unit_word))

    ewh = float(Q.loc[Q.eq_id == eq_id, "energy_wh"].iloc[0])
    rows = []
    for t in ["chat_short", "chat_reasoning", "image_generation",
              "video_generation", "agentic_task"]:
        wh = float(D.loc[D.task_id == t, "central_wh"].iloc[0])
        rows.append({"Task": D.loc[D.task_id == t, "label"].iloc[0],
                     "Energy (Wh)": wh, unit_word.capitalize(): wh / ewh})
    tdf = pd.DataFrame(rows)
    st.dataframe(
        tdf, hide_index=True, width="stretch",
        column_config={
            "Energy (Wh)": st.column_config.NumberColumn(format="%.4g"),
            unit_word.capitalize(): st.column_config.NumberColumn(format="%.4g"),
        },
    )
    st.caption("Equivalents are reference values from the database (EPA / EIA / physics "
               "assumptions); they are illustrations, not conversions between services.")
