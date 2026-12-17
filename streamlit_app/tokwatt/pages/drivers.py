"""Page 3 — the three levers inside a task: method, model size, tokens."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import ui


def render(bundle: dict) -> None:
    E, D, K = bundle["E"], bundle["D"], bundle["K"]

    st.markdown(
        '<div class="tw-hero"><div class="tw-kicker">03 / Drivers</div>'
        '<div class="tw-h1" style="font-size:2rem">What moves energy inside one task</div>'
        '<div class="tw-lede">Holding the task fixed still leaves a wide range. Three levers are '
        'visible in the data: <b>model size</b>, <b>prompt length and reasoning</b>, and '
        '<b>tokens processed</b>. The first two can be isolated; the third only partly '
        'explains the rest.</div></div>',
        unsafe_allow_html=True,
    )

    # ------------------------------------------------------------------ model size
    ui.section("01 / Model size",
               "The same task costs 4-6x more at full size than at nano",
               "Jegham et al. (2025) hold task, prompt and hardware fixed while the model "
               "changes, which makes the size effect directly comparable.")
    left, right = st.columns([0.62, 0.38], gap="large")
    with left:
        ui.show(ui.model_tier(E))
    with right:
        j = E[(E.source_id == "JEGHAM2025") & E.model.astype(str).str.startswith("GPT-4.1")]
        piv = j.pivot_table(index="task", columns="model", values="energy_wh_harmonized")
        piv = piv.reindex(["chat_short", "chat_medium", "long_document"]).dropna()
        ratio = (piv["GPT-4.1"] / piv["GPT-4.1 nano"]).round(1)
        st.write("")
        txt = " · ".join(f"{n}: **{v:.1f}x**" for n, v in
                         zip(["short", "medium", "long"], ratio.values))
        st.markdown(
            f"""
            <div class="tw-callout">
              <b>Full / nano ratio</b><br>{txt}<br><br>
              A frontier model is not simply "more expensive per token". At a fixed task it
              changes the number by roughly half an order of magnitude &mdash; enough to
              explain part of the spread between sources, not all of it.
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        tbl = pd.DataFrame({
            "Tier": ["nano", "mini", "full"],
            "Short chat (Wh)": [piv.loc["chat_short", f"GPT-4.1 {t}"] if t != "full"
                                else piv.loc["chat_short", "GPT-4.1"]
                                for t in ["nano", "mini", "full"]],
        })
        st.dataframe(tbl, hide_index=True, width="stretch",
                     column_config={"Short chat (Wh)": st.column_config.NumberColumn(format="%.3f")})

    # ------------------------------------------------------------------ prompt + reasoning
    ui.section("02 / Prompt length and reasoning",
               "Reasoning adds 2-3x at a matched prompt size")
    left, right = st.columns([0.62, 0.38], gap="large")
    with left:
        ui.show(ui.prompt_reasoning(E))
    with right:
        jj = E[E.source_id == "JEGHAM2025"]
        med = jj.pivot_table(index="prompt_size", columns="task",
                             values="energy_wh_harmonized", aggfunc="median")
        std_col = {"short": "chat_short", "medium": "chat_medium", "long": "long_document"}
        rows = []
        for s in ["short", "medium", "long"]:
            s_wh = float(med.loc[s, std_col[s]])
            r_wh = float(med.loc[s, "chat_reasoning"])
            rows.append({"Prompt": s.capitalize(), "Standard (Wh)": s_wh,
                         "Reasoning (Wh)": r_wh, "Premium": r_wh / s_wh})
        prem = pd.DataFrame(rows)
        st.write("")
        st.dataframe(
            prem, hide_index=True, width="stretch",
            column_config={
                "Standard (Wh)": st.column_config.NumberColumn(format="%.3g"),
                "Reasoning (Wh)": st.column_config.NumberColumn(format="%.3g"),
                "Premium": st.column_config.NumberColumn(format="%.1fx"),
            },
        )
        st.write("")
        ui.note("At a <b>matched</b> prompt size the reasoning premium is 2&ndash;3x. The ~14x gap "
                "between the two task reference values also includes the stronger models and "
                "longer prompts that reasoning is usually paired with.")

    # ------------------------------------------------------------------ tokens
    ui.section("03 / Tokens versus energy",
               "Tokens are a lower-bound predictor, not a conversion factor")
    with st.sidebar:
        st.markdown("### Scatter filters")
        fams = st.multiselect("Task family", ui.FAM_ORDER,
                              format_func=lambda f: ui.FAM_LABEL.get(f, f),
                              default=ui.FAM_ORDER, key="dr_fam")

    d = E[E.family.isin(fams)]
    if d.empty:
        st.info("Select at least one task family in the sidebar to plot tokens against energy.")
    else:
        fig, slope, r2, n = ui.tokens_scatter(d)
        c1, c2, c3 = st.columns(3)
        c1.metric("Rows with tokens and energy", f"{n}")
        c2.metric("Log-log slope", f"{slope:.2f}",
                  help="Energy proportional to tokens would be 1.0.")
        c3.metric("Log-log R-squared", f"{r2:.2f}",
                  help="Share of the variance in log energy explained by log tokens.")
        ui.show(fig)
    ui.note("If energy were simply proportional to tokens, a log-log plot would be a straight "
            "line with slope 1. It is not: at a given token count, models differ by an order of "
            "magnitude. Hardware, model size, batching and serving efficiency explain the rest.")

    # ------------------------------------------------------------------ per-million
    ui.section("04 / Energy per million tokens",
               "Output tokens cost ~5x fresh input; cache reads are assumed")
    ui.show(ui.token_factor_bar(K))
    ui.note("The agentic estimates are built from token logs and these factors. The cache-read "
            "ratio is the largest unknown: an agent re-reading its growing context can dominate "
            "the total, and almost no source discloses it.")
