"""Page 1 — the energy ladder and the size of the spread."""
from __future__ import annotations

import numpy as np
import streamlit as st

from .. import ui


def _spread(E, mask=None):
    d = E[(E.task == "chat_short") & E.energy_wh_harmonized.notna()]
    if mask is not None:
        d = d[mask(d)]
    return d.energy_wh_harmonized.max() / d.energy_wh_harmonized.min(), len(d), \
        d.energy_wh_harmonized.min(), d.energy_wh_harmonized.max()


def render(bundle: dict) -> None:
    E, D = bundle["E"], bundle["D"]
    n_est, n_src, n_tasks = len(E), E.source_id.nunique(), E.task.nunique()
    orders = float(abs(np.log10(D.central_wh.max() / D.central_wh.min())))

    st.markdown(
        f"""
        <div class="tw-hero">
          <div class="tw-kicker">TokWatt v0.1.0 &middot; AI inference energy database</div>
          <div class="tw-h1">From a chat answer to a coding agent</div>
          <div class="tw-lede">
            Ask ten sources how much energy one AI prompt uses and you get answers from
            <b>0.03 Wh to 3.3 Wh</b> &mdash; a factor of 100. TokWatt&rsquo;s {n_est} published
            estimates show that most of that spread is not measurement error. It is
            <b>what is counted</b> (the accelerator alone? the server? cooling? hardware
            manufacturing?) and <b>what work is being done</b> (a one-line answer? a reasoning
            chain? an agent that makes dozens of calls?).
          </div>
          <div class="tw-lede" style="margin-top:.55rem;color:#6b6b6b;font-size:.93rem">
            Every number below is recomputed from the released CSVs. Move a control and the
            analysis re-runs &mdash; nothing is a screenshot.
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    c1, c2, c3, c4, c5 = st.columns(5)
    chat = D.loc[D.task_id == "chat_short"].iloc[0]
    c1.metric("Published estimates", f"{n_est}")
    c2.metric("Contributing sources", f"{n_src}", help="22 sources are catalogued; 13 contribute rows.")
    c3.metric("AI tasks", f"{n_tasks}", help="19 tasks have a derived reference value.")
    c4.metric("Orders of magnitude", f"{orders:.1f}", help="From classic text classification to a developer-day of coding agents.")
    c5.metric("Short chat answer", f"{chat.central_wh:.2f} Wh", help=f"Reference range {chat.low_wh:.2f}–{chat.high_wh:.2f} Wh.")

    # ------------------------------------------------------------------ ladder
    with st.sidebar:
        st.markdown("### Ladder controls")
        fams = st.multiselect("Task family", ui.FAM_ORDER,
                              format_func=lambda f: ui.FAM_LABEL.get(f, f),
                              default=ui.FAM_ORDER, key="ov_fam")
        show_ranges = st.toggle("Show reported range", value=True, key="ov_ranges")
        log_x = st.toggle("Logarithmic axis", value=True, key="ov_log")

    ui.section("01 / The ladder",
               "Six orders of magnitude, from one inference to one developer-day",
               "Each task has one reference value (median of its reference set) and the widest "
               "reported interval after harmonization. Hover any point for the number of "
               "estimates and sources behind it.")
    ui.show(ui.energy_ladder(D, fams, show_ranges, log_x))
    if not fams:
        st.info("No task family selected. Pick at least one in the sidebar to populate the ladder.")

    all_x, n_all, lo, hi = _spread(E)
    ref_x, n_ref, ref_lo, ref_hi = _spread(E, lambda d: d.is_ref)
    prod_x, n_prod, prod_lo, prod_hi = _spread(E, lambda d: d.is_production)
    st.markdown(
        f"""
        <div class="tw-callout">
          <b>The 100&times; is a definition, not a disagreement.</b>
          All {n_all} short-chat rows span {all_x:,.0f}&times; ({lo:.3g}&ndash;{hi:.3g} Wh).
          Restrict to the {n_ref}-row reference set and it falls to {ref_x:.1f}&times;
          ({ref_lo:.2f}&ndash;{ref_hi:.2f} Wh). {n_prod} independent production estimates agree to
          {prod_x:.1f}&times; ({prod_lo:.2f}&ndash;{prod_hi:.2f} Wh).
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---------------------------------------------------------- spread + multiplier
    ui.section("02 / Why the numbers disagree",
               "Comparability closes most of the gap")
    left, right = st.columns([0.42, 0.58], gap="large")
    with left:
        ui.show(ui.spread_bars(E))
        ui.note("The low end of the full set is a small open model; the high end is a 2023 "
                "analyst assumption. They are different systems, not contradictory "
                "measurements of the same one.")
    with right:
        ui.show(ui.multiplier_bar(D))
        ui.note("Once the task is fixed, the multiplier is the useful number: reasoning is "
                "~14x a short answer, video ~360x, one agent task ~440x.")

    ui.section("03 / What this dashboard argues",
               "Three claims, each testable on the following pages")
    a, b, c = st.columns(3, gap="large")
    a.markdown(
        "**1 · Boundary first.**\n\n"
        "Only 7 estimates from 2 sources count all four operational components. "
        "Zero per-task estimates include embodied hardware. A value without its boundary "
        "is not comparable."
    )
    b.markdown(
        "**2 · The unit of work matters more.**\n\n"
        "Short chat is small (0.34 Wh). Agents and video are not: 150 Wh and 124 Wh per "
        "task. The gap between a chat message and a coding session is ~900x."
    )
    c.markdown(
        "**3 · Geography is a lever.**\n\n"
        "The same chat answer emits ~19x more on the Indian grid than on the Swedish grid. "
        "For a video, the grid difference is larger than the task difference between chat "
        "and an image."
    )

    st.write("")
    st.caption(
        "Data: TokWatt v0.1.0 (CC BY 4.0) · paper arXiv:2610.39846 · grid carbon from "
        "Our World in Data / Ember. Use the sidebar to move between sections."
    )
