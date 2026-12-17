"""TokWatt interactive dashboard — Streamlit entry point.

Run:
    cd streamlit_app && streamlit run app.py
"""
from __future__ import annotations

import streamlit as st

from tokwatt.data import load_bundle
from tokwatt.pages import carbon, drivers, evidence, methods, overview, robustness, scale
from tokwatt.theme import apply_theme

st.set_page_config(
    page_title="TokWatt · AI inference energy",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()

# Kept in the main script (not only in theme.py) so Streamlit hot-reloads it.
st.markdown(
    """
<style>
.block-container { padding-top: 2.75rem !important; }
.tw-topbar {
  position: sticky !important; top: 4.75rem !important; z-index: 999 !important;
  display: flex !important; align-items: center !important;
  justify-content: space-between !important; gap: 18px !important;
  padding: 12px 16px !important; margin: 0 0 16px !important;
  background: #0e2a37 !important;
  border: 1px solid #1d4a5d !important;
  border-top: 4px solid #56b4e9 !important;
  border-radius: 12px !important;
  box-shadow: 0 12px 30px rgba(9, 28, 38, .25) !important;
}
.tw-topbar * { color: #eaf6fa !important; }
.tw-topbar-brand { color: #ffffff !important; font-weight: 800 !important; font-size: 1rem !important; }
.tw-topbar-sep { color: #6f9bad !important; }
.tw-topbar-page { color: #8ed6f0 !important; font-weight: 700 !important; }
.tw-chip { background: rgba(255,255,255,.10) !important; border-color: rgba(255,255,255,.18) !important; color: #cfe6ef !important; }
.tw-pill { background: #56b4e9 !important; color: #06202b !important; }
.tw-live { background: rgba(0,158,115,.18) !important; border-color: rgba(0,158,115,.45) !important; color: #9ff0d2 !important; }
</style>
""",
    unsafe_allow_html=True,
)

PAGES = {
    "Overview · the ladder": overview.render,
    "Evidence base": evidence.render,
    "Drivers": drivers.render,
    "Carbon & equivalents": carbon.render,
    "Scale to the grid": scale.render,
    "Robustness & integrity": robustness.render,
    "Methods gallery": methods.render,
}

SLUGS = {
    "overview": "Overview · the ladder",
    "evidence": "Evidence base",
    "drivers": "Drivers",
    "carbon": "Carbon & equivalents",
    "scale": "Scale to the grid",
    "robustness": "Robustness & integrity",
    "methods": "Methods gallery",
}
SLUG_OF = {v: k for k, v in SLUGS.items()}

bundle = load_bundle()

_requested = st.query_params.get("page", "overview")
if isinstance(_requested, list):
    _requested = _requested[0]
_start = SLUGS.get(_requested, "Overview · the ladder")

with st.sidebar:
    st.markdown(
        '<div class="tw-sidebar-head">'
        '<div class="tw-brand"><span class="tw-mark">⚡</span>'
        '<span class="tw-brand-name">Tok<b>Watt</b></span></div>'
        '<div class="tw-brand-sub">Inference energy, made comparable</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="tw-nav-label">Sections</div>', unsafe_allow_html=True)
    choice = st.radio("Sections", list(PAGES), index=list(PAGES).index(_start),
                      label_visibility="collapsed", key="nav")
    st.markdown("---")

if st.query_params.get("page") != SLUG_OF[choice]:
    st.query_params["page"] = SLUG_OF[choice]

_E = bundle["E"]
st.markdown(
    f'<div class="tw-topbar">'
    f'<div class="tw-topbar-left"><span class="tw-status-dot"></span>'
    f'<span class="tw-topbar-brand">TokWatt</span>'
    f'<span class="tw-topbar-sep">/</span>'
    f'<span class="tw-topbar-page">{choice}</span></div>'
    f'<div class="tw-topbar-right">'
    f'<span class="tw-chip">{len(_E)} rows · {_E.source_id.nunique()} sources</span>'
    f'<span class="tw-pill">v0.1.0</span>'
    f'<span class="tw-live"><span class="tw-live-dot"></span>Live data</span>'
    f'</div></div>',
    unsafe_allow_html=True,
)

PAGES[choice](bundle)

with st.sidebar:
    st.markdown("---")
    with st.expander("About the data"):
        st.markdown(
            "**TokWatt v0.1.0** is a curated database of published AI inference energy "
            "estimates: 134 rows, 13 contributing sources, 20 tasks (2023–2026).\n\n"
            "Every chart re-derives its values from the released CSVs. The reference "
            "value for each task is the median of its reference set after boundary "
            "harmonization (×1.72 for accelerator-only rows, ×1.13 PUE for server-only "
            "rows).\n\n"
            "Grid carbon is life-cycle intensity from Our World in Data / Ember. "
            "Derived CO₂e is an estimate, not a measurement."
        )
        st.markdown(
            "[GitHub](https://github.com/AraoufBh/tokwatt) · "
            "[Paper (arXiv:2610.39846)](https://arxiv.org/abs/2610.39846) · "
            "CC BY 4.0"
        )
    st.caption(f"Data: `{bundle['dir']}`")
