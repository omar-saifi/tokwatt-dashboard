"""Page 5 — from one task to the grid, with a live usage-profile builder."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import ui
from ..data import DC_2026_TWH, preset_summary, profile_frame, scale_up

BUILD_TASKS = [
    ("chat_short", "Short chats"),
    ("chat_reasoning", "Reasoning"),
    ("long_document", "Long docs"),
    ("image_generation", "Images"),
    ("video_generation", "Videos"),
    ("agentic_task", "Agent tasks"),
]


def render(bundle: dict) -> None:
    D, M = bundle["D"], bundle["M"]

    st.markdown(
        '<div class="tw-hero"><div class="tw-kicker">05 / Scale</div>'
        '<div class="tw-h1" style="font-size:2rem">From one task to the grid</div>'
        '<div class="tw-lede">The database&rsquo;s scale-up identity is exact: '
        '<b>P[GW] = Wh per person per day / 24 &times; N / 10<sup>9</sup></b>, and '
        '<b>TWh/yr = 0.365 &times; Wh</b>. Every 24 Wh per person per day across one billion '
        'people is 1 GW of average demand &mdash; roughly one large nuclear reactor.</div></div>',
        unsafe_allow_html=True,
    )

    # ------------------------------------------------------------------ macro
    ui.section("01 / The macro context",
               "Data-centre demand is growing, and AI servers are the growth",
               "IEA and Gartner disagree on the level but agree on the direction. Error bars are "
               "the published ranges.")
    left, right = st.columns(2, gap="large")
    with left:
        ui.show(ui.macro_trajectory(M))
    with right:
        ui.show(ui.server_bar(M))

    # ------------------------------------------------------------------ presets
    ui.section("02 / Six daily-use profiles",
               "At one billion people, agents dominate the total")
    summary = preset_summary(D)
    ui.show(ui.profile_stack(D))
    st.dataframe(
        summary[["profile", "description", "wh_day", "gw", "twh_yr", "share_dc"]]
        .rename(columns={"profile": "Profile", "description": "A day of use",
                         "wh_day": "Wh / person / day", "gw": "GW at 1e9",
                         "twh_yr": "TWh / yr", "share_dc": "Share of 2026 DC"}),
        hide_index=True, width="stretch",
        column_config={
            "Wh / person / day": st.column_config.NumberColumn(format="%.0f"),
            "GW at 1e9": st.column_config.NumberColumn(format="%.1f"),
            "TWh / yr": st.column_config.NumberColumn(format="%.0f"),
            "Share of 2026 DC": st.column_config.ProgressColumn(
                format="%.1f%%", min_value=0, max_value=100),
        },
    )
    ui.note("A scenario, not a forecast: it excludes training, idle capacity, embodied energy "
            "and future efficiency gains.")

    # ------------------------------------------------------------------ builder
    ui.section("03 / Build your own day",
               "Change the mix and watch the grid number move",
               "Counts are per person per day. The calculation uses the harmonized reference "
               "value for each task and scales linearly to one billion people.")
    cols = st.columns(len(BUILD_TASKS))
    defaults = {"chat_short": 20, "chat_reasoning": 3, "long_document": 1,
                "image_generation": 2, "video_generation": 0, "agentic_task": 1}
    counts = {}
    for col, (tid, label) in zip(cols, BUILD_TASKS):
        counts[tid] = col.number_input(label, min_value=0, max_value=100, step=1,
                                       value=defaults[tid], key=f"build_{tid}")

    df = profile_frame({k: v for k, v in counts.items() if v}, D)
    if df.empty:
        st.info("Set at least one task above zero to compute a footprint.")
        return

    total = df.attrs["total_wh"]
    sc = scale_up(total)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Energy per person per day", f"{total:,.0f} Wh")
    c2.metric("Average draw at 1e9 people", f"{sc['gw']:,.1f} GW")
    c3.metric("Annual electricity at 1e9 people", f"{sc['twh_yr']:,.0f} TWh")
    c4.metric("Share of 2026 data-centre demand", f"{sc['share_dc']:,.0f}%")

    left, right = st.columns([0.52, 0.48], gap="large")
    with left:
        cmp = pd.concat(
            [summary[["profile", "twh_yr"]],
             pd.DataFrame([{"profile": "Your mix", "twh_yr": sc["twh_yr"]}])],
            ignore_index=True,
        ).sort_values("twh_yr")
        ui.show(ui.profile_compare(cmp, sc["twh_yr"]))
    with right:
        st.write("")
        st.dataframe(
            df[["task", "count", "wh", "share_pct"]]
            .rename(columns={"task": "Task", "count": "Count", "wh": "Wh / day",
                             "share_pct": "Share of your day"})
            .sort_values("Wh / day", ascending=False),
            hide_index=True, width="stretch",
            column_config={
                "Wh / day": st.column_config.NumberColumn(format="%.0f"),
                "Share of your day": st.column_config.ProgressColumn(
                    format="%.1f%%", min_value=0, max_value=100),
            },
        )
        top = df.sort_values("wh", ascending=False).iloc[0]
        st.markdown(
            f"""<div class="tw-callout" style="margin-top:.8rem">
            <b>{top["task"]}</b> is {top["share_pct"]:.0f}% of this day &mdash;
            {int(top["count"])} of them at {top["wh"] / top["count"]:,.3g} Wh each.
            </div>""",
            unsafe_allow_html=True,
        )

    si = summary.set_index("profile")
    worst = si.twh_yr.idxmax()
    st.caption(
        f"Reference: the heaviest preset ({worst}) is {si.loc[worst, 'twh_yr']:,.0f} TWh/yr "
        f"at one billion people, or {si.loc[worst, 'share_dc']:.0f}% of 2026 data-centre demand "
        f"({DC_2026_TWH:,.0f} TWh)."
    )
