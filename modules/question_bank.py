"""Question bank loading, seeding, and role/difficulty selection."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

from database.db import DatabaseManager

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_QUESTIONS_PATH = PROJECT_ROOT / "data" / "questions.json"

ROLES = [
    "Python Developer",
    "Web Developer",
    "Data Analyst",
    "Java Developer",
    "HR / Behavioural",
]

DIFFICULTIES = ["Beginner", "Intermediate", "Advanced"]
EXPERIENCE_LEVELS = ["Student / Intern", "Entry-Level (0-2 yrs)", "Experienced (2+ yrs)"]


def load_questions_json(path: str | Path = DEFAULT_QUESTIONS_PATH) -> list[dict[str, Any]]:
    """Load starter questions from JSON."""
    file_path = Path(path)
    with file_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError("Question bank JSON must contain a list of question objects.")
    return data


def ensure_question_bank_seeded(
    db: DatabaseManager,
    questions_path: str | Path = DEFAULT_QUESTIONS_PATH,
) -> int:
    """Ensure the SQLite question bank has the starter questions loaded."""
    questions = load_questions_json(questions_path)
    return db.seed_questions(questions)


def _skill_relevance_score(question: dict[str, Any], focus_topics: list[str]) -> int:
    if not focus_topics:
        return 0
    haystack = (
        question["question_text"] + " " + question.get("reference_outline", "")
    ).lower()
    return sum(1 for topic in focus_topics if topic.lower() in haystack)


def select_questions(
    db: DatabaseManager,
    role: str,
    difficulty: str,
    count: int = 5,
    focus_topics: list[str] | None = None,
    shuffle: bool = True,
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """Select up to `count` questions for the chosen role and difficulty.

    If `focus_topics` (e.g. extracted from a resume) are provided, matching
    questions are prioritized. If fewer than `count` exist for the exact
    difficulty, remaining slots are filled from other difficulties in the same role.
    """
    if role not in ROLES:
        raise ValueError(f"Unsupported role: {role}")
    if difficulty not in DIFFICULTIES:
        raise ValueError(f"Unsupported difficulty: {difficulty}")
    if count < 1:
        raise ValueError("Question count must be at least 1.")

    rng = random.Random(seed)
    topics = [t.strip() for t in (focus_topics or []) if t.strip()]

    exact_pool = db.get_questions(role=role, difficulty=difficulty)
    if shuffle:
        rng.shuffle(exact_pool)
    if topics:
        exact_pool.sort(key=lambda q: _skill_relevance_score(q, topics), reverse=True)

    selected = exact_pool[:count]
    selected_ids = {q["question_id"] for q in selected}

    if len(selected) < count:
        fallback_pool = [
            q for q in db.get_questions(role=role) if q["question_id"] not in selected_ids
        ]
        if shuffle:
            rng.shuffle(fallback_pool)
        if topics:
            fallback_pool.sort(key=lambda q: _skill_relevance_score(q, topics), reverse=True)
        selected.extend(fallback_pool[: count - len(selected)])

    return selected
