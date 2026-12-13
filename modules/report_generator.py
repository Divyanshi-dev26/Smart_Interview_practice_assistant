"""Session report builder and privacy-safe Markdown export."""

from __future__ import annotations

import html
from collections import Counter
from pathlib import Path
from typing import Any

from database.db import DatabaseManager


def build_session_report(db: DatabaseManager, session_id: int) -> dict[str, Any]:
    """Assemble a complete session report dict from saved database records."""
    session = db.get_session(session_id)
    if not session:
        raise ValueError(f"Interview session {session_id} was not found.")

    details = db.get_session_details(session_id)
    if details:
        avg_rel = round(sum(d["relevance_score"] for d in details) / len(details), 2)
        avg_cov = round(sum(d["coverage_score"] for d in details) / len(details), 2)
        avg_comp = round(sum(d["completeness_score"] for d in details) / len(details), 2)
        avg_clar = round(sum(d["clarity_score"] for d in details) / len(details), 2)
        overall = round(sum(d["total_score"] for d in details) / len(details), 2)
    else:
        avg_rel = avg_cov = avg_comp = avg_clar = overall = 0.0

    missed_counts: Counter[str] = Counter()
    for item in details:
        for concept in item.get("missing_concepts", []):
            missed_counts[concept] += 1

    if missed_counts:
        top_missing = [name for name, _ in missed_counts.most_common(3)]
        next_step = (
            f"Revisit {', '.join(top_missing)} and practice explaining each with a short example."
        )
    elif details:
        next_step = "Great coverage across this set! Try increasing difficulty or practicing timed answers."
    else:
        next_step = "Complete at least one question to generate personalized practice suggestions."

    proctor_events = db.get_proctor_events(session_id)
    assistant_messages = db.get_session_assistant_messages(session_id)

    return {
        "session": session,
        "questions_completed": len(details),
        "total_planned": session.get("question_count", len(details)),
        "overall_score": session.get("overall_score") if session.get("overall_score") is not None else overall,
        "component_averages": {
            "Relevance": avg_rel,
            "Concept Coverage": avg_cov,
            "Completeness": avg_comp,
            "Clarity & Structure": avg_clar,
        },
        "top_missing_concepts": [name for name, _ in missed_counts.most_common(5)],
        "suggested_next_step": next_step,
        "items": details,
        "proctor_events": proctor_events,
        "assistant_messages": assistant_messages,
    }


def render_report_markdown(report: dict[str, Any]) -> str:
    """Format a session report as shareable Markdown without private user credentials."""
    session = report["session"]
    avgs = report["component_averages"]
    lines = [
        "# Smart Interview Practice Assistant — Session Report",
        "",
        "> **Practice Notice:** Scores and feedback are generated for self-improvement and practice guidance only, not for hiring decisions.",
        "",
        f"- **Role:** {session['role']}",
        f"- **Difficulty:** {session['difficulty']}",
        f"- **Experience Level:** {session.get('experience_level', 'Entry-Level')}",
        f"- **Session Status:** {session.get('status', 'COMPLETED')}",
        f"- **Termination Reason:** {session.get('termination_reason') or 'N/A'}",
        f"- **Questions Completed:** {report['questions_completed']} of {report['total_planned']}",
        f"- **Overall Practice Score:** {report['overall_score']} / 100",
        "",
        "## Rubric Breakdown",
        f"- **Relevance (30%):** {avgs['Relevance']} / 100",
        f"- **Concept Coverage (30%):** {avgs['Concept Coverage']} / 100",
        f"- **Completeness (20%):** {avgs['Completeness']} / 100",
        f"- **Clarity & Structure (20%):** {avgs['Clarity & Structure']} / 100",
        "",
        f"**Suggested Next Step:** {report['suggested_next_step']}",
        "",
        "## Question-by-Question Review",
        "",
    ]

    for idx, item in enumerate(report["items"], start=1):
        covered = ", ".join(item["covered_concepts"]) if item["covered_concepts"] else "None"
        missing = ", ".join(item["missing_concepts"]) if item["missing_concepts"] else "None"
        tip = item["feedback"].get("improvement_tip", "")
        lines.extend(
            [
                f"### Q{idx}. {item['question_text']}",
                f"- **Score:** {item['total_score']} / 100 "
                f"(Relevance: {item['relevance_score']}, Coverage: {item['coverage_score']}, "
                f"Completeness: {item['completeness_score']}, Clarity: {item['clarity_score']})",
                f"- **Concepts Covered:** {covered}",
                f"- **Concepts to Revisit:** {missing}",
                f"- **Improvement Tip:** {tip}",
                f"- **Your Answer:** {item['answer_text']}",
                "",
            ]
        )

    return "\n".join(lines)


def save_report_markdown(report: dict[str, Any], output_dir: str | Path) -> Path:
    """Write a privacy-safe Markdown session report to disk and return its path."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    session_id = report["session"]["session_id"]
    target = out_path / f"session_{session_id}_report.md"
    target.write_text(render_report_markdown(report), encoding="utf-8")
    return target


def render_report_html(report: dict[str, Any]) -> str:
    """Render a clean, printable HTML report suitable for academic screenshots or PDF print."""
    session = report["session"]
    avgs = report["component_averages"]

    rows_html = []
    for idx, item in enumerate(report["items"], start=1):
        covered = ", ".join(item["covered_concepts"]) or "None"
        missing = ", ".join(item["missing_concepts"]) or "None"
        tip = item["feedback"].get("improvement_tip", "")
        rows_html.append(
            f"""
            <div class="q-card">
                <h3>Q{idx}. {html.escape(item['question_text'])}</h3>
                <p class="meta">
                    <strong>Score:</strong> {item['total_score']:.1f}/100
                    (Relevance: {item['relevance_score']:.1f}, Coverage: {item['coverage_score']:.1f},
                    Completeness: {item['completeness_score']:.1f}, Clarity: {item['clarity_score']:.1f})
                </p>
                <p><strong>Concepts Covered:</strong> {html.escape(covered)}</p>
                <p><strong>Concepts to Revisit:</strong> {html.escape(missing)}</p>
                <p><strong>Improvement Tip:</strong> {html.escape(tip)}</p>
                <p><strong>Your Answer:</strong> {html.escape(item['answer_text'])}</p>
            </div>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Session #{session['session_id']} Report — Smart Interview Practice Assistant</title>
<style>
  body {{ font-family: "Segoe UI", Arial, sans-serif; color: #0f172a; max-width: 900px; margin: 2rem auto; padding: 0 1.25rem; line-height: 1.55; }}
  .header {{ background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 12px; padding: 1.25rem 1.5rem; margin-bottom: 1.25rem; }}
  .notice {{ background: #fefce8; border-left: 4px solid #eab308; padding: 0.75rem 1rem; margin-bottom: 1.25rem; font-size: 0.92rem; }}
  .grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.75rem; margin-bottom: 1.25rem; }}
  .stat {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 0.75rem 1rem; }}
  .stat .label {{ font-size: 0.8rem; color: #475569; }}
  .stat .val {{ font-size: 1.3rem; font-weight: 700; color: #1e3a8a; }}
  .q-card {{ border: 1px solid #e2e8f0; border-radius: 10px; padding: 1rem 1.25rem; margin-bottom: 0.9rem; page-break-inside: avoid; }}
  .q-card h3 {{ margin-top: 0; font-size: 1.05rem; color: #1e293b; }}
  .meta {{ color: #2563eb; font-size: 0.92rem; }}
</style>
</head>
<body>
  <div class="header">
    <h1>Smart Interview Practice Assistant — Session Report</h1>
    <p><strong>Role:</strong> {html.escape(session['role'])} &nbsp;|&nbsp;
       <strong>Difficulty:</strong> {html.escape(session['difficulty'])} &nbsp;|&nbsp;
       <strong>Experience:</strong> {html.escape(session.get('experience_level', 'Entry-Level'))} &nbsp;|&nbsp;
       <strong>Completed:</strong> {report['questions_completed']} of {report['total_planned']}</p>
  </div>
  <div class="notice">
    <strong>Practice Notice:</strong> Scores and feedback are generated for self-improvement and practice guidance only, not for hiring decisions.
  </div>
  <div class="grid">
    <div class="stat"><div class="label">Overall Score</div><div class="val">{report['overall_score']:.1f} / 100</div></div>
    <div class="stat"><div class="label">Relevance (30%)</div><div class="val">{avgs['Relevance']:.1f}</div></div>
    <div class="stat"><div class="label">Coverage (30%)</div><div class="val">{avgs['Concept Coverage']:.1f}</div></div>
    <div class="stat"><div class="label">Completeness / Clarity</div><div class="val">{avgs['Completeness']:.1f} / {avgs['Clarity & Structure']:.1f}</div></div>
  </div>
  <p><strong>Suggested Next Step:</strong> {html.escape(report['suggested_next_step'])}</p>
  <h2>Question-by-Question Review</h2>
  {"".join(rows_html)}
</body>
</html>"""
