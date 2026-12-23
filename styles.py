"""SceneWise Pastel Cinematic Design System (CSS + Typography).

Exact Palette:
- Teal:             #6BB1AD
- Muted Blue-Grey:  #A7BCBD
- Warm Cream:       #EDECDB
- Soft Pink:        #E5A9A9
- Coral Pink:       #E6748E
- Periwinkle Blue:  #A7B7E5
- Lavender:         #C9B4E6
"""

from __future__ import annotations

import streamlit as st

PALETTE = {
    "teal": "#6BB1AD",
    "teal_dark": "#4D8E8A",
    "teal_soft": "#E2F0EE",
    "blue_grey": "#A7BCBD",
    "blue_grey_soft": "#E6ECEC",
    "cream": "#EDECDB",
    "ivory": "#FAF9F1",
    "ivory_alt": "#F3F2E5",
    "soft_pink": "#E5A9A9",
    "soft_pink_bg": "#F8EAEA",
    "coral": "#E6748E",
    "coral_bg": "#FCE8ED",
    "periwinkle": "#A7B7E5",
    "periwinkle_bg": "#ECEFF9",
    "lavender": "#C9B4E6",
    "lavender_bg": "#F2ECF9",
    "ink": "#223335",
    "ink_soft": "#4A5F61",
    "ink_muted": "#677B7D",
    "border": "#CFD8D5",
}


def inject_theme() -> None:
    """Inject SceneWise's custom pastel editorial CSS into Streamlit."""
    st.markdown(
        f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,400;1,600&family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,500;0,600;0,700;1,400&display=swap');

:root {{
    --sw-teal: {PALETTE['teal']};
    --sw-teal-dark: {PALETTE['teal_dark']};
    --sw-teal-soft: {PALETTE['teal_soft']};
    --sw-blue-grey: {PALETTE['blue_grey']};
    --sw-cream: {PALETTE['cream']};
    --sw-ivory: {PALETTE['ivory']};
    --sw-soft-pink: {PALETTE['soft_pink']};
    --sw-coral: {PALETTE['coral']};
    --sw-periwinkle: {PALETTE['periwinkle']};
    --sw-lavender: {PALETTE['lavender']};
    --sw-ink: {PALETTE['ink']};
    --sw-ink-soft: {PALETTE['ink_soft']};
    --sw-ink-muted: {PALETTE['ink_muted']};
    --sw-border: {PALETTE['border']};
}}

/* Global app background — warm cream script paper ambiance */
.stApp {{
    background-color: var(--sw-cream);
    background-image:
        radial-gradient(circle at 12% 8%, rgba(201, 180, 230, 0.20), transparent 34%),
        radial-gradient(circle at 88% 12%, rgba(107, 177, 173, 0.16), transparent 36%),
        radial-gradient(circle at 75% 88%, rgba(229, 169, 169, 0.16), transparent 38%),
        radial-gradient(rgba(167, 188, 189, 0.22) 0.7px, transparent 0.7px);
    background-size: 100% 100%, 100% 100%, 100% 100%, 24px 24px;
    color: var(--sw-ink);
    font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}}

/* Typography */
h1, h2, h3, .sw-serif {{
    font-family: 'Playfair Display', Georgia, serif !important;
    color: var(--sw-ink) !important;
    letter-spacing: -0.015em;
}}
.sw-editorial-italic {{
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-style: italic;
    font-weight: 500;
}}
p, li, label, span, div {{
    font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}}

/* Tighten default page padding subtly while keeping generous whitespace */
.block-container {{
    padding-top: 1.5rem !important;
    padding-bottom: 3rem !important;
    max-width: 1280px !important;
}}

/* Hide Streamlit footer & menu chrome while preserving sidebar toggle */
#MainMenu {{ visibility: hidden; }}
footer {{ visibility: hidden; }}
header[data-testid="stHeader"] {{
    background: rgba(237, 236, 219, 0.75) !important;
    backdrop-filter: blur(8px);
}}

/* Sidebar styling */
section[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, #E7ECE9 0%, #E3E5D8 55%, #E8E3EC 100%) !important;
    border-right: 1px solid var(--sw-border) !important;
}}
section[data-testid="stSidebar"] .stRadio > label {{
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: var(--sw-ink-muted);
    font-weight: 600;
}}
section[data-testid="stSidebar"] div[role="radiogroup"] label {{
    padding: 0.48rem 0.75rem;
    border-radius: 12px;
    margin-bottom: 2px;
    transition: all 0.2s ease;
    border: 1px solid transparent;
}}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {{
    background: rgba(107, 177, 173, 0.14);
    border-color: rgba(107, 177, 173, 0.28);
}}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {{
    background: var(--sw-teal) !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 12px rgba(107, 177, 173, 0.30);
}}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {{
    color: #FFFFFF !important;
    font-weight: 600;
}}
section[data-testid="stSidebar"] div[role="radiogroup"] input[type="radio"] {{
    display: none;
}}

/* Primary & Secondary Buttons */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {{
    border-radius: 999px !important;
    padding: 0.5rem 1.25rem !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    border: 1px solid var(--sw-border) !important;
    background: var(--sw-ivory) !important;
    color: var(--sw-ink) !important;
    transition: all 0.22s ease !important;
    box-shadow: 0 2px 8px rgba(34, 51, 53, 0.05) !important;
}}
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {{
    border-color: var(--sw-teal) !important;
    color: var(--sw-teal-dark) !important;
    transform: translateY(-1px);
    box-shadow: 0 6px 16px rgba(107, 177, 173, 0.20) !important;
}}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {{
    background: linear-gradient(135deg, #6BB1AD 0%, #589C98 100%) !important;
    color: #FFFFFF !important;
    border-color: #589C98 !important;
    box-shadow: 0 6px 18px rgba(107, 177, 173, 0.34) !important;
}}
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover {{
    background: linear-gradient(135deg, #5BA39F 0%, #4A8B87 100%) !important;
    color: #FFFFFF !important;
    transform: translateY(-2px);
    box-shadow: 0 10px 24px rgba(107, 177, 173, 0.42) !important;
}}

/* Inputs, Textareas, Selectboxes */
.stTextInput input, .stTextArea textarea, .stNumberInput input, div[data-baseweb="select"] > div {{
    background-color: var(--sw-ivory) !important;
    border: 1px solid var(--sw-border) !important;
    border-radius: 14px !important;
    color: var(--sw-ink) !important;
}}
.stTextInput input:focus, .stTextArea textarea:focus {{
    border-color: var(--sw-teal) !important;
    box-shadow: 0 0 0 3px rgba(107, 177, 173, 0.18) !important;
}}

/* File Uploader */
section[data-testid="stFileUploaderDropzone"] {{
    background: linear-gradient(145deg, #FAF9F1 0%, #EEF3F2 100%) !important;
    border: 2px dashed var(--sw-teal) !important;
    border-radius: 20px !important;
    padding: 1.4rem !important;
}}

/* Expanders */
div[data-testid="stExpander"] {{
    background: var(--sw-ivory) !important;
    border: 1px solid var(--sw-border) !important;
    border-radius: 16px !important;
    box-shadow: 0 3px 12px rgba(34, 51, 53, 0.04);
    overflow: hidden;
}}

/* Tabs */
button[data-baseweb="tab"] {{
    font-weight: 600 !important;
    color: var(--sw-ink-soft) !important;
    padding: 0.5rem 1rem !important;
}}
button[data-baseweb="tab"][aria-selected="true"] {{
    color: var(--sw-teal-dark) !important;
}}

/* Custom SceneWise Components */
.sw-brand {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 4px 2px 14px;
}}
.sw-brand-mark {{
    width: 36px;
    height: 36px;
    border-radius: 11px;
    background: linear-gradient(135deg, #6BB1AD 0%, #A7B7E5 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #fff;
    font-family: 'Playfair Display', serif;
    font-weight: 700;
    font-size: 18px;
    box-shadow: 0 4px 12px rgba(107, 177, 173, 0.35);
    flex-shrink: 0;
}}
.sw-brand-text {{
    font-family: 'Playfair Display', serif;
    font-weight: 700;
    font-size: 1.15rem;
    letter-spacing: 0.08em;
    color: var(--sw-ink);
    line-height: 1.1;
}}
.sw-brand-sub {{
    font-size: 0.68rem;
    color: var(--sw-ink-muted);
    letter-spacing: 0.06em;
    text-transform: uppercase;
}}

/* Cards */
.sw-card {{
    background: var(--sw-ivory);
    border: 1px solid var(--sw-border);
    border-radius: 20px;
    padding: 1.35rem 1.5rem;
    box-shadow: 0 8px 24px rgba(34, 51, 53, 0.05);
    transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
    margin-bottom: 1rem;
}}
.sw-card:hover {{
    transform: translateY(-2px);
    box-shadow: 0 12px 30px rgba(34, 51, 53, 0.08);
    border-color: var(--sw-blue-grey);
}}
.sw-card-soft {{
    background: linear-gradient(145deg, rgba(250,249,241,0.96) 0%, rgba(242,236,249,0.55) 100%);
    border: 1px solid #DDD4E9;
    border-radius: 20px;
    padding: 1.35rem 1.5rem;
    margin-bottom: 1rem;
}}

/* Hero Banner */
.sw-hero {{
    position: relative;
    background: linear-gradient(135deg, rgba(250,249,241,0.96) 0%, rgba(232,242,241,0.90) 55%, rgba(242,236,249,0.88) 100%);
    border: 1px solid var(--sw-border);
    border-radius: 26px;
    padding: 2.2rem 2.4rem;
    box-shadow: 0 16px 40px rgba(34, 51, 53, 0.07);
    overflow: hidden;
    margin-bottom: 1.6rem;
}}
.sw-hero-kicker {{
    display: inline-block;
    background: rgba(107, 177, 173, 0.16);
    color: var(--sw-teal-dark);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    padding: 0.34rem 0.9rem;
    border-radius: 999px;
    border: 1px solid rgba(107, 177, 173, 0.32);
    margin-bottom: 0.9rem;
}}
.sw-hero-title {{
    font-family: 'Playfair Display', Georgia, serif;
    font-size: clamp(2.1rem, 3.6vw, 3.35rem);
    font-weight: 700;
    line-height: 1.12;
    color: var(--sw-ink);
    margin: 0 0 0.8rem 0;
}}
.sw-hero-sub {{
    font-size: 1.04rem;
    line-height: 1.62;
    color: var(--sw-ink-soft);
    max-width: 580px;
    margin: 0;
}}

/* Welcome / Page Header Banner */
.sw-page-banner {{
    position: relative;
    border-radius: 22px;
    overflow: hidden;
    border: 1px solid var(--sw-border);
    box-shadow: 0 10px 28px rgba(34, 51, 53, 0.06);
    margin-bottom: 1.4rem;
    min-height: 132px;
    display: flex;
    align-items: center;
    background-size: cover;
    background-position: center;
}}
.sw-page-banner-overlay {{
    width: 100%;
    padding: 1.55rem 1.9rem;
    background: linear-gradient(90deg, rgba(250, 249, 241, 0.95) 0%, rgba(250, 249, 241, 0.82) 55%, rgba(242, 236, 249, 0.45) 100%);
}}
.sw-page-banner h1 {{
    font-size: 1.95rem;
    margin: 0 0 0.25rem 0;
    line-height: 1.18;
}}
.sw-page-banner p {{
    margin: 0;
    color: var(--sw-ink-soft);
    font-size: 0.96rem;
}}

/* KPI Metric Cards */
.sw-kpi {{
    background: var(--sw-ivory);
    border: 1px solid var(--sw-border);
    border-radius: 20px;
    padding: 1.2rem 1.3rem;
    box-shadow: 0 6px 20px rgba(34, 51, 53, 0.05);
    position: relative;
    overflow: hidden;
    height: 100%;
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}}
.sw-kpi:hover {{
    transform: translateY(-2px);
    box-shadow: 0 10px 26px rgba(34, 51, 53, 0.08);
}}
.sw-kpi-bar {{
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 4px;
}}
.sw-kpi-label {{
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--sw-ink-muted);
    font-weight: 600;
    margin-bottom: 0.35rem;
}}
.sw-kpi-value {{
    font-family: 'Playfair Display', Georgia, serif;
    font-size: 2.2rem;
    font-weight: 700;
    color: var(--sw-ink);
    line-height: 1.05;
}}
.sw-kpi-foot {{
    font-size: 0.78rem;
    color: var(--sw-ink-soft);
    margin-top: 0.35rem;
}}

/* Feature Cards */
.sw-feature-card {{
    background: var(--sw-ivory);
    border: 1px solid var(--sw-border);
    border-radius: 20px;
    padding: 1.35rem 1.4rem;
    height: 100%;
    box-shadow: 0 6px 18px rgba(34, 51, 53, 0.04);
    transition: all 0.24s ease;
    margin-bottom: 0.85rem;
}}
.sw-feature-card:hover {{
    transform: translateY(-3px);
    border-color: var(--sw-teal);
    box-shadow: 0 12px 26px rgba(107, 177, 173, 0.16);
}}
.sw-feature-icon {{
    width: 42px;
    height: 42px;
    border-radius: 13px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.2rem;
    margin-bottom: 0.85rem;
}}
.sw-feature-title {{
    font-family: 'Playfair Display', Georgia, serif;
    font-size: 1.16rem;
    font-weight: 600;
    color: var(--sw-ink);
    margin-bottom: 0.35rem;
}}
.sw-feature-desc {{
    font-size: 0.89rem;
    color: var(--sw-ink-soft);
    line-height: 1.5;
    margin: 0;
}}

/* Workflow Steps */
.sw-step {{
    background: var(--sw-ivory);
    border: 1px solid var(--sw-border);
    border-radius: 18px;
    padding: 1.1rem 1rem;
    text-align: center;
    height: 100%;
    box-shadow: 0 4px 14px rgba(34, 51, 53, 0.04);
}}
.sw-step-num {{
    width: 32px;
    height: 32px;
    border-radius: 50%;
    margin: 0 auto 0.55rem;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    font-size: 0.84rem;
    color: #fff;
}}

/* Pills / Badges */
.sw-pill {{
    display: inline-block;
    padding: 0.22rem 0.68rem;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.03em;
    margin-right: 0.35rem;
    margin-bottom: 0.25rem;
}}
.sw-pill-high {{ background: #E6748E; color: #FFFFFF; }}
.sw-pill-medium {{ background: #E5A9A9; color: #3D2020; }}
.sw-pill-low {{ background: #A7B7E5; color: #1F2B4D; }}
.sw-pill-teal {{ background: #E2F0EE; color: #2B5E5B; border: 1px solid rgba(107,177,173,0.4); }}
.sw-pill-lavender {{ background: #F2ECF9; color: #463268; border: 1px solid rgba(201,180,230,0.55); }}
.sw-pill-grey {{ background: #E6ECEC; color: #3A4D4F; }}
.sw-pill-coral-soft {{ background: #FCE8ED; color: #8A2942; border: 1px solid rgba(230,116,142,0.4); }}

/* Demo mode notice banner */
.sw-demo-banner {{
    background: linear-gradient(90deg, #F2ECF9 0%, #ECEFF9 100%);
    border: 1px solid #C9B4E6;
    border-left: 5px solid #C9B4E6;
    border-radius: 14px;
    padding: 0.75rem 1.1rem;
    font-size: 0.86rem;
    color: #362A4F;
    margin-bottom: 1rem;
}}

/* Contradiction Report Card */
.sw-ct-card {{
    background: var(--sw-ivory);
    border: 1px solid var(--sw-border);
    border-radius: 20px;
    padding: 1.35rem 1.5rem;
    margin-bottom: 1rem;
    box-shadow: 0 8px 24px rgba(34, 51, 53, 0.05);
}}
.sw-ct-evidence {{
    background: #F4F3E7;
    border: 1px solid #E1DFCD;
    border-radius: 12px;
    padding: 0.75rem 1rem;
    font-size: 0.86rem;
    color: var(--sw-ink);
    margin: 0.6rem 0;
}}
.sw-ct-fix {{
    background: #E8F4F2;
    border-left: 4px solid #6BB1AD;
    border-radius: 10px;
    padding: 0.7rem 1rem;
    font-size: 0.88rem;
    color: #214946;
    margin-top: 0.6rem;
}}

/* Timeline Node */
.sw-tl-item {{
    position: relative;
    background: var(--sw-ivory);
    border: 1px solid var(--sw-border);
    border-left: 4px solid #6BB1AD;
    border-radius: 16px;
    padding: 1rem 1.25rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 4px 14px rgba(34, 51, 53, 0.04);
}}
.sw-tl-item.conflict {{
    border-left-color: #E6748E;
    background: #FDF7F8;
}}

/* Floating cinematic chips on Landing */
@keyframes swFloat {{
    0%, 100% {{ transform: translateY(0px); }}
    50% {{ transform: translateY(-6px); }}
}}
.sw-float-strip {{
    display: flex;
    flex-wrap: wrap;
    gap: 0.6rem;
    margin-top: 1.1rem;
}}
.sw-float-chip {{
    background: rgba(255, 255, 255, 0.72);
    border: 1px solid rgba(167, 188, 189, 0.45);
    backdrop-filter: blur(6px);
    padding: 0.35rem 0.85rem;
    border-radius: 999px;
    font-size: 0.76rem;
    color: var(--sw-ink-soft);
    font-weight: 500;
    animation: swFloat 5s ease-in-out infinite;
}}

/* Image frame */
.sw-img-frame {{
    border-radius: 22px;
    overflow: hidden;
    border: 1px solid var(--sw-border);
    box-shadow: 0 14px 34px rgba(34, 51, 53, 0.10);
    background: var(--sw-ivory);
}}
.sw-img-frame img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}}

/* Responsive adjustments */
@media (max-width: 768px) {{
    .sw-hero {{ padding: 1.4rem 1.25rem; }}
    .sw-hero-title {{ font-size: 1.85rem; }}
    .sw-page-banner h1 {{ font-size: 1.5rem; }}
    .sw-kpi-value {{ font-size: 1.75rem; }}
}}
</style>
        """,
        unsafe_allow_html=True,
    )
