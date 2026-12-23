"""Page 11: About the Project & RAG System Architecture."""

from __future__ import annotations

import html
import streamlit as st

from backend.rag_service import SceneWiseService
from frontend.components import get_image_data_uri, render_page_banner
from frontend.styles import PALETTE


def render_about(service: SceneWiseService, navigate) -> None:
    render_page_banner(
        "About SceneWise",
        "AI-Powered Script Continuity and Narrative Consistency Analysis System Using Retrieval-Augmented Generation.",
        image_file="studio.jpg",
        kicker="Project Architecture & Research",
    )

    c_left, c_right = st.columns([1.25, 1], gap="large")
    with c_left:
        st.markdown(
            """
            <div class="sw-card">
                <h3 style="margin-top:0;">Problem Statement</h3>
                <p style="color:#4A5F61;font-size:0.95rem;line-height:1.65;">
                    Long-form television and streaming scripts contain deeply interconnected scenes, characters,
                    events, promises, and physical props spanning dozens of episodes. Manual continuity checking is
                    time-consuming and error-prone. <strong>SceneWise</strong> pairs structured scene extraction,
                    semantic vector retrieval (RAG), and Gemini 2.5 Flash reasoning to detect narrative
                    inconsistencies efficiently while citing real script evidence.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="sw-card-soft">
                <h3 style="margin-top:0;">Project Objectives</h3>
                <ol style="color:#36494B;font-size:0.93rem;line-height:1.75;padding-left:1.3rem;">
                    <li>Understand narrative consistency requirements and AI continuity system design.</li>
                    <li>Develop multi-format script data processing, metadata extraction, and semantic indexing.</li>
                    <li>Implement a grounded AI contradiction detection engine using LlamaIndex, Qdrant, and Gemini 2.5 Flash.</li>
                    <li>Analyze and optimize hybrid retrieval performance (semantic + exact entity matching).</li>
                    <li>Evaluate, validate (Pydantic JSON schemas), and deploy an editorial SaaS web application.</li>
                </ol>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c_right:
        uri = get_image_data_uri("reel.jpg")
        if uri:
            st.markdown(
                f'<div class="sw-img-frame" style="height:280px;margin-bottom:1rem;"><img src="{uri}" alt="SceneWise cinema reel"/></div>',
                unsafe_allow_html=True,
            )
        st.markdown("#### Technology Stack")
        stack = [
            ("Python", PALETTE["teal_soft"]),
            ("Streamlit", PALETTE["coral_bg"]),
            ("LlamaIndex", PALETTE["lavender_bg"]),
            ("Qdrant Vector DB", PALETTE["periwinkle_bg"]),
            ("BAAI/bge-small-en-v1.5", PALETTE["lavender_bg"]),
            ("Gemini 2.5 Flash", PALETTE["teal_soft"]),
            ("Pydantic v2", PALETTE["soft_pink_bg"]),
            ("SQLite + JSON", "#EFF3F3"),
            ("Plotly & NetworkX", PALETTE["periwinkle_bg"]),
        ]
        pills = "".join(
            f'<span class="sw-pill" style="background:{bg};color:#223335;padding:0.4rem 0.9rem;font-size:0.82rem;border:1px solid #CFD8D5;">{html.escape(name)}</span>'
            for name, bg in stack
        )
        st.markdown(f'<div class="sw-card">{pills}</div>', unsafe_allow_html=True)

    st.markdown("### System Architecture Workflow")
    pipeline = [
        ("1", PALETTE["teal"], "Uploaded Scripts", "JSON, TXT, PDF, DOCX"),
        ("2", PALETTE["blue_grey"], "Scene Extraction", "data_processor.py"),
        ("3", PALETTE["periwinkle"], "Embeddings", "BGE-small-en-v1.5"),
        ("4", PALETTE["lavender"], "Qdrant Storage", "vector_store.py"),
        ("5", PALETTE["teal"], "Hybrid Retrieval", "retrieval.py"),
        ("6", PALETTE["soft_pink"], "Gemini 2.5 Flash", "contradiction_detector.py"),
        ("7", PALETTE["coral"], "Validated Report", "Pydantic + Exports"),
    ]
    pcols = st.columns(len(pipeline), gap="small")
    for col, (num, color, title, mod) in zip(pcols, pipeline):
        with col:
            st.markdown(
                f"""
                <div class="sw-step" style="padding:0.9rem 0.55rem;">
                    <div class="sw-step-num" style="background:{color};">{num}</div>
                    <div style="font-family:'Playfair Display',serif;font-weight:600;font-size:0.92rem;color:#223335;">{html.escape(title)}</div>
                    <div style="font-size:0.72rem;color:#677B7D;margin-top:0.25rem;"><code>{html.escape(mod)}</code></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown(
        """
        <div class="sw-card" style="margin-top:1rem;">
            <strong>Editorial Visual Note:</strong> The supplied Pinterest inspiration links redirected through Pinterest's gated API URL shortener and could not be embedded reliably without risking broken images. SceneWise therefore ships with bespoke local pastel-cinematic editorial visuals tailored strictly to the brand palette (<code>#6BB1AD</code>, <code>#A7BCBD</code>, <code>#EDECDB</code>, <code>#E5A9A9</code>, <code>#E6748E</code>, <code>#A7B7E5</code>, <code>#C9B4E6</code>).
        </div>
        """,
        unsafe_allow_html=True,
    )
