"""Reusable UI components, image helpers, and Plotly charts for SceneWise."""

from __future__ import annotations

import base64
import html
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

import plotly.graph_objects as go
import streamlit as st

from backend.config import ASSETS_DIR
from frontend.styles import PALETTE


@lru_cache(maxsize=12)
def get_image_data_uri(filename: str) -> str:
    """Return a base64 data URI for a local asset image so it renders reliably everywhere."""
    path: Path = ASSETS_DIR / filename
    if not path.exists():
        return ""
    ext = path.suffix.lstrip(".").lower()
    mime = "jpeg" if ext in {"jpg", "jpeg"} else ext
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/{mime};base64,{encoded}"


def render_brand_logo(compact: bool = False) -> None:
    sub = "" if compact else '<div class="sw-brand-sub">AI Script Continuity</div>'
    st.markdown(
        f"""
        <div class="sw-brand">
            <div class="sw-brand-mark">S</div>
            <div>
                <div class="sw-brand-text">SCENEWISE</div>
                {sub}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_banner(title: str, subtitle: str, image_file: str = "banner.jpg", kicker: str = "") -> None:
    uri = get_image_data_uri(image_file)
    bg_style = f"background-image: url('{uri}');" if uri else "background: linear-gradient(120deg,#FAF9F1,#E2F0EE,#F2ECF9);"
    kicker_html = f'<div class="sw-hero-kicker" style="margin-bottom:0.45rem;">{html.escape(kicker)}</div>' if kicker else ""
    st.markdown(
        f"""
        <div class="sw-page-banner" style="{bg_style}">
            <div class="sw-page-banner-overlay">
                {kicker_html}
                <h1>{html.escape(title)}</h1>
                <p>{html.escape(subtitle)}</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_demo_notice(is_demo_key: bool, is_demo_project: bool = False) -> None:
    if not is_demo_key and not is_demo_project:
        return
    if is_demo_key:
        msg = (
            "<strong>Demo Mode Active:</strong> <code>GEMINI_API_KEY</code> is not configured. "
            "Upload, parsing, SQLite/Qdrant indexing, and retrieval run live; AI synthesis uses clearly "
            "labelled local previews until you add a key in <strong>Settings</strong> or <code>.env</code>."
        )
    else:
        msg = (
            "<strong>Sample Project:</strong> You are viewing <em>The Glass Meridian (Demo Sample)</em>. "
            "Create your own project or upload episodes in <strong>Upload Scripts</strong> to analyze your scripts."
        )
    st.markdown(f'<div class="sw-demo-banner">✦ {msg}</div>', unsafe_allow_html=True)


def render_kpi_card(label: str, value: str | int, foot: str, accent_hex: str) -> None:
    st.markdown(
        f"""
        <div class="sw-kpi">
            <div class="sw-kpi-bar" style="background:{accent_hex};"></div>
            <div class="sw-kpi-label">{html.escape(label)}</div>
            <div class="sw-kpi-value">{html.escape(str(value))}</div>
            <div class="sw-kpi-foot">{html.escape(foot)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def severity_pill(severity: str) -> str:
    low = severity.lower()
    if "high" in low:
        cls = "sw-pill-high"
    elif "medium" in low:
        cls = "sw-pill-medium"
    else:
        cls = "sw-pill-low"
    return f'<span class="sw-pill {cls}">{html.escape(severity.upper())}</span>'


def status_pill(status: str) -> str:
    low = status.lower()
    if "confirmed" in low:
        cls = "sw-pill-coral-soft"
    elif "possible" in low:
        cls = "sw-pill-lavender"
    else:
        cls = "sw-pill-grey"
    return f'<span class="sw-pill {cls}">{html.escape(status)}</span>'


def review_pill(review: str) -> str:
    low = review.lower()
    if "accepted" in low or "reviewed" in low:
        cls = "sw-pill-teal"
    elif "dismissed" in low:
        cls = "sw-pill-grey"
    else:
        cls = "sw-pill-grey"
    return f'<span class="sw-pill {cls}">{html.escape(review)}</span>'


def make_category_donut(category_counts: Dict[str, int]) -> go.Figure:
    """Donut chart showing contradictions by narrative category."""
    labels_order = [
        ("Character Contradictions", PALETTE["lavender"]),
        ("Object Continuity Errors", PALETTE["coral"]),
        ("Timeline Conflicts", PALETTE["periwinkle"]),
        ("Dialogue Inconsistencies", PALETTE["soft_pink"]),
        ("Storyline Contradictions", PALETTE["teal"]),
    ]
    labels, values, colors = [], [], []
    for lbl, col in labels_order:
        count = 0
        for k, v in category_counts.items():
            if lbl.split()[0].lower() in k.lower():
                count += v
        if count > 0:
            labels.append(lbl.replace(" Contradictions", "").replace(" Continuity Errors", "").replace(" Conflicts", "").replace(" Inconsistencies", ""))
            values.append(count)
            colors.append(col)

    if not values:
        labels = ["No Issues Yet"]
        values = [1]
        colors = [PALETTE["blue_grey"]]

    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.62,
                marker=dict(colors=colors, line=dict(color=PALETTE["ivory"], width=3)),
                textinfo="label+value" if category_counts else "none",
                textfont=dict(size=12, color=PALETTE["ink"], family="DM Sans"),
                hovertemplate="%{label}: %{value}<extra></extra>",
            )
        ]
    )
    total = sum(category_counts.values())
    fig.update_layout(
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.18, xanchor="center", x=0.5, font=dict(size=11.5, color=PALETTE["ink_soft"])),
        margin=dict(t=12, b=36, l=12, r=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=300,
        annotations=[
            dict(
                text=f"<b>{total}</b><br><span style='font-size:11px;color:#677B7D;'>Findings</span>",
                x=0.5,
                y=0.5,
                font=dict(size=22, color=PALETTE["ink"], family="Playfair Display"),
                showarrow=False,
            )
        ],
    )
    return fig


def make_severity_bar(severity_counts: Dict[str, int]) -> go.Figure:
    """Horizontal bar chart for High / Medium / Low severity distribution."""
    cats = ["Low", "Medium", "High"]
    vals = [severity_counts.get(c, 0) for c in cats]
    cols = [PALETTE["periwinkle"], PALETTE["soft_pink"], PALETTE["coral"]]

    fig = go.Figure(
        data=[
            go.Bar(
                x=vals,
                y=cats,
                orientation="h",
                marker=dict(color=cols, cornerradius=10, line=dict(width=0)),
                text=vals,
                textposition="outside",
                textfont=dict(color=PALETTE["ink"], size=13, family="DM Sans"),
                hovertemplate="%{y} Severity: %{x}<extra></extra>",
            )
        ]
    )
    max_val = max(vals) if vals else 1
    fig.update_layout(
        margin=dict(t=16, b=20, l=14, r=28),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=260,
        xaxis=dict(
            showgrid=True,
            gridcolor="rgba(167,188,189,0.28)",
            zeroline=False,
            range=[0, max(3, max_val + 1)],
            tickfont=dict(color=PALETTE["ink_muted"], size=11),
            dtick=1,
        ),
        yaxis=dict(tickfont=dict(color=PALETTE["ink"], size=13, family="DM Sans")),
    )
    return fig


def make_empty_state(title: str, message: str, image_file: str = "reel.jpg") -> None:
    uri = get_image_data_uri(image_file)
    img_html = (
        f'<img src="{uri}" alt="" style="width:92px;height:92px;border-radius:18px;object-fit:cover;border:1px solid #CFD8D5;margin-bottom:0.8rem;" />'
        if uri
        else ""
    )
    st.markdown(
        f"""
        <div class="sw-card" style="text-align:center;padding:2.2rem 1.8rem;">
            {img_html}
            <h3 style="margin:0.2rem 0 0.4rem;">{html.escape(title)}</h3>
            <p style="color:#4A5F61;max-width:460px;margin:0 auto;font-size:0.93rem;">{html.escape(message)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
