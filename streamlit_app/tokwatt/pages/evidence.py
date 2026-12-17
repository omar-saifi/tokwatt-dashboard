"""Page 2 — who produced the evidence, how, and with which boundary."""
from __future__ import annotations

import streamlit as st

from .. import ui


def render(bundle: dict) -> None:
    E, D = bundle["E"], bundle["D"]
    by_src, cov, boundary = bundle["by_src"], bundle["cov"], bundle["boundary"]

    peer = int(E.groupby("source_id").peer_reviewed_bool.first().sum())
    prop = int((E.model_access == "proprietary").sum())
    top_share = 100 * E.source_id.value_counts().iloc[0] / len(E)
    top_src = E.source_id.value_counts().index[0]
    top_name = E.loc[E.source_id == top_src, "source_name"].iloc[0]

    st.markdown(
        '<div class="tw-hero"><div class="tw-kicker">02 / Evidence base</div>'
        '<div class="tw-h1" style="font-size:2rem">What we actually know</div>'
        '<div class="tw-lede">Before comparing energy, look at the shape of the evidence: '
        'who produced it, with which method, for which tasks. TokWatt is a curated selection, '
        'so its imbalances are part of the story rather than a defect to hide.</div></div>',
        unsafe_allow_html=True,
    )

    st.write("")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Reference-set rows", f"{int(E.is_ref.sum())}",
              help="Rows used to derive the 19 task reference values.")
    c2.metric("Largest single source", f"{top_share:.0f}%",
              help=f"{top_name} supplies {int(E.source_id.value_counts().iloc[0])} of {len(E)} rows.")
    c3.metric("Peer-reviewed sources", f"{peer} of {E.source_id.nunique()}",
              help="Among sources that contribute rows.")
    c4.metric("Proprietary models", f"{prop} of {len(E)} rows",
              help="Rows whose model weights are not open.")

    # ------------------------------------------------------------------ sources
    ui.section("01 / Who supplies the evidence",
               "One study carries two thirds of the database")
    left, right = st.columns([0.56, 0.44], gap="large")
    with left:
        ui.show(ui.sources_bar(by_src))
    with right:
        st.write("")
        ui.show(ui.method_bar(E))
        ui.note("Methods are not a quality ranking: they reflect what could be measured. "
                "A modelled value can be more careful than a disclosed one, and vice versa.")
        st.write("")
        ui.show(ui.access_donut(E))
        ui.note("The overall split is almost even (69 open-weight vs 65 proprietary), but it "
                "is not even across tasks: every agentic and very-long-input row is proprietary, "
                "as are 74% of reasoning rows &mdash; the tasks with the largest footprints.")

    # ------------------------------------------------------------------ coverage
    ui.section("02 / How thin is the evidence?",
               "Coverage collapses exactly where the tasks are new")
    ui.show(ui.coverage_scatter(cov))
    ui.note("This is the bubble technique: x = estimates, y = sources, bubble size = "
            "reference rows, colour = task family. Four variables, one readable panel.")
    with_ref = cov[cov.n_ref > 0]
    single = with_ref[with_ref.single_source].label.tolist()
    ui.note(f"{len(single)} of {len(with_ref)} task reference values rest on a single source "
            f"({', '.join(single[:4])}{'...' if len(single) > 4 else ''}). The remaining task, "
            f"AI-generated search answer, has no energy value at all. For single-source tasks "
            "the reference value is indicative, not settled.")

    # ------------------------------------------------------------------ boundary
    ui.section("03 / What is inside the number?",
               "The boundary is reported unevenly")
    left, right = st.columns([0.58, 0.42], gap="large")
    with left:
        ui.show(ui.boundary_bar(boundary))
    with right:
        st.write("")
        iv = E[E.energy_wh.notna()]
        no_idle = int((iv.incl_idle == "yes").sum())
        no_emb = int((iv.incl_embodied == "yes").sum())
        four = int((iv.operational_count == 4).sum())
        four_src = int(iv.loc[iv.operational_count == 4, "source_id"].nunique())
        idle_word = "estimate" if no_idle == 1 else "estimates"
        st.markdown(
            f"""
            <div class="tw-callout">
              <b>Accelerators</b> are counted in 127 of {len(iv)} rows, the <b>host server</b>
              in 112 and <b>facility overhead</b> in 94.
              <br><br>
              <b>Idle capacity</b> is fully counted in {no_idle} {idle_word}; <b>embodied
              hardware</b> in {no_emb} of them. Only <b>{four} rows from {four_src} sources</b>
              cover all four operational components, at least approximately.
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        ui.note("This is why the harmonization target is <b>accelerators + host + facility "
                "overhead</b>. It is the widest boundary that a useful number of sources report.")

    # ------------------------------------------------------------------ methods x energy
    ui.section("04 / Method and magnitude",
               "Measured and modelled values describe different systems")
    ui.show(ui.method_scatter(E))
    ui.note("Measured rows cluster at the low end because they tend to describe small open "
            "models in optimized serving stacks; modelled rows reach higher because they "
            "include frontier assumptions and agentic token budgets.")

    # ------------------------------------------------------------------ explorer
    ui.section("05 / Explore the 134 rows",
               "Filter, sort and download the evidence")
    with st.sidebar:
        st.markdown("### Row filters")
        fams = st.multiselect("Task family", ui.FAM_ORDER,
                              format_func=lambda f: ui.FAM_LABEL.get(f, f),
                              default=ui.FAM_ORDER, key="ev_fam")
        srcs = st.multiselect("Source", sorted(E.source_name.unique()),
                              default=[], key="ev_src",
                              placeholder="All sources")
        ref_only = st.toggle("Reference set only", value=False, key="ev_ref")

    d = E[E.family.isin(fams)]
    if srcs:
        d = d[d.source_name.isin(srcs)]
    if ref_only:
        d = d[d.is_ref]

    cols = {
        "estimate_id": "ID", "source_name": "Source", "label": "Task", "model": "Model",
        "method_label": "Method", "energy_wh": "Published Wh",
        "energy_wh_harmonized": "Harmonized Wh", "harmonization_factor": "x factor",
        "energy_wh_low": "Low Wh", "energy_wh_high": "High Wh",
        "incl_accelerator": "Accel.", "incl_host": "Host", "incl_idle": "Idle",
        "incl_overhead_pue": "PUE", "incl_embodied": "Embodied",
        "tokens_in": "Tokens in", "tokens_out": "Tokens out",
        "in_reference_set": "Ref.",
    }
    t = d[list(cols)].rename(columns=cols).sort_values("Harmonized Wh", ascending=False)
    st.dataframe(
        t, width="stretch", hide_index=True, height=430,
        column_config={
            "Published Wh": st.column_config.NumberColumn(format="%.4g"),
            "Harmonized Wh": st.column_config.NumberColumn(format="%.4g"),
            "Low Wh": st.column_config.NumberColumn(format="%.4g"),
            "High Wh": st.column_config.NumberColumn(format="%.4g"),
            "x factor": st.column_config.NumberColumn(format="%.2f"),
            "Tokens in": st.column_config.NumberColumn(format="%d"),
            "Tokens out": st.column_config.NumberColumn(format="%d"),
        },
    )
    st.download_button(
        "Download this view as CSV", t.to_csv(index=False).encode("utf-8"),
        file_name="tokwatt_estimates.csv", mime="text/csv",
    )
    st.caption(f"{len(t)} of {len(E)} rows shown. Blank energy values are kept in the "
               "database because they still document a source's boundary.")
