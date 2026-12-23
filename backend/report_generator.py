"""Report statistics and export generators (JSON, CSV, Markdown, printable HTML)."""

from __future__ import annotations

import csv
import html
import io
import json
from collections import Counter
from typing import Dict, List

from backend.models import AnalysisReport, ContradictionItem, Project


def compute_report_breakdown(contradictions: List[ContradictionItem]) -> Dict[str, Dict[str, int]]:
    categories = Counter()
    severities = Counter()
    statuses = Counter()
    review_states = Counter()

    for c in contradictions:
        categories[c.category] += 1
        sev = c.severity.value if hasattr(c.severity, "value") else str(c.severity)
        fst = c.finding_status.value if hasattr(c.finding_status, "value") else str(c.finding_status)
        rst = c.review_status.value if hasattr(c.review_status, "value") else str(c.review_status)
        severities[sev] += 1
        statuses[fst] += 1
        review_states[rst] += 1

    return {
        "categories": dict(categories),
        "severities": dict(severities),
        "finding_statuses": dict(statuses),
        "review_states": dict(review_states),
    }


def export_json(project: Project, contradictions: List[ContradictionItem], report: AnalysisReport | None = None) -> str:
    payload = {
        "application": "SceneWise – AI Script Continuity Analyzer",
        "project": project.model_dump(),
        "report": report.model_dump() if report else None,
        "summary_stats": compute_report_breakdown(contradictions),
        "contradictions": [c.model_dump(mode="json") for c in contradictions],
    }
    return json.dumps(payload, indent=2)


def export_csv(contradictions: List[ContradictionItem]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "ID",
            "Title",
            "Category",
            "Severity",
            "Finding Status",
            "Review Status",
            "Episodes",
            "Scene IDs",
            "Description",
            "Explanation",
            "Evidence",
            "Suggested Correction",
            "Confidence Score",
            "Demo Mode",
        ]
    )
    for c in contradictions:
        writer.writerow(
            [
                c.id,
                c.title,
                c.category,
                c.severity.value if hasattr(c.severity, "value") else str(c.severity),
                c.finding_status.value if hasattr(c.finding_status, "value") else str(c.finding_status),
                c.review_status.value if hasattr(c.review_status, "value") else str(c.review_status),
                ", ".join(f"EP{e:02d}" for e in c.episode_numbers),
                ", ".join(r.scene_id for r in c.scene_references),
                c.description,
                c.explanation,
                " | ".join(c.evidence),
                c.suggested_correction,
                "" if c.confidence_score is None else c.confidence_score,
                "Yes" if c.is_demo else "No",
            ]
        )
    return buf.getvalue()


def export_markdown(project: Project, contradictions: List[ContradictionItem], report: AnalysisReport | None = None) -> str:
    lines = [
        f"# SceneWise Continuity Report — {project.name}",
        f"**Series:** {project.series_title or project.name}",
        f"**Generated Findings:** {len(contradictions)}",
        "",
    ]
    if report:
        lines.extend(
            [
                f"## Report Summary ({report.title})",
                f"- **Mode:** {report.analysis_mode.upper()} ({report.model_used})",
                f"- **Category:** {report.category}",
                f"- **Scenes Retrieved:** {report.scenes_retrieved}",
                "",
                report.summary,
                "",
            ]
        )
    if not contradictions:
        lines.append("_No contradictions recorded in this report scope._")
        return "\n".join(lines)

    for c in contradictions:
        sev = c.severity.value if hasattr(c.severity, "value") else str(c.severity)
        fst = c.finding_status.value if hasattr(c.finding_status, "value") else str(c.finding_status)
        rst = c.review_status.value if hasattr(c.review_status, "value") else str(c.review_status)
        lines.extend(
            [
                f"---",
                f"### {c.id}: {c.title or c.category}",
                f"- **Category:** {c.category}",
                f"- **Severity:** {sev}",
                f"- **Classification:** {fst}",
                f"- **Review Status:** {rst}",
                f"- **Scenes:** {', '.join(f'EP{r.episode_number:02d} {r.scene_id}' for r in c.scene_references) or 'N/A'}",
                f"",
                f"**Description:** {c.description}",
                f"",
                f"**Explanation:** {c.explanation}",
                f"",
                "**Evidence:**",
            ]
        )
        for ev in c.evidence:
            lines.append(f"- {ev}")
        lines.extend(
            [
                "",
                f"**Suggested Correction:** {c.suggested_correction}",
                "",
            ]
        )
    return "\n".join(lines)


def export_html(project: Project, contradictions: List[ContradictionItem], report: AnalysisReport | None = None) -> str:
    """Create a pastel-editorial printable HTML report using SceneWise's exact palette."""
    badge_color = {"High": "#E6748E", "Medium": "#E5A9A9", "Low": "#A7B7E5"}
    cards_html = []
    for c in contradictions:
        sev = c.severity.value if hasattr(c.severity, "value") else str(c.severity)
        fst = c.finding_status.value if hasattr(c.finding_status, "value") else str(c.finding_status)
        rst = c.review_status.value if hasattr(c.review_status, "value") else str(c.review_status)
        ev_li = "".join(f"<li>{html.escape(e)}</li>" for e in c.evidence)
        refs = ", ".join(f"EP{r.episode_number:02d} · {r.scene_id}" for r in c.scene_references)
        col = badge_color.get(sev, "#A7BCBD")
        cards_html.append(
            f"""
            <article class="card">
              <div class="meta">
                <span class="cid">{html.escape(c.id)}</span>
                <span class="pill" style="background:{col};color:#fff;">{html.escape(sev.upper())}</span>
                <span class="pill soft">{html.escape(c.category)}</span>
                <span class="pill lav">{html.escape(fst)}</span>
                <span class="pill muted">{html.escape(rst)}</span>
              </div>
              <h3>{html.escape(c.title or c.category)}</h3>
              <p class="refs"><strong>Scenes:</strong> {html.escape(refs or "N/A")}</p>
              <p><strong>Description:</strong> {html.escape(c.description)}</p>
              <p><strong>Explanation:</strong> {html.escape(c.explanation)}</p>
              <div class="evidence"><strong>Script Evidence:</strong><ul>{ev_li}</ul></div>
              <div class="fix"><strong>Suggested Correction:</strong> {html.escape(c.suggested_correction)}</div>
            </article>
            """
        )

    summary_html = html.escape(report.summary) if report else f"Total findings: {len(contradictions)}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>SceneWise Report – {html.escape(project.name)}</title>
<style>
  body {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; background:#EDECDB; color:#243436; margin:0; padding:36px; line-height:1.55; }}
  .wrap {{ max-width:920px; margin:0 auto; }}
  header {{ background:#ffffff; border:1px solid #C9D3CE; border-radius:20px; padding:28px 32px; margin-bottom:24px; border-top:6px solid #6BB1AD; }}
  h1 {{ font-family: Georgia, serif; margin:0 0 6px; font-size:28px; color:#1E2E30; }}
  .sub {{ color:#526769; margin:0 0 12px; font-size:14px; }}
  .summary {{ background:#F7F6EC; border-left:4px solid #C9B4E6; padding:12px 16px; border-radius:10px; font-size:14px; }}
  .card {{ background:#ffffff; border:1px solid #D3DAD7; border-radius:18px; padding:22px 26px; margin-bottom:16px; box-shadow:0 4px 16px rgba(36,52,54,0.05); }}
  .card h3 {{ font-family:Georgia, serif; margin:10px 0 8px; font-size:20px; }}
  .meta {{ display:flex; flex-wrap:wrap; gap:8px; align-items:center; }}
  .cid {{ font-weight:700; color:#6BB1AD; font-size:13px; margin-right:6px; }}
  .pill {{ padding:3px 10px; border-radius:999px; font-size:11px; font-weight:600; }}
  .pill.soft {{ background:#E8F1F0; color:#243436; }}
  .pill.lav {{ background:#EFE9F8; color:#3B2F56; }}
  .pill.muted {{ background:#E4EAEB; color:#3D5153; }}
  .refs {{ color:#526769; font-size:13px; }}
  .evidence {{ background:#F9F8F1; padding:10px 14px; border-radius:10px; font-size:13px; margin:10px 0; }}
  .fix {{ background:#EAF5F4; border-left:4px solid #6BB1AD; padding:10px 14px; border-radius:8px; font-size:13.5px; }}
  footer {{ text-align:center; font-size:12px; color:#5F7375; margin-top:28px; }}
</style>
</head>
<body>
  <div class="wrap">
    <header>
      <h1>SCENEWISE · Continuity Report</h1>
      <p class="sub">{html.escape(project.name)} — {html.escape(project.series_title or project.name)} · {len(contradictions)} finding(s)</p>
      <div class="summary">{summary_html}</div>
    </header>
    {''.join(cards_html) or '<div class="card"><p>No contradictions recorded.</p></div>'}
    <footer>Generated by SceneWise – AI Script Continuity Analyzer · Every scene matters. Every detail connects.</footer>
  </div>
</body>
</html>"""
