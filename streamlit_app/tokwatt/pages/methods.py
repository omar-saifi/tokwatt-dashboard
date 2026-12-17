"""Page 7 — a compact gallery of visual methods."""
from __future__ import annotations

import streamlit as st

from .. import ui


def render(bundle: dict) -> None:
    E, by_src = bundle["E"], bundle["by_src"]

    st.markdown(
        '<div class="tw-hero"><div class="tw-kicker">07 / Visual methods</div>'
        '<div class="tw-h1" style="font-size:2rem">One dataset, the visual grammar</div>'
        '<div class="tw-lede">This page is a visual grammar reference, not a new argument. '
        'Every figure is recomputed from the same released CSVs and answers one question: '
        '<b>one variable, two variables, or many variables</b>. No filters here — the story '
        'pages keep their controls.</div></div>',
        unsafe_allow_html=True,
    )

    st.write("")
    st.markdown(
        "| Technique | TokWatt chart | Where else it appears |\n"
        "|---|---|---|\n"
        "| Explore, then explain; high data-ink | Histogram, strip plot | Overview spread bars |\n"
        "| Quantitative vs qualitative | Histogram, dot/strip, box + strip | Evidence donut and bars |\n"
        "| x–y relations, density, matrices | Scatter + OLS, 2D density, heatmap, correlation | Carbon heatmap |\n"
        "| 3+ dimensions, hierarchy | Bubble, SPLOM, parallel coordinates, 3D, treemap | Evidence coverage bubble |\n",
        unsafe_allow_html=True,
    )

    # --------------------------------------------------------------- one variable
    ui.section("01 / One variable",
               "Distribution first, then individual estimates",
               "Contiguous bins describe the shape; a strip plot keeps every "
               "observation visible. Jitter is vertical spacing only, never a data value.")
    left, right = st.columns([0.5, 0.5], gap="large")
    with left:
        ui.show(ui.energy_histogram(E), key="m_hist")
        ui.note("Twelve equal-width bins on log₁₀ energy. The long right tail is the "
                "agentic estimates, not a plotting artefact.")
    with right:
        ui.show(ui.short_chat_strip(E), key="m_strip")
        ui.note("Each dot is one short-chat estimate. Blue points are the reference set; "
                "grey points are wider-context values.")

    # -------------------------------------------------------------- two variables
    ui.section("02 / Two variables",
               "Relations, density and grouped distributions",
               "Choose by variable pair. Quantitative × quantitative gets a "
               "scatter or density contour; qualitative × qualitative gets a matrix; "
               "quantitative × qualitative gets boxes plus points.")
    c1, c2 = st.columns([0.5, 0.5], gap="large")
    with c1:
        ui.show(ui.token_density(E), key="m_density")
        ui.note("The same token–energy cloud as the Drivers page. Contours show where "
                "points concentrate; colour is density, not energy.")
    with c2:
        ui.show(ui.correlation_heatmap(E), key="m_corr")
        ui.note("Spearman correlation with n ≥ 20. Like ice cream and drownings, a "
                "correlation here is structure, not causation.")
    c3, c4 = st.columns([0.5, 0.5], gap="large")
    with c3:
        ui.show(ui.source_family_heatmap(by_src), key="m_heat")
        ui.note("Source × task family counts. A sequential blue scale keeps the cell "
                "values ordered and readable.")
    with c4:
        ui.show(ui.family_box_strip(E), key="m_box")
        ui.note("Boxes show median and quartiles on a log axis; faded points show the "
                "individual estimates behind each box.")

    # ------------------------------------------------------------- many variables
    ui.section("03 / Three or more variables",
               "Add channels carefully, normalize before comparing axes",
               "A treemap uses area and colour, parallel coordinates use "
               "normalized axes, and 3D uses real spatial position. Rotation helps "
               "exploration; use the 2D plots above for precise comparisons.")
    c1, c2 = st.columns([0.48, 0.52], gap="large")
    with c1:
        ui.show(ui.estimate_treemap(E), key="m_tree")
        ui.note("Hierarchy: family → task. Area = number of estimates, colour = family. "
                "Only two levels are shown so the rectangles stay readable.")
    with c2:
        ui.show(ui.parallel_coordinates(E), key="m_parallel")
        ui.note("Each axis is min-max normalized to 0–1, and the related energy/token "
                "axes are adjacent. Roughly parallel lines mean a positive relation.")
    c3, c4 = st.columns([0.5, 0.5], gap="large")
    with c3:
        ui.show(ui.scatter_matrix(E), key="m_splom")
        ui.note("Four numeric variables in 2D panels, before any 3D or projection.")
    with c4:
        ui.show(ui.three_d_scatter(E), key="m_3d")
        ui.note("X = log tokens, Y = log energy, Z = data year (small jitter to separate "
                "overlaps), colour = family. Drag to rotate.")

    ui.section("04 / Deliberately not used",
               "PCA, t-SNE and animated storytelling",
               "Projection methods need many more quantitative variables than TokWatt has: "
               "four usable numeric fields per estimate, so abstract components would hide "
               "more than they reveal. Animation is also unnecessary: the useful interaction "
               "is the calculator on the Scale page.")

    st.caption(
        "Design rules applied throughout: bars start at zero, log axes are labelled, "
        "palettes are sequential for ordered values and diverging for correlations, and "
        "pure red/green pairs are avoided. The dashboard stays live: change the CSVs and "
        "every chart on this page re-renders."
    )
