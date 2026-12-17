"""Global visual language for the TokWatt dashboard."""
from __future__ import annotations

import streamlit as st

CSS = """
<style>
:root {
  --tw-ink: #122a35;
  --tw-muted: #5f7280;
  --tw-accent: #0072b2;
  --tw-sky: #56b4e9;
  --tw-green: #009e73;
  --tw-canvas: #f6f5f1;
  --tw-card: #ffffff;
  --tw-line: #dfe6e5;
  --tw-side: #0e2a37;
  --tw-side-2: #123b4a;
}

.block-container {
  padding-top: 2.75rem;
  padding-bottom: 3.5rem;
  max-width: 1380px;
}

/* ------------------------------- sidebar -------------------------------- */
[data-testid="stSidebar"] {
  width: 292px !important;
  min-width: 292px !important;
  max-width: 292px !important;
  background: linear-gradient(180deg, var(--tw-side) 0%, var(--tw-side-2) 100%) !important;
  border-right: 1px solid rgba(255,255,255,.08) !important;
  box-shadow: 8px 0 30px rgba(9,28,38,.12);
}
[data-testid="stSidebar"] > div:first-child { padding-top: .9rem; }
[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button { color: #cfe0e7 !important; }
[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] span { color: #cfe0e7 !important; }

.tw-sidebar-head { padding: 6px 4px 2px; }
.tw-brand { display:flex; align-items:center; gap:10px; }
.tw-mark {
  width:34px; height:34px; display:grid; place-items:center;
  border-radius:10px; font-size:17px;
  background: linear-gradient(135deg, var(--tw-sky), var(--tw-accent));
  color:#fff; box-shadow: 0 6px 16px rgba(0,114,178,.32);
}
.tw-brand-name { font-size:1.28rem; font-weight:750; letter-spacing:-.02em; color:#fff; }
.tw-brand-name b { color:#8ed6f0; font-weight:750; }
.tw-brand-sub { font-size:.76rem; color:#a9c3ce; margin-top:8px; line-height:1.45; }

.tw-nav-label {
  font-size:.66rem; letter-spacing:.18em; text-transform:uppercase;
  color:#7fa2b2; font-weight:700; margin:18px 4px 8px;
}
[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stWidgetLabel"] { display:none !important; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] {
  border-radius:11px !important;
  padding:9px 11px !important;
  margin:3px 0 !important;
  min-height:40px;
  color:#c8dce5 !important;
  background:rgba(255,255,255,.045) !important;
  border:1px solid transparent !important;
  transition: background .16s ease, transform .16s ease, border-color .16s ease;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover {
  background:rgba(255,255,255,.11) !important;
  color:#fff !important;
  transform:translateX(2px);
}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] {
  background:linear-gradient(90deg, rgba(86,180,233,.24), rgba(0,114,178,.12)) !important;
  border-color:rgba(86,180,233,.30) !important;
  color:#fff !important;
  box-shadow:inset 3px 0 0 var(--tw-sky);
}
[data-testid="stSidebar"] [data-testid="stRadioOption"] p {
  font-size:.87rem !important; font-weight:550 !important; margin:0 !important;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"] [data-testid="stIconMaterial"] { color:#8ed6f0 !important; }

[data-testid="stSidebar"] hr { border-color:rgba(255,255,255,.12) !important; }
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 { color:#eaf4f7 !important; font-size:.82rem !important; letter-spacing:.06em; text-transform:uppercase; }
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] li,
[data-testid="stSidebar"] small { color:#b9d0d9 !important; font-size:.82rem !important; }
[data-testid="stSidebar"] a { color:#8ed6f0 !important; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color:#7fa2b2 !important; font-size:.73rem !important; }

[data-testid="stSidebar"] [data-testid="stExpander"] {
  background:rgba(255,255,255,.055) !important;
  border:1px solid rgba(255,255,255,.12) !important;
  border-radius:12px !important;
  overflow:hidden;
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary { color:#eaf4f7 !important; font-size:.82rem !important; }
[data-testid="stSidebar"] [data-testid="stExpanderDetails"] { padding:8px 12px 12px !important; }

[data-testid="stSidebar"] [data-testid="stMultiSelect"],
[data-testid="stSidebar"] [data-testid="stSelectbox"],
[data-testid="stSidebar"] [data-testid="stTextInput"] {
  border-radius:10px !important;
}
[data-testid="stSidebar"] [data-testid="stMultiSelect"] > div,
[data-testid="stSidebar"] [data-testid="stSelectbox"] > div {
  background:rgba(255,255,255,.07) !important;
  border:1px solid rgba(255,255,255,.16) !important;
  color:#eaf4f7 !important;
}
[data-testid="stSidebar"] [data-testid="stToggle"] label { color:#d7e8ee !important; font-size:.84rem !important; }
[data-testid="stSidebar"] [data-testid="stToggle"] [data-testid="stToggleTrack"] { background:rgba(255,255,255,.22) !important; }
[data-testid="stSidebar"] [data-testid="stToggle"][data-checked="true"] [data-testid="stToggleTrack"] { background:var(--tw-sky) !important; }

/* -------------------------------- top bar -------------------------------- */
.tw-topbar {
  position:sticky; top:4.75rem; z-index:30;
  display:flex; align-items:center; justify-content:space-between; gap:18px;
  padding:11px 14px; margin:0 0 14px;
  background:rgba(255,255,255,.95);
  border:1px solid var(--tw-line);
  border-top:3px solid var(--tw-accent);
  border-radius:14px;
  box-shadow:0 12px 32px rgba(18,42,53,.10);
  backdrop-filter:blur(12px);
}
.tw-topbar-left { display:flex; align-items:center; gap:10px; min-width:0; }
.tw-status-dot { width:8px; height:8px; border-radius:50%; background:var(--tw-green); box-shadow:0 0 0 4px rgba(0,158,115,.12); flex:none; }
.tw-topbar-brand { font-weight:750; color:var(--tw-ink); letter-spacing:-.01em; }
.tw-topbar-sep { color:#b8c7cc; }
.tw-topbar-page { color:var(--tw-muted); font-size:.84rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.tw-topbar-right { display:flex; align-items:center; gap:8px; flex:none; }
.tw-chip, .tw-pill, .tw-live {
  font-size:.68rem; letter-spacing:.08em; text-transform:uppercase;
  font-weight:700; border-radius:999px; padding:5px 10px;
}
.tw-chip { color:var(--tw-muted); background:#eef3f4; border:1px solid #dde7e8; }
.tw-pill { color:#fff; background:var(--tw-accent); }
.tw-live { color:#006b50; background:#e6f6f0; border:1px solid #bfe6d8; display:flex; align-items:center; gap:6px; }
.tw-live-dot { width:6px; height:6px; border-radius:50%; background:var(--tw-green); animation:twPulse 2.2s ease-in-out infinite; }
@keyframes twPulse { 0%,100% { opacity:1; } 50% { opacity:.35; } }

/* ------------------------------ typography -------------------------------- */
.tw-hero {
  position:relative; padding:2px 0 20px; margin-bottom:2px;
  border-bottom:1px solid var(--tw-line);
  animation:twRise .42s ease both;
}
.tw-hero::after {
  content:""; position:absolute; left:0; bottom:-1px; width:76px; height:3px;
  background:linear-gradient(90deg, var(--tw-accent), var(--tw-sky));
  border-radius:3px;
}
.tw-kicker {
  font-size:.69rem; letter-spacing:.17em; text-transform:uppercase;
  color:var(--tw-accent); font-weight:750;
}
.tw-h1 {
  font-family:'Iowan Old Style','Palatino Linotype','Source Serif 4',Georgia,serif;
  font-size:2.55rem; line-height:1.06; font-weight:700; color:var(--tw-ink);
  margin:.32rem 0 .7rem; letter-spacing:-.02em;
}
.tw-lede { font-size:1rem; color:#405863; max-width:64rem; line-height:1.62; }
.tw-lede b { color:#005f8f; font-weight:680; }
.tw-section {
  margin:1.9rem 0 .7rem; padding-top:1rem;
  border-top:1px solid var(--tw-line);
  animation:twRise .38s ease both;
}
.tw-h2 {
  font-family:'Iowan Old Style','Palatino Linotype','Source Serif 4',Georgia,serif;
  font-size:1.48rem; font-weight:700; color:var(--tw-ink); line-height:1.22;
  margin-top:.2rem;
}
.tw-note {
  color:var(--tw-muted); font-size:.85rem; line-height:1.55;
  border-left:2px solid #cbdcdf; padding-left:11px; margin:.35rem 0 .7rem;
}
.tw-callout {
  position:relative;
  background:linear-gradient(135deg,#f0f7f8 0%,#fbfaf6 100%);
  border:1px solid #d8e7e9; border-left:3px solid var(--tw-accent);
  border-radius:0 12px 12px 0;
  padding:13px 16px 13px 38px; font-size:.89rem; color:#2b4550; line-height:1.58;
  box-shadow:0 6px 18px rgba(18,42,53,.04);
}
.tw-callout::before {
  content:"↳"; position:absolute; left:14px; top:11px;
  color:var(--tw-accent); font-weight:800; font-size:1rem;
}
.tw-callout b { color:var(--tw-ink); }
@keyframes twRise { from { opacity:0; transform:translateY(5px); } to { opacity:1; transform:none; } }

/* ------------------------------- components ------------------------------- */
[data-testid="stMetric"] {
  background:linear-gradient(180deg,#ffffff 0%,#fcfdfd 100%);
  border:1px solid var(--tw-line);
  border-top:3px solid var(--tw-accent);
  border-radius:13px;
  padding:13px 15px 11px;
  box-shadow:0 8px 22px rgba(18,42,53,.055);
  transition:transform .16s ease, box-shadow .16s ease;
}
[data-testid="stMetric"]:hover { transform:translateY(-2px); box-shadow:0 12px 28px rgba(18,42,53,.09); }
[data-testid="stMetricLabel"] p {
  font-size:.69rem !important; color:var(--tw-muted) !important;
  text-transform:uppercase; letter-spacing:.1em; font-weight:700 !important;
}
[data-testid="stMetricValue"] {
  font-size:1.62rem !important; font-weight:680 !important;
  letter-spacing:-.02em; color:var(--tw-ink) !important;
}
[data-testid="stMetricDelta"] { font-size:.74rem !important; }

[data-testid="stPlotlyChart"] {
  background:var(--tw-card) !important;
  border:1px solid var(--tw-line) !important;
  border-radius:15px !important;
  padding:10px 12px 4px !important;
  margin:0 0 12px !important;
  box-shadow:0 10px 28px rgba(18,42,53,.055);
  animation:twRise .4s ease both;
  overflow:hidden;
}

[data-testid="stDataFrame"] {
  border:1px solid var(--tw-line) !important;
  border-radius:13px !important;
  overflow:hidden;
  box-shadow:0 8px 22px rgba(18,42,53,.05);
}
[data-testid="stDataFrame"] [role="columnheader"] { background:#eef4f5 !important; font-size:.75rem !important; letter-spacing:.05em; text-transform:uppercase; }
[data-testid="stDataFrame"] [role="row"]:hover { background:#f5fafb !important; }

[data-testid="stMultiSelect"] > div,
[data-testid="stSelectbox"] > div,
[data-testid="stTextInput"] > div {
  background:#fff !important;
  border:1px solid #d6e1e2 !important;
  border-radius:10px !important;
}
[data-testid="stSlider"] [data-testid="stThumbValue"] { color:var(--tw-accent) !important; font-weight:700 !important; }
[data-testid="stNumberInput"] input { border-radius:9px !important; text-align:center; font-weight:650 !important; }
.stButton > button {
  border-radius:10px !important; border:1px solid #cbdcdf !important;
  background:#fff !important; color:var(--tw-ink) !important;
  font-weight:650 !important;
}
.stButton > button:hover { border-color:var(--tw-accent) !important; color:var(--tw-accent) !important; }

[data-testid="stInfo"] {
  border-radius:11px !important; border:1px solid #bfe6d8 !important;
  background:#eef8f4 !important; color:#16654f !important;
}
[data-testid="stCaptionContainer"] { color:var(--tw-muted) !important; font-size:.76rem !important; }
a { color:var(--tw-accent) !important; }

@media (max-width: 1100px) {
  .tw-topbar-right .tw-chip { display:none; }
  .tw-h1 { font-size:2.1rem; }
  .block-container { padding-left:1.6rem; padding-right:1.6rem; }
}
</style>
"""


def apply_theme() -> None:
    """Inject the global stylesheet once, before any page content is drawn."""
    st.markdown(CSS, unsafe_allow_html=True)
