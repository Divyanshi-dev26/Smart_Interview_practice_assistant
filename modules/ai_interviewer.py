"""Dynamic AI Interviewer Assistant (spoken prompts, hints, and follow-up dialogue)."""

from __future__ import annotations

from typing import Any

from database.db import DatabaseManager
from modules.question_generator import _call_chat_completion, is_ai_configured


def build_question_intro(question_num: int, total_questions: int, question: dict[str, Any]) -> str:
    """Create a natural spoken/displayed prompt for the AI Interviewer Assistant."""
    role = question.get("role", "Candidate")
    category = question.get("category", "Technical")
    if question_num == 1:
        opener = f"Welcome to your {role} mock interview. Let's begin with question 1 of {total_questions}."
    elif question_num == total_questions:
        opener = f"Great pace. Here is your final question, number {question_num} of {total_questions}."
    else:
        opener = f"Moving to question {question_num} of {total_questions}."

    guidance = (
        "Try structuring your answer with Situation, Task, Action, and Result."
        if category == "Behavioural"
        else "Explain the core concept, why it matters, and share a brief example."
    )
    return f"{opener} {question['question_text']} {guidance}"


def generate_assistant_hint(
    question: dict[str, Any],
    current_draft: str = "",
    allow_external_ai: bool = False,
) -> str:
    """Generate a helpful hint without giving away the entire answer."""
    concepts = question.get("expected_concepts", [])
    concept_names = [
        c["name"] if isinstance(c, dict) else str(c)
        for c in concepts
    ]

    if is_ai_configured(allow_external_ai):
        llm_hint = _call_chat_completion(
            system_prompt="You are a supportive live interview coach. Give a 1-2 sentence hint without revealing the full answer.",
            user_prompt=(
                f"Question: {question['question_text']}\n"
                f"Key concepts: {', '.join(concept_names)}\n"
                f"Candidate draft so far: {current_draft or '(empty)'}\n"
                "Provide a concise nudge to help them structure a stronger response."
            ),
        )
        if llm_hint:
            return llm_hint.strip()

    draft_lower = current_draft.lower()
    unmentioned = [name for name in concept_names if name.lower() not in draft_lower]
    if unmentioned:
        focus = ", ".join(unmentioned[:2])
        return f"Coach Hint: Consider touching on **{focus}**, and support your point with a quick example."
    return "Coach Hint: You've touched on the main ideas—make sure your explanation clearly states *why* it matters and includes a concrete example."


def generate_followup_prompt(
    question: dict[str, Any],
    evaluation: dict[str, Any],
    allow_external_ai: bool = False,
) -> str:
    """Generate a dynamic follow-up reflection after an answer is evaluated."""
    missing = evaluation.get("missing_concepts", [])
    if is_ai_configured(allow_external_ai):
        llm_follow = _call_chat_completion(
            system_prompt="You are an interview assistant. Ask one brief constructive follow-up or reflection.",
            user_prompt=(
                f"Question: {question['question_text']}\n"
                f"Score: {evaluation['total_score']}/100\n"
                f"Missing concepts: {', '.join(missing) or 'None'}\n"
                "Respond in 1-2 encouraging sentences."
            ),
        )
        if llm_follow:
            return llm_follow.strip()

    if missing:
        return f"AI Assistant Follow-up: Solid effort! Before moving on, think about how **{missing[0]}** fits into your answer."
    return "AI Assistant Follow-up: Clear, well-structured answer covering all expected concepts. Ready for the next question!"


def record_and_get_dialogue(
    db: DatabaseManager,
    session_id: int,
    speaker: str,
    message: str,
    question_id: int | None = None,
) -> list[dict[str, Any]]:
    """Persist an AI assistant / candidate message and return updated session dialogue."""
    db.save_assistant_message(
        session_id=session_id,
        speaker=speaker,
        message=message,
        question_id=question_id,
    )
    return db.get_session_assistant_messages(session_id)
