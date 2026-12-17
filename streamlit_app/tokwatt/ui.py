"""Visual language and chart builders for the TokWatt dashboard."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# --------------------------------------------------------------------------- #
# Palette
# --------------------------------------------------------------------------- #
INK = "#e8f2f4"
MUTED = "#93aab4"
GRID = "rgba(158, 218, 229, .12)"
PAPER = "#12212b"
ACCENT = "#57c7d4"
ACCENT_DARK = "#287f91"
HAZARD = "#e69f00"
BLUE_SOFT = "#9edae5"

FAM_COLOR = {
    "text": "#57c7d4",
    "image": "#e69f00",
    "video": "#cc79a7",
    "agentic": "#d55e00",
    "classic": "#4cc38a",
    "other": "#93aab4",
}
FAM_LABEL = {
    "text": "Text", "image": "Image", "video": "Video",
    "agentic": "Agentic", "classic": "Classic ML", "other": "Other",
}
FAM_ORDER = ["text", "image", "video", "agentic", "classic", "other"]

STATE_COLOR = {
    "yes": "#57c7d4", "approx": "#9edae5", "partial": "#f0b429",
    "no": "#ef7f6e", "unknown": "#93aab4",
}
STATE_LABEL = {
    "yes": "Counted", "approx": "Approximate", "partial": "Partial",
    "no": "Excluded", "unknown": "Unknown",
}

FONT = "Inter, 'Source Sans 3', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"

PLOTLY_CONFIG = {
    "displayModeBar": "hover",
    "displaylogo": False,
    "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
    "toImageButtonOptions": {"format": "png", "scale": 2},
}


def hex_to_rgba(value: str, alpha: float = 0.18) -> str:
    """Convert a #rrggbb palette entry to an rgba() string with transparency."""
    h = value.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def style_fig(fig: go.Figure, height: int = 420, legend: bool = True,
              margin: dict | None = None) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        height=height,
        font=dict(family=FONT, size=12.5, color=INK),
        title_font=dict(size=14, color=INK),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=margin or dict(l=8, r=8, t=18, b=8),
        hoverlabel=dict(font=dict(family=FONT, size=12, color=INK),
                        bgcolor="#182c38", bordercolor="#35515d"),
        showlegend=legend,
    )
    if legend:
        fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.03,
                                      x=0, title=None, font=dict(size=11, color=MUTED)))
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=GRID,
                     tickfont=dict(size=11, color=MUTED),
                     title_font=dict(size=11.5, color=MUTED))
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID,
                     tickfont=dict(size=11, color=MUTED),
                     title_font=dict(size=11.5, color=MUTED))
    return fig


def log_ticks(values: pd.Series | np.ndarray) -> tuple[list[float], list[str]]:
    """Readable 10^n tick labels for a log axis spanning `values`."""
    v = np.asarray(values, dtype=float)
    v = v[np.isfinite(v) & (v > 0)]
    if v.size == 0:
        return [], []
    lo, hi = np.floor(np.log10(v.min())), np.ceil(np.log10(v.max()))
    ticks = [10.0 ** e for e in range(int(lo), int(hi) + 1)]
    labels = []
    for t in ticks:
        if t >= 1:
            labels.append(f"{t:,.0f}")
        else:
            labels.append(f"{t:g}")
    return ticks, labels


def fmt_wh(v: float) -> str:
    if v >= 100:
        return f"{v:,.0f} Wh"
    if v >= 10:
        return f"{v:,.1f} Wh"
    if v >= 0.1:
        return f"{v:,.2f} Wh"
    return f"{v:.2g} Wh"


def fmt_g(v: float) -> str:
    if v >= 1:
        return f"{v:,.3g} g"
    if v >= 1e-3:
        return f"{v * 1000:,.1f} mg"
    return f"{v * 1e6:,.0f} ug"


def show(fig: go.Figure, key: str | None = None) -> None:
    """Draw a chart with the shared card styling."""
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG, key=key)


def section(kicker: str, title: str, note: str | None = None) -> None:
    st.markdown(
        f'<div class="tw-section"><div class="tw-kicker">{kicker}</div>'
        f'<div class="tw-h2">{title}</div>'
        + (f'<div class="tw-note">{note}</div>' if note else "")
        + "</div>",
        unsafe_allow_html=True,
    )


def note(text: str) -> None:
    st.markdown(f'<div class="tw-note">{text}</div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# 1. Evidence
# --------------------------------------------------------------------------- #
def energy_ladder(D: pd.DataFrame, families: list[str] | None = None,
                  show_ranges: bool = True, log_x: bool = True) -> go.Figure:
    d = D.copy()
    if families:
        d = d[d.family.isin(families)]
    d = d.sort_values("central_wh", ascending=True)
    fig = go.Figure()

    if show_ranges:
        for _, r in d.iterrows():
            fig.add_trace(go.Scatter(
                x=[r.low_wh, r.high_wh], y=[r.short_label, r.short_label],
                mode="lines", line=dict(color="rgba(150,150,150,0.35)", width=6),
                hoverinfo="skip", showlegend=False,
            ))

    for fam in FAM_ORDER:
        g = d[d.family == fam]
        if g.empty:
            continue
        fig.add_trace(go.Scatter(
            x=g.central_wh, y=g.short_label, mode="markers",
            name=FAM_LABEL.get(fam, fam),
            marker=dict(color=FAM_COLOR[fam], size=9,
                        line=dict(color="white", width=1)),
            customdata=np.stack([g.n_estimates, g.n_sources, g.low_wh,
                                 g.high_wh, g.high_low_ratio], axis=-1),
            hovertemplate=("<b>%{y}</b><br>%{x:.4g} Wh per task"
                           "<br>range %{customdata[2]:.3g}–%{customdata[3]:.3g} Wh"
                           " (%{customdata[4]:.1f}x)"
                           "<br>%{customdata[0]} estimates · %{customdata[1]} sources"
                           "<extra></extra>"),
        ))

    x_anchor = d.high_wh if show_ranges else d.central_wh
    fig.add_trace(go.Scatter(
        x=x_anchor * 1.18, y=d.short_label, mode="text",
        text=[fmt_wh(v) for v in d.central_wh],
        textposition="middle left", textfont=dict(size=10, color=MUTED),
        hoverinfo="skip", showlegend=False,
    ))

    axis = dict(type="log", title="Energy per task (Wh, log scale)") if log_x else \
        dict(title="Energy per task (Wh)")
    fig.update_xaxes(**axis)
    fig.update_yaxes(title="", tickfont=dict(size=11))
    if log_x:
        ticks, labels = log_ticks(d.central_wh)
        lo = np.log10(max(d.low_wh.min(), 1e-6))
        hi = np.log10(max(d.high_wh.max(), 1e-6))
        fig.update_xaxes(tickvals=ticks, ticktext=labels, range=[lo - 0.35, hi + 0.6])
    else:
        fig.update_xaxes(range=[0, d.high_wh.max() * 1.22])
    return style_fig(fig, height=max(300, 90 + 27 * len(d)),
                     margin=dict(l=8, r=70, t=8, b=8))


def spread_bars(E: pd.DataFrame) -> go.Figure:
    chat = E[(E.task == "chat_short") & E.energy_wh_harmonized.notna()]
    subsets = [
        ("All short-chat rows", chat, "#d55e00"),
        ("Reference set", chat[chat.is_ref], "#e69f00"),
        ("Five production estimates", chat[chat.is_production], "#009e73"),
    ]
    rows = []
    for label, d, color in subsets:
        span = d.energy_wh_harmonized.max() / d.energy_wh_harmonized.min()
        rows.append((f"{label} (n={len(d)})", span, color))
    fig = go.Figure(go.Bar(
        x=[r[1] for r in rows], y=[r[0] for r in rows], orientation="h",
        marker_color=[r[2] for r in rows],
        text=[f"{r[1]:.0f}x" if r[1] >= 10 else f"{r[1]:.1f}x" for r in rows],
        textposition="outside", cliponaxis=False,
        hovertemplate="%{y}<br>max / min = %{x:.2f}x<extra></extra>",
    ))
    fig.update_xaxes(title="Spread within the same task (max / min)", type="log",
                     range=[0, 2.6])
    fig.update_yaxes(title="", autorange="reversed")
    return style_fig(fig, height=270, legend=False, margin=dict(l=8, r=50, t=8, b=8))


def _mult_label(v: float) -> str:
    if abs(v - 1) < 0.01:
        return "1x"
    if v < 0.1:
        return f"{v:.3g}x"
    if v < 1:
        return f"{v:.2f}x"
    if v < 10:
        return f"{v:.1f}x"
    return f"{v:,.0f}x"


def multiplier_bar(D: pd.DataFrame) -> go.Figure:
    keep = ["text_classification", "chat_short", "image_generation", "long_document",
            "chat_reasoning", "video_generation", "agentic_task",
            "agentic_coding_session", "agentic_coding_day"]
    d = D[D.task_id.isin(keep)].sort_values("x_short_chat")
    fig = go.Figure(go.Bar(
        x=d.x_short_chat, y=d.short_label, orientation="h",
        marker_color=[FAM_COLOR[f] for f in d.family],
        text=[_mult_label(v) for v in d.x_short_chat],
        textposition="outside", cliponaxis=False,
        customdata=np.stack([d.central_wh, d.family], axis=-1),
        hovertemplate="%{y}<br>%{customdata[0]:.3g} Wh · %{x:.0f}x a short chat<extra></extra>",
    ))
    lo = np.log10(d.x_short_chat.min()) - 0.25
    hi = np.log10(d.x_short_chat.max()) + 0.75
    fig.update_xaxes(title="Energy relative to one short chat answer (x, log scale)",
                     type="log", range=[lo, hi])
    fig.update_yaxes(title="")
    return style_fig(fig, height=380, legend=False, margin=dict(l=8, r=55, t=8, b=8))


def sources_bar(by_src: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    order = (by_src.groupby("source_name").source_total.first()
             .sort_values(ascending=False).index.tolist())
    for fam in FAM_ORDER:
        g = by_src[by_src.family == fam]
        if g.empty:
            continue
        totals = g.groupby("source_name").n.sum()
        fig.add_trace(go.Bar(
            y=order, x=[totals.get(s, 0) for s in order], orientation="h",
            name=FAM_LABEL.get(fam, fam), marker_color=FAM_COLOR[fam],
            hovertemplate="%{y}<br>%{x} estimates<extra></extra>",
        ))
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title="Estimates in the database")
    fig.update_yaxes(title="", autorange="reversed")
    return style_fig(fig, height=520, margin=dict(l=8, r=8, t=8, b=8))


def method_bar(E: pd.DataFrame) -> go.Figure:
    order = ["modeled", "measured", "measured_gpu_x2_heuristic",
             "estimated_from_tokens", "disclosed", "lca", "secondary_report"]
    vc = E.method.value_counts()
    vals = [int(vc.get(m, 0)) for m in order]
    labels = [METHOD_LABELS[m] for m in order]
    fig = go.Figure(go.Bar(
        x=vals, y=labels, orientation="h",
        marker_color=[ACCENT if m == "modeled" else "#9edae5" for m in order],
        text=[str(v) for v in vals], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: %{x} estimates<extra></extra>",
    ))
    fig.update_xaxes(title="Estimates")
    fig.update_yaxes(title="", autorange="reversed")
    return style_fig(fig, height=300, legend=False, margin=dict(l=8, r=40, t=8, b=8))


METHOD_LABELS = {
    "modeled": "Modeled", "measured": "Measured",
    "measured_gpu_x2_heuristic": "Measured GPU x2",
    "estimated_from_tokens": "From token logs", "disclosed": "Disclosed",
    "lca": "LCA", "secondary_report": "Secondary report",
}


def access_donut(E: pd.DataFrame) -> go.Figure:
    vc = E.model_access.fillna("unknown").value_counts()
    colors = {"open_weight": "#009e73", "proprietary": "#d55e00"}
    fig = go.Figure(go.Pie(
        labels=[str(s).replace("_", " ").capitalize() for s in vc.index],
        values=vc.values, hole=0.62,
        marker=dict(colors=[colors.get(s, "#b9c6ca") for s in vc.index]),
        textinfo="value", textfont=dict(size=12),
        hovertemplate="%{label}: %{value} rows (%{percent})<extra></extra>",
    ))
    fig.add_annotation(text=f"<b>{vc.sum()}</b><br><span style='font-size:10px'>rows</span>",
                       showarrow=False, font=dict(size=18, color=INK))
    return style_fig(fig, height=300, legend=True, margin=dict(l=8, r=8, t=8, b=8))


def coverage_scatter(cov: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for fam in FAM_ORDER:
        g = cov[cov.family == fam]
        if g.empty:
            continue
        fig.add_trace(go.Scatter(
            x=g.n_rows, y=g.n_sources, mode="markers", name=FAM_LABEL.get(fam, fam),
            marker=dict(color=FAM_COLOR[fam], size=np.clip(g.n_ref, 1, 12) * 2 + 8,
                        line=dict(color="white", width=1), opacity=0.85),
            customdata=np.stack([g.label, g.n_ref, g.n_with_energy], axis=-1),
            hovertemplate=("<b>%{customdata[0]}</b><br>%{x} rows · %{y} sources"
                           "<br>%{customdata[2]} with an energy value"
                           " · %{customdata[1]} in the reference set<extra></extra>"),
        ))
    fig.add_hline(y=1.5, line_dash="dot", line_color="#d55e00",
                  annotation_text="one source", annotation_position="bottom right",
                  annotation_font=dict(size=10, color="#d55e00"))
    fig.update_xaxes(title="Estimates for the task (rows, log)", type="log")
    fig.update_yaxes(title="Independent sources", dtick=1)
    return style_fig(fig, height=400, margin=dict(l=8, r=8, t=8, b=8))


def boundary_bar(boundary: pd.DataFrame) -> go.Figure:
    piv = boundary.pivot(index="component", columns="state", values="share")
    order = (boundary.groupby("component").component_order.first()
             .sort_values().index.tolist())
    piv = piv.reindex(order)
    fig = go.Figure()
    for state in ["yes", "approx", "partial", "no", "unknown"]:
        if state not in piv:
            continue
        fig.add_trace(go.Bar(
            y=piv.index, x=piv[state], orientation="h",
            name=STATE_LABEL[state], marker_color=STATE_COLOR[state],
            hovertemplate="%{y}<br>" + STATE_LABEL[state] + ": %{x:.1f}%<extra></extra>",
        ))
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title="Share of estimates with an energy value (%)", range=[0, 100])
    fig.update_yaxes(title="", autorange="reversed")
    return style_fig(fig, height=340, margin=dict(l=8, r=8, t=8, b=8))


def method_scatter(E: pd.DataFrame) -> go.Figure:
    d = E.dropna(subset=["energy_wh_harmonized"]).copy()
    fig = go.Figure()
    for fam in FAM_ORDER:
        g = d[d.family == fam]
        if g.empty:
            continue
        fig.add_trace(go.Scatter(
            x=g.energy_wh_harmonized, y=g.method_label, mode="markers",
            name=FAM_LABEL.get(fam, fam),
            marker=dict(color=FAM_COLOR[fam], size=7, opacity=0.7),
            customdata=np.stack([g.model, g.source_name], axis=-1),
            hovertemplate="%{customdata[1]}<br>%{customdata[0]}<br>"
                          "%{x:.3g} Wh · %{y}<extra></extra>",
        ))
    chat_ref = float(E.loc[(E.task == "chat_short") & E.is_ref,
                           "energy_wh_harmonized"].median())
    fig.add_vline(x=chat_ref, line_dash="dash", line_color=INK, line_width=1,
                  annotation_text="short chat", annotation_position="top",
                  annotation_font=dict(size=10, color=MUTED))
    fig.update_xaxes(type="log", title="Harmonized energy per task (Wh, log)")
    fig.update_yaxes(title="", categoryorder="array",
                     categoryarray=list(reversed([METHOD_LABELS[m] for m in METHOD_LABELS])))
    return style_fig(fig, height=340, margin=dict(l=8, r=8, t=8, b=8))


# --------------------------------------------------------------------------- #
# 2. Drivers
# --------------------------------------------------------------------------- #
def model_tier(E: pd.DataFrame) -> go.Figure:
    j = E[E.source_id == "JEGHAM2025"].copy()
    j = j[j.model.astype(str).str.startswith("GPT-4.1")]
    tmap = {"chat_short": "Short chat", "chat_medium": "Medium chat",
            "long_document": "Long document"}
    tier_order = [("GPT-4.1", "full", "#005f8f"),
                  ("GPT-4.1 mini", "mini", "#56b4e9"),
                  ("GPT-4.1 nano", "nano", "#9edae5")]
    fig = go.Figure()
    for model, label, color in tier_order:
        g = j[j.model == model].set_index("task")
        xs, ys = [], []
        for tid, tlab in tmap.items():
            if tid in g.index:
                xs.append(tlab)
                ys.append(float(g.loc[tid, "energy_wh_harmonized"]))
        fig.add_trace(go.Bar(
            x=xs, y=ys, name=label, marker_color=color,
            text=[f"{v:.2f}" for v in ys], textposition="outside", cliponaxis=False,
            hovertemplate="%{x} · " + label + "<br>%{y:.3g} Wh<extra></extra>",
        ))
    fig.update_layout(barmode="group")
    fig.update_yaxes(type="log", title="Harmonized Wh per task (log)")
    fig.update_xaxes(title="")
    return style_fig(fig, height=380, margin=dict(l=8, r=8, t=8, b=8))


def prompt_reasoning(E: pd.DataFrame) -> go.Figure:
    j = E[E.source_id == "JEGHAM2025"].copy()
    med = j.pivot_table(index="prompt_size", columns="task",
                        values="energy_wh_harmonized", aggfunc="median")
    cnt = j.pivot_table(index="prompt_size", columns="task",
                        values="energy_wh_harmonized", aggfunc="count")
    sizes = ["short", "medium", "long"]
    std_task = {"short": "chat_short", "medium": "chat_medium", "long": "long_document"}
    std = [med.loc[s, std_task[s]] for s in sizes]
    rsn = [med.loc[s, "chat_reasoning"] for s in sizes]
    n_std = [int(cnt.loc[s, std_task[s]]) for s in sizes]
    n_rsn = [int(cnt.loc[s, "chat_reasoning"]) for s in sizes]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=sizes, y=std, mode="lines+markers", name="Standard answer",
        line=dict(color=ACCENT, width=3), marker=dict(size=10),
        customdata=n_std,
        hovertemplate="%{x} prompt<br>%{y:.3g} Wh median · n=%{customdata}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=sizes, y=rsn, mode="lines+markers", name="Reasoning mode",
        line=dict(color="#d55e00", width=3), marker=dict(size=10),
        customdata=n_rsn,
        hovertemplate="%{x} prompt<br>%{y:.3g} Wh median · n=%{customdata}<extra></extra>",
    ))
    fig.update_yaxes(type="log", title="Median harmonized Wh (log)")
    fig.update_xaxes(title="Prompt size", categoryorder="array", categoryarray=sizes)
    return style_fig(fig, height=360, margin=dict(l=8, r=8, t=8, b=8))


def tokens_scatter(E: pd.DataFrame) -> tuple[go.Figure, float, float, int]:
    tok = E.dropna(subset=["energy_wh_harmonized"]).copy()
    tok = tok[tok.tokens > 0]
    x = np.log10(tok.tokens)
    y = np.log10(tok.energy_wh_harmonized)
    coef = np.polyfit(x, y, 1)
    yhat = np.polyval(coef, x)
    r2 = 1 - ((y - yhat) ** 2).sum() / ((y - y.mean()) ** 2).sum()

    fig = go.Figure()
    for fam in FAM_ORDER:
        g = tok[tok.family == fam]
        if g.empty:
            continue
        fig.add_trace(go.Scatter(
            x=g.tokens, y=g.energy_wh_harmonized, mode="markers",
            name=FAM_LABEL.get(fam, fam),
            marker=dict(color=FAM_COLOR[fam], size=8, opacity=0.75),
            customdata=np.stack([g.model, g.source_name, g.task], axis=-1),
            hovertemplate=("<b>%{customdata[0]}</b><br>%{customdata[1]} · %{customdata[2]}"
                           "<br>%{x:,.0f} tokens · %{y:.3g} Wh<extra></extra>"),
        ))
    xx = np.logspace(np.log10(tok.tokens.min()), np.log10(tok.tokens.max()), 60)
    fig.add_trace(go.Scatter(
        x=xx, y=10 ** np.polyval(coef, np.log10(xx)), mode="lines",
        name=f"OLS slope {coef[0]:.2f}", line=dict(color=INK, dash="dash", width=1.5),
        hoverinfo="skip",
    ))
    fig.update_xaxes(type="log", title="Input + output tokens (log)")
    fig.update_yaxes(type="log", title="Harmonized Wh per task (log)")
    return style_fig(fig, height=420, margin=dict(l=8, r=8, t=8, b=8)), coef[0], r2, len(tok)


def token_factor_bar(K: pd.DataFrame) -> go.Figure:
    k = K.copy()
    k["label"] = k.model.str.replace(r" \(.*\)", "", regex=True) + " · " + k.token_type
    k = k.sort_values("wh_per_million_tokens")
    colors = {"input (fresh)": "#9edae5", "output": "#005f8f",
              "cache read": "#cc79a7"}
    fig = go.Figure(go.Bar(
        x=k.wh_per_million_tokens, y=k.label, orientation="h",
        marker_color=[colors.get(t, "#b9c6ca") for t in k.token_type],
        text=[f"{v:,.0f}" for v in k.wh_per_million_tokens],
        textposition="outside", cliponaxis=False,
        customdata=np.stack([k.source_id, k.method], axis=-1),
        hovertemplate="%{y}<br>%{x:,.0f} Wh per million tokens<br>"
                      "%{customdata[0]} · %{customdata[1]}<extra></extra>",
    ))
    fig.update_xaxes(type="log", title="Wh per million tokens (log)",
                     range=[0, 4.2], tickvals=[1, 10, 100, 1000], ticktext=["1", "10", "100", "1,000"])
    fig.update_yaxes(title="")
    return style_fig(fig, height=300, legend=False, margin=dict(l=8, r=45, t=8, b=8))


# --------------------------------------------------------------------------- #
# 3. Carbon
# --------------------------------------------------------------------------- #
def carbon_map(carbon: pd.DataFrame, task_id: str,
               selected: list[str] | None = None) -> go.Figure:
    d = carbon[(carbon.task_id == task_id) & carbon.iso_code.notna()].copy()
    z = d.log10_gco2e
    zmin, zmax = float(np.floor(z.min())), float(np.ceil(z.max()))
    ticks = list(range(int(zmin), int(zmax) + 1))
    fig = go.Figure(go.Choropleth(
        locations=d.iso_code, z=z, locationmode="ISO-3",
        colorscale="Cividis", zmin=zmin, zmax=zmax,
        colorbar=dict(title=dict(text="gCO2e<br>(log)", font=dict(size=11)),
                      tickvals=ticks,
                      ticktext=[f"{10.0 ** t:,.0f}" if t >= 0 else f"{10.0 ** t:g}"
                                for t in ticks],
                      thickness=12, len=0.7),
        customdata=np.stack([d.country, d.gco2e, d.intensity], axis=-1),
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]:.3g} gCO2e"
                      "<br>%{customdata[2]:,.0f} gCO2e/kWh<extra></extra>",
        marker_line_color="white", marker_line_width=0.3,
    ))
    if selected:
        sel = d[d.country.isin(selected)]
        fig.add_trace(go.Scattergeo(
            locations=sel.iso_code, locationmode="ISO-3", mode="markers",
            marker=dict(size=8, color="rgba(0,0,0,0)", line=dict(color=INK, width=1.6)),
            hoverinfo="skip", showlegend=False,
        ))
    fig.update_geos(projection_type="natural earth", showcountries=True,
                    countrycolor="rgba(158,218,229,0.12)", showcoastlines=False,
                    landcolor="#182c38", showframe=False, bgcolor="rgba(0,0,0,0)")
    return style_fig(fig, height=430, legend=False, margin=dict(l=0, r=0, t=0, b=0))


def carbon_bars(carbon: pd.DataFrame, task_id: str, countries: list[str]) -> go.Figure:
    d = carbon[(carbon.task_id == task_id) & carbon.country.isin(countries)].copy()
    d = d.sort_values("gco2e")
    fig = go.Figure(go.Bar(
        x=d.gco2e, y=d.country, orientation="h",
        marker=dict(color=d.intensity, colorscale="Cividis", cmin=0, cmax=900,
                    showscale=False),
        text=[fmt_g(v) for v in d.gco2e], textposition="outside", cliponaxis=False,
        customdata=np.stack([d.intensity], axis=-1),
        hovertemplate="%{y}<br>%{x:.3g} gCO2e · %{customdata[0]:,.0f} g/kWh<extra></extra>",
    ))
    fig.update_xaxes(type="log", title="gCO2e for one task (log)",
                     range=[np.log10(d.gco2e.min()) - 0.45,
                            np.log10(d.gco2e.max()) + 0.75])
    fig.update_yaxes(title="")
    return style_fig(fig, height=max(260, 60 + 28 * len(d)), legend=False,
                     margin=dict(l=8, r=65, t=8, b=8))


def carbon_heatmap(carbon: pd.DataFrame, countries: list[str]) -> go.Figure:
    d = carbon[carbon.country.isin(countries)]
    order_ids = ["chat_short", "image_generation", "video_generation", "agentic_task"]
    short = {"chat_short": "Chat", "image_generation": "Image",
             "video_generation": "Video", "agentic_task": "Agent task"}
    piv = d.pivot_table(index="task_id", columns="country", values="gco2e",
                        aggfunc="first").reindex([t for t in order_ids if t in d.task_id.unique()])
    cols = [c for c in ["Sweden", "France", "United States", "Germany", "China",
                        "India", "World"] if c in piv.columns]
    cols += [c for c in countries if c not in cols]
    piv = piv[cols]
    ylabels = [short.get(t, t) for t in piv.index]
    z = np.log10(piv.values)
    text = [[fmt_g(v) if np.isfinite(v) else "" for v in row] for row in piv.values]
    fig = go.Figure(go.Heatmap(
        z=z, x=cols, y=ylabels, colorscale="Viridis",
        colorbar=dict(title=dict(text="gCO2e<br>(log)", font=dict(size=11)),
                      tickvals=[-2, -1, 0, 1], ticktext=["0.01", "0.1", "1", "10"],
                      thickness=12, len=0.8),
        customdata=piv.values,
        hovertemplate="%{y} · %{x}<br>%{customdata:.3g} gCO2e<extra></extra>",
        xgap=2, ygap=2,
    ))
    xs, ys, ts, zs = [], [], [], []
    for i, ylab in enumerate(ylabels):
        for j, c in enumerate(cols):
            xs.append(c); ys.append(ylab); ts.append(text[i][j]); zs.append(z[i][j])
    xs, ys, ts, zs = map(np.asarray, (xs, ys, ts, zs))
    for colour, mask in [("#ffffff", zs < 1.0), ("#122a35", zs >= 1.0)]:
        fig.add_trace(go.Scatter(
            x=xs[mask], y=ys[mask], mode="text", text=ts[mask],
            textfont=dict(size=11, color=colour), hoverinfo="skip", showlegend=False,
        ))
    fig.update_xaxes(title="", side="top")
    fig.update_yaxes(title="", autorange="reversed")
    return style_fig(fig, height=320, legend=False, margin=dict(l=8, r=8, t=8, b=8))


# --------------------------------------------------------------------------- #
# 4. Scale
# --------------------------------------------------------------------------- #
def macro_trajectory(M: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for name, sid, color, years in [
        ("IEA 2025", "IEA2025", ACCENT, [2024, 2030, 2035]),
        ("Gartner 2026", "GARTNER2026", "#d55e00", [2025, 2026, 2030]),
    ]:
        d = M[(M.indicator == "data_centre_electricity") & (M.region == "World")
              & (M.source_id == sid) & M.year.isin(years)].sort_values("year")
        fig.add_trace(go.Scatter(
            x=d.year, y=d.value, mode="lines+markers", name=name,
            line=dict(color=color, width=3), marker=dict(size=9),
            error_y=dict(type="data", symmetric=False,
                         array=(d.value_high - d.value).fillna(0),
                         arrayminus=(d.value - d.value_low).fillna(0),
                         color=color, thickness=1.2),
            hovertemplate="%{x}: %{y:,.0f} TWh<extra>" + name + "</extra>",
        ))
    fig.update_yaxes(title="TWh per year", rangemode="tozero")
    fig.update_xaxes(title="")
    return style_fig(fig, height=340, margin=dict(l=8, r=8, t=8, b=8))


def server_bar(M: pd.DataFrame) -> go.Figure:
    years = [2025, 2026, 2027]
    ai = [M[(M.indicator == "ai_optimized_server_electricity") & (M.year == y)].value.iloc[0]
          for y in years]
    conv = [M[(M.indicator == "conventional_server_electricity") & (M.year == y)].value.iloc[0]
            for y in years]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=[str(y) for y in years], y=conv, name="Conventional",
                         marker_color="#9edae5",
                         hovertemplate="%{x}: %{y:,.0f} TWh<extra></extra>"))
    fig.add_trace(go.Bar(x=[str(y) for y in years], y=ai, name="AI-optimised",
                         marker_color="#d55e00",
                         hovertemplate="%{x}: %{y:,.0f} TWh<extra></extra>"))
    fig.update_layout(barmode="stack")
    fig.update_yaxes(title="TWh per year", rangemode="tozero")
    fig.update_xaxes(title="")
    return style_fig(fig, height=340, margin=dict(l=8, r=8, t=8, b=8))


def profile_stack(D: pd.DataFrame, highlight: str | None = None) -> go.Figure:
    from .data import PRESET_PROFILES, profile_frame

    nice = {"chat_short": "Chat", "chat_reasoning": "Reasoning",
            "long_document": "Long doc", "image_generation": "Image",
            "video_generation": "Video", "agentic_task": "Agent task"}
    names = list(PRESET_PROFILES)
    fig = go.Figure()
    for tid in ["video_generation", "image_generation", "agentic_task",
                "long_document", "chat_reasoning", "chat_short"]:
        xs, ys = [], []
        for name in names:
            df = profile_frame(PRESET_PROFILES[name]["counts"], D)
            row = df[df.task_id == tid]
            xs.append(float(row.wh.iloc[0]) * 0.365 if not row.empty else 0.0)
            ys.append(name)
        r = D[D.task_id == tid].iloc[0]
        fig.add_trace(go.Bar(
            y=ys, x=xs, orientation="h", name=nice.get(tid, r.label[:18]),
            marker_color=FAM_COLOR.get(r.family, "#999999"),
            hovertemplate="%{y}<br>%{x:,.0f} TWh/yr at 1e9 people<extra>"
                          + r.label + "</extra>",
        ))
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title="TWh per year at one billion people")
    fig.update_yaxes(title="", autorange="reversed")
    if highlight:
        fig.update_yaxes(tickfont=dict(color=MUTED))
    return style_fig(fig, height=360, margin=dict(l=8, r=8, t=8, b=8))


def profile_compare(summary: pd.DataFrame, custom_twh: float) -> go.Figure:
    d = summary.copy()
    fig = go.Figure(go.Bar(
        x=d.twh_yr, y=d.profile, orientation="h",
        marker_color=[HAZARD if p == "Your mix" else "#9edae5" for p in d.profile],
        text=[f"{v:,.0f}" for v in d.twh_yr], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}<br>%{x:,.0f} TWh/yr<extra></extra>",
    ))
    fig.add_vline(x=custom_twh, line_dash="dash", line_color=INK, line_width=1.2)
    lo = np.log10(max(d.twh_yr.min(), 1e-3)) - 0.3
    hi = np.log10(max(d.twh_yr.max(), custom_twh)) + 0.7
    fig.update_xaxes(type="log", title="TWh per year at one billion people (log)",
                     range=[lo, hi])
    fig.update_yaxes(title="")
    return style_fig(fig, height=340, legend=False, margin=dict(l=8, r=60, t=8, b=8))


# --------------------------------------------------------------------------- #
# 5. Robustness
# --------------------------------------------------------------------------- #
def sensitivity_heatmap(sens: pd.DataFrame) -> go.Figure:
    scen = [s for s in sens.scenario.unique() if s != "Baseline"]
    d = sens[sens.scenario.isin(scen)]
    piv = d.pivot_table(index="task", columns="scenario", values="change_pct")
    piv = piv[scen]
    z = piv.values
    text = [[f"{v:+.1f}%" for v in row] for row in z]
    fig = go.Figure(go.Heatmap(
        z=z, x=scen, y=piv.index, colorscale="RdBu_r", zmid=0,
        zmin=-15, zmax=15,
        colorbar=dict(title=dict(text="change<br>vs base", font=dict(size=10)),
                      thickness=10, len=0.8, ticksuffix="%"),
        hovertemplate="%{y}<br>%{x}<br>%{z:+.2f}%<extra></extra>",
        xgap=2, ygap=2,
    ))
    xs, ys, ts, zs = [], [], [], []
    for i, ylab in enumerate(piv.index):
        for j, xlab in enumerate(scen):
            xs.append(xlab); ys.append(ylab); ts.append(text[i][j]); zs.append(z[i][j])
    xs, ys, ts, zs = map(np.asarray, (xs, ys, ts, zs))
    for colour, mask in [("#ffffff", np.abs(zs) > 8), ("#122a35", np.abs(zs) <= 8)]:
        fig.add_trace(go.Scatter(
            x=xs[mask], y=ys[mask], mode="text", text=ts[mask],
            textfont=dict(size=10, color=colour), hoverinfo="skip", showlegend=False,
        ))
    fig.update_xaxes(title="", side="top", tickangle=-12)
    fig.update_yaxes(title="", autorange="reversed")
    return style_fig(fig, height=max(340, 90 + 24 * len(piv)), legend=False,
                     margin=dict(l=8, r=8, t=8, b=8))


def scenario_change(sens: pd.DataFrame) -> go.Figure:
    d = sens[sens.scenario != "Baseline"].copy()
    order = d.groupby("scenario").scenario_order.first().sort_values().index.tolist()
    fig = go.Figure()
    for scen in order:
        g = d[d.scenario == scen].sort_values("change_pct")
        fig.add_trace(go.Bar(
            x=g.change_pct, y=g.task, orientation="h", name=scen,
            hovertemplate="%{y}<br>%{x:+.1f}%<extra>" + scen + "</extra>",
        ))
    fig.update_layout(barmode="group")
    fig.add_vline(x=0, line_color=INK, line_width=1)
    fig.update_xaxes(title="Change in reference value vs baseline (%)")
    fig.update_yaxes(title="")
    return style_fig(fig, height=520, margin=dict(l=8, r=8, t=8, b=8))


# --------------------------------------------------------------------------- #
# 6. Visual methods — one, two and many variables
#    These builders re-express the same CSVs with the chart types collected here.
#    They are deliberately unfiltered: the gallery is a visual grammar reference,
#    not another decision surface.
# --------------------------------------------------------------------------- #
def energy_histogram(E: pd.DataFrame) -> go.Figure:
    """Contiguous bins for one continuous variable, on a log scale."""
    d = E[E.energy_wh_harmonized.notna()]
    x = np.log10(d.energy_wh_harmonized)
    fig = go.Figure(go.Histogram(
        x=x, nbinsx=12, marker=dict(color=ACCENT, line=dict(color="white", width=1)),
        hovertemplate="log10 Wh = %{x:.2f}<br>%{y} estimates<extra></extra>",
    ))
    ref = float(d.loc[d.is_ref, "energy_wh_harmonized"].median())
    fig.add_vline(x=np.log10(ref), line_dash="dash", line_color=INK, line_width=1,
                  annotation_text="short-chat reference",
                  annotation_font=dict(size=10, color=MUTED))
    ticks, labels = log_ticks(d.energy_wh_harmonized)
    fig.update_xaxes(tickvals=np.log10(ticks), ticktext=labels,
                     title="Harmonized energy (Wh, log scale)")
    fig.update_yaxes(title="Estimates")
    return style_fig(fig, height=330, legend=False,
                     margin=dict(l=8, r=8, t=26, b=8))


def short_chat_strip(E: pd.DataFrame) -> go.Figure:
    """A 1D scatter/strip plot; jitter only separates overlapping points."""
    d = E[(E.task == "chat_short") & E.energy_wh_harmonized.notna()].copy()
    order = (d.groupby("source_name").energy_wh_harmonized.median()
              .sort_values().index.tolist())
    pos = {s: i for i, s in enumerate(order)}
    rng = np.random.default_rng(7)
    fig = go.Figure()
    for is_ref, color, name in [(False, "#b9c6ca", "Outside reference set"),
                                (True, ACCENT, "Reference set")]:
        g = d[d.is_ref == bool(is_ref)]
        if g.empty:
            continue
        yj = np.array([pos[s] for s in g.source_name]) + rng.uniform(-0.22, 0.22, len(g))
        fig.add_trace(go.Scatter(
            x=g.energy_wh_harmonized, y=yj, mode="markers", name=name,
            marker=dict(color=color, size=9, opacity=0.85,
                        line=dict(color="white", width=0.8)),
            customdata=np.stack([g.source_name, g.model, g.estimate_id], axis=-1),
            hovertemplate=("<b>%{customdata[0]}</b><br>%{x:.3g} Wh"
                           "<br>%{customdata[1]} · %{customdata[2]}<extra></extra>"),
        ))
    ref = float(d.loc[d.is_ref, "energy_wh_harmonized"].median())
    fig.add_vline(x=ref, line_dash="dash", line_color=INK, line_width=1)
    fig.update_xaxes(type="log", title="Harmonized Wh per short chat answer (log)")
    fig.update_yaxes(tickvals=list(pos.values()), ticktext=list(pos.keys()),
                     autorange="reversed", title="")
    return style_fig(fig, height=380, margin=dict(l=8, r=8, t=8, b=8))


def source_family_heatmap(by_src: pd.DataFrame) -> go.Figure:
    """Qualitative × qualitative as a count matrix, sequential palette."""
    piv = by_src.pivot_table(index="source_name", columns="family", values="n",
                             aggfunc="sum", fill_value=0)
    cols = [f for f in FAM_ORDER if f in piv.columns]
    cols += [c for c in piv.columns if c not in cols]
    piv = piv.loc[piv.sum(axis=1).sort_values(ascending=False).index, cols]
    fig = go.Figure(go.Heatmap(
        z=piv.values, x=[FAM_LABEL.get(c, c) for c in piv.columns], y=piv.index,
        colorscale="Blues", zmin=0,
        colorbar=dict(title=dict(text="Estimates", font=dict(size=10)),
                      thickness=10, len=0.8),
        customdata=piv.values,
        hovertemplate="%{y} · %{x}<br>%{customdata} estimates<extra></extra>",
        xgap=2, ygap=2,
    ))
    fig.update_xaxes(title="", side="top", tickangle=-12)
    fig.update_yaxes(title="", autorange="reversed")
    return style_fig(fig, height=440, legend=False,
                     margin=dict(l=8, r=8, t=8, b=8))


def family_box_strip(E: pd.DataFrame) -> go.Figure:
    """Quantitative × qualitative — grouped boxes plus individual points."""
    d = E[E.energy_wh_harmonized.notna()].copy()
    order = [f for f in FAM_ORDER if f in d.family.unique()]
    pos = {f: i for i, f in enumerate(order)}
    rng = np.random.default_rng(11)
    fig = go.Figure()
    for fam in order:
        g = d[d.family == fam]
        fig.add_trace(go.Box(
            x=g.energy_wh_harmonized, y=[pos[fam]] * len(g), name=FAM_LABEL[fam],
            marker=dict(color=FAM_COLOR[fam]),
            line=dict(color=FAM_COLOR[fam], width=2),
            fillcolor=hex_to_rgba(FAM_COLOR[fam], 0.18),
            boxpoints=False, showlegend=False,
            hovertemplate=f"{FAM_LABEL[fam]}<br>%{{x:.3g}} Wh<extra></extra>",
        ))
        fig.add_trace(go.Scatter(
            x=g.energy_wh_harmonized,
            y=pos[fam] + rng.uniform(-0.16, 0.16, len(g)),
            mode="markers", showlegend=False,
            marker=dict(color=FAM_COLOR[fam], size=5, opacity=0.55,
                        line=dict(color="white", width=0.5)),
            hoverinfo="skip",
        ))
    fig.update_xaxes(type="log", title="Harmonized Wh per task (log)")
    fig.update_yaxes(tickvals=list(pos.values()),
                     ticktext=[FAM_LABEL[f] for f in order], autorange="reversed",
                     title="")
    return style_fig(fig, height=360, legend=False,
                     margin=dict(l=8, r=8, t=8, b=8))


def token_density(E: pd.DataFrame) -> go.Figure:
    """A 2D density contour for the same cloud as the tokens scatter."""
    d = E[(E.tokens > 0) & E.energy_wh_harmonized.notna()].copy()
    x, y = np.log10(d.tokens), np.log10(d.energy_wh_harmonized)
    fig = go.Figure(go.Histogram2dContour(
        x=x, y=y, colorscale="Blues", contours=dict(coloring="heatmap"),
        colorbar=dict(title=dict(text="Density", font=dict(size=10)),
                      thickness=10, len=0.8),
        hovertemplate="log10 tokens %{x:.2f}<br>log10 Wh %{y:.2f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=x, y=y, mode="markers", showlegend=False, hoverinfo="skip",
        marker=dict(color="rgba(0,0,0,0.22)", size=3),
    ))
    xt, xl = log_ticks(d.tokens)
    yt, yl = log_ticks(d.energy_wh_harmonized)
    fig.update_xaxes(tickvals=np.log10(xt), ticktext=xl,
                     title="Input + output tokens (log)")
    fig.update_yaxes(tickvals=np.log10(yt), ticktext=yl,
                     title="Harmonized Wh (log)")
    return style_fig(fig, height=380, legend=False,
                     margin=dict(l=8, r=8, t=8, b=8))


def correlation_heatmap(E: pd.DataFrame) -> go.Figure:
    """A diverging correlation matrix; Spearman resists the log skew."""
    d = E[(E.tokens > 0) & E.energy_wh_harmonized.notna()].copy()
    q = pd.DataFrame({
        "Log energy": np.log10(d.energy_wh_harmonized),
        "Log tokens": np.log10(d.tokens),
        "Boundary counted": d.operational_count,
        "Data year": d.data_year,
    })
    corr = q.corr(method="spearman", min_periods=20)
    z = corr.values
    text = [[f"{v:+.2f}" for v in row] for row in z]
    fig = go.Figure(go.Heatmap(
        z=z, x=corr.columns, y=corr.index, zmin=-1, zmax=1, zmid=0,
        colorscale="RdBu_r", text=text, texttemplate="%{text}",
        textfont=dict(size=11),
        colorbar=dict(title=dict(text="Spearman", font=dict(size=10)),
                      thickness=10, len=0.8),
        hovertemplate="%{y} · %{x}<br>rho = %{z:+.2f}<extra></extra>",
        xgap=2, ygap=2,
    ))
    fig.update_xaxes(title="", side="top", tickangle=-12)
    fig.update_yaxes(title="", autorange="reversed")
    return style_fig(fig, height=330, legend=False,
                     margin=dict(l=8, r=8, t=8, b=8))


def scatter_matrix(E: pd.DataFrame) -> go.Figure:
    """Four variables in 2D already, before reaching for 3D."""
    d = E[(E.tokens > 0) & E.energy_wh_harmonized.notna()].copy()
    d["Log energy"] = np.log10(d.energy_wh_harmonized)
    d["Log tokens"] = np.log10(d.tokens)
    d["Boundary counted"] = d.operational_count
    d["Data year"] = d.data_year
    fig = px.scatter_matrix(
        d, dimensions=["Log energy", "Log tokens", "Boundary counted", "Data year"],
        color="family", color_discrete_map=FAM_COLOR, opacity=0.7,
        hover_name="model", hover_data=["task", "source_name"],
        labels={"family": "Family"},
        title="Scatterplot matrix · four numeric variables, one colour channel",
    )
    fig.update_traces(diagonal_visible=False, marker=dict(size=4))
    return style_fig(fig, height=620, margin=dict(l=8, r=8, t=8, b=8))


def _norm01(values: pd.Series | np.ndarray) -> np.ndarray:
    """Min-max normalization for parallel coordinates."""
    v = np.asarray(values, dtype=float)
    v = np.nan_to_num(v, nan=np.nanmedian(v))
    lo, hi = float(v.min()), float(v.max())
    return (v - lo) / (hi - lo) if hi > lo else np.full_like(v, 0.5)


def parallel_coordinates(E: pd.DataFrame) -> go.Figure:
    """One normalized vertical axis per variable, one polyline per estimate."""
    d = E[(E.tokens > 0) & E.energy_wh_harmonized.notna()].copy()
    le, lt = np.log10(d.energy_wh_harmonized), np.log10(d.tokens)
    specs = [
        ("Energy<br>log Wh", le, f"{le.min():.3g}", f"{le.max():.3g}"),
        ("Tokens<br>log", lt, f"{lt.min():.0f}", f"{lt.max():.0f}"),
        ("Boundary<br>components", d.operational_count,
         str(int(d.operational_count.min())), str(int(d.operational_count.max()))),
        ("Data<br>year", d.data_year, str(int(d.data_year.min())),
         str(int(d.data_year.max()))),
    ]
    dims = []
    for label, values, t0, t1 in specs:
        v = np.asarray(values, dtype=float)
        dims.append(dict(label=label, values=_norm01(v), range=[0, 1],
                         tickvals=[0, 1], ticktext=[t0, t1]))
    codes = d.family.map({f: i for i, f in enumerate(FAM_ORDER)}).fillna(0).astype(int)
    n = len(FAM_ORDER) - 1
    colorscale = [[i / n, hex_to_rgba(FAM_COLOR[f], 0.55)]
                  for i, f in enumerate(FAM_ORDER)]
    fig = go.Figure(go.Parcoords(
        line=dict(color=codes, colorscale=colorscale, cmin=0, cmax=n,
                  showscale=False),
        dimensions=dims, labelfont=dict(size=11, color=INK),
        tickfont=dict(size=10, color=MUTED),
    ))
    return style_fig(fig, height=470, legend=False,
                     margin=dict(l=8, r=8, t=8, b=8))


def three_d_scatter(E: pd.DataFrame) -> go.Figure:
    """A true 3D scatter; rotation explores, the 2D plots measure."""
    d = E[(E.tokens > 0) & E.energy_wh_harmonized.notna()].copy()
    rng = np.random.default_rng(11)
    d["year_j"] = d.data_year + rng.uniform(-0.18, 0.18, len(d))
    fig = go.Figure()
    for fam in FAM_ORDER:
        g = d[d.family == fam]
        if g.empty:
            continue
        fig.add_trace(go.Scatter3d(
            x=np.log10(g.tokens), y=np.log10(g.energy_wh_harmonized), z=g.year_j,
            mode="markers", name=FAM_LABEL[fam],
            marker=dict(color=FAM_COLOR[fam], size=4, opacity=0.75,
                        line=dict(color="rgba(255,255,255,0.5)", width=0.3)),
            customdata=np.stack([g.model, g.task, g.data_year], axis=-1),
            hovertemplate=("<b>%{customdata[0]}</b><br>%{customdata[1]} · %{customdata[2]:.0f}"
                           "<br>%{x:.2f} log10 tokens · %{y:.2f} log10 Wh<extra></extra>"),
        ))
    fig.update_layout(scene=dict(
        xaxis_title="log10 tokens", yaxis_title="log10 Wh",
        zaxis_title="Data year (jittered)",
        xaxis=dict(showgrid=True, gridcolor=GRID),
        yaxis=dict(showgrid=True, gridcolor=GRID),
        zaxis=dict(showgrid=True, gridcolor=GRID),
    ))
    return style_fig(fig, height=520, margin=dict(l=0, r=0, t=8, b=0))


def estimate_treemap(E: pd.DataFrame) -> go.Figure:
    """Nested rectangles; area = estimates, colour = family."""
    counts = (E.groupby(["family", "label"]).size().reset_index(name="n"))
    fam_tot = counts.groupby("family").n.sum().sort_values(ascending=False)
    labels = [f"All {len(E)} estimates"]
    parents = [""]
    values = [int(len(E))]
    colors = [MUTED]
    fam_label = {}
    for fam, n in fam_tot.items():
        lab = f"{FAM_LABEL.get(fam, fam)} ({int(n)})"
        fam_label[fam] = lab
        labels.append(lab); parents.append(labels[0]); values.append(int(n))
        colors.append(FAM_COLOR.get(fam, "#999999"))
    for _, r in counts.sort_values(["family", "n"], ascending=[True, False]).iterrows():
        labels.append(str(r.label)); parents.append(fam_label[r.family])
        values.append(int(r.n)); colors.append(FAM_COLOR.get(r.family, "#999999"))
    fig = go.Figure(go.Treemap(
        labels=labels, parents=parents, values=values, branchvalues="total",
        marker=dict(colors=colors, line=dict(color="white", width=1)),
        textinfo="label+value", hovertemplate="%{label}<br>%{value} estimates<extra></extra>",
        maxdepth=3,
    ))
    return style_fig(fig, height=480, legend=False,
                     margin=dict(l=4, r=4, t=4, b=4))
