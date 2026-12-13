"""Performance analytics and session history aggregation."""

from __future__ import annotations

from collections import Counter
from typing import Any

import pandas as pd

from database.db import DatabaseManager


def get_user_sessions_dataframe(db: DatabaseManager, user_id: int) -> pd.DataFrame:
    """Return completed sessions as a sorted pandas DataFrame for charts and history."""
    sessions = db.get_user_sessions(user_id=user_id, completed_only=True)
    if not sessions:
        return pd.DataFrame(
            columns=[
                "session_id",
                "role",
                "experience_level",
                "difficulty",
                "question_count",
                "started_at",
                "completed_at",
                "overall_score",
            ]
        )

    df = pd.DataFrame(sessions)
    df["started_dt"] = pd.to_datetime(df["started_at"], errors="coerce")
    df = df.sort_values(by=["started_dt", "session_id"], ascending=[True, True]).reset_index(drop=True)
    df["session_label"] = [f"Session #{sid} ({r})" for sid, r in zip(df["session_id"], df["role"])]
    return df


def compute_user_performance_summary(db: DatabaseManager, user_id: int) -> dict[str, Any]:
    """Compute high-level practice statistics, rubric averages, and missed concepts."""
    sessions_df = get_user_sessions_dataframe(db, user_id)
    evaluations = db.get_user_answer_evaluations(user_id)

    if sessions_df.empty:
        return {
            "total_sessions": 0,
            "total_questions_answered": 0,
            "average_score": 0.0,
            "best_score": 0.0,
            "latest_score": 0.0,
            "rubric_averages": {
                "Relevance": 0.0,
                "Concept Coverage": 0.0,
                "Completeness": 0.0,
                "Clarity & Structure": 0.0,
            },
            "top_missed_concepts": [],
            "role_averages": pd.DataFrame(columns=["role", "average_score", "sessions"]),
        }

    avg_score = round(float(sessions_df["overall_score"].mean()), 2)
    best_score = round(float(sessions_df["overall_score"].max()), 2)
    latest_score = round(float(sessions_df["overall_score"].iloc[-1]), 2)

    if evaluations:
        eval_df = pd.DataFrame(evaluations)
        rubric_averages = {
            "Relevance": round(float(eval_df["relevance_score"].mean()), 2),
            "Concept Coverage": round(float(eval_df["coverage_score"].mean()), 2),
            "Completeness": round(float(eval_df["completeness_score"].mean()), 2),
            "Clarity & Structure": round(float(eval_df["clarity_score"].mean()), 2),
        }
        missed_counter: Counter[str] = Counter()
        for row in evaluations:
            for concept in row.get("missing_concepts", []):
                missed_counter[concept] += 1
        top_missed = missed_counter.most_common(8)
    else:
        rubric_averages = {
            "Relevance": 0.0,
            "Concept Coverage": 0.0,
            "Completeness": 0.0,
            "Clarity & Structure": 0.0,
        }
        top_missed = []

    role_averages = (
        sessions_df.groupby("role", as_index=False)
        .agg(average_score=("overall_score", "mean"), sessions=("session_id", "count"))
    )
    role_averages["average_score"] = role_averages["average_score"].round(2)

    return {
        "total_sessions": int(len(sessions_df)),
        "total_questions_answered": int(len(evaluations)),
        "average_score": avg_score,
        "best_score": best_score,
        "latest_score": latest_score,
        "rubric_averages": rubric_averages,
        "top_missed_concepts": top_missed,
        "role_averages": role_averages,
    }


def seed_demo_practice_history(db: DatabaseManager, user_id: int) -> int:
    """Create 3 realistic practice sessions evaluated by the live NLP rubric for demo/viva."""
    from modules.answer_evaluator import evaluate_answer
    from modules.question_bank import select_questions

    demo_specs = [
        ("Python Developer", "Beginner", 0.55),
        ("Data Analyst", "Beginner", 0.78),
        ("Python Developer", "Intermediate", 0.92),
    ]
    created_sessions = 0
    for role, difficulty, detail_level in demo_specs:
        questions = select_questions(db, role=role, difficulty=difficulty, count=3, shuffle=False, seed=42)
        if not questions:
            continue
        session_id = db.create_session(
            user_id=user_id,
            role=role,
            difficulty=difficulty,
            experience_level="Student / Intern",
            question_count=len(questions),
        )
        scores: list[float] = []
        for idx, q in enumerate(questions):
            outline = q["reference_outline"]
            if detail_level < 0.65:
                # Shorter partial answer for session 1 to show realistic progression
                words = outline.split()
                answer_text = " ".join(words[: max(12, len(words) // 2)]) + "."
            elif detail_level < 0.85:
                answer_text = f"In practice, {outline}"
            else:
                answer_text = (
                    f"First, {outline} For example, applying this carefully in a real project "
                    "prevents subtle bugs and improves maintainability."
                )
                if idx == 0:
                    answer_text += " Additionally, measuring behaviour before optimizing keeps the design clean."
            evaluation = evaluate_answer(answer_text, q)
            db.save_answer_and_evaluation(
                session_id=session_id,
                question_id=q["question_id"],
                answer_text=answer_text,
                evaluation=evaluation,
                input_mode="text",
            )
            scores.append(float(evaluation["total_score"]))
        overall = round(sum(scores) / max(len(scores), 1), 2)
        db.complete_session(session_id, overall)
        created_sessions += 1
    return created_sessions
