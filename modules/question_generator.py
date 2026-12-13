"""Optional AI question generation and feedback enrichment with local fallback."""

from __future__ import annotations

import json
import os
from typing import Any

import requests


def is_ai_configured(allow_external_ai: bool = False) -> bool:
    """Return True only when an API key exists and the user consented to external AI."""
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    return bool(api_key and allow_external_ai)


def _call_chat_completion(
    system_prompt: str,
    user_prompt: str,
    timeout: int = 12,
) -> str | None:
    """Call an OpenAI-compatible chat completion endpoint; return text or None on failure."""
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return None

    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"

    try:
        response = requests.post(
            f"{base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "temperature": 0.4,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            timeout=timeout,
        )
        response.raise_for_status()
        payload = response.json()
        return payload["choices"][0]["message"]["content"]
    except (requests.RequestException, OSError, KeyError, IndexError, ValueError, TypeError):
        return None


def generate_role_questions(
    role: str,
    difficulty: str,
    count: int = 2,
    skills: list[str] | None = None,
    allow_external_ai: bool = False,
) -> tuple[list[dict[str, Any]], str]:
    """Optionally generate additional questions via an LLM API.

    Returns (generated_questions, status_message). Always returns ([], reason)
    safely when external AI is disabled, unconfigured, or unreachable.
    """
    if not allow_external_ai:
        return [], "External AI is disabled; using local question bank."
    if not os.getenv("OPENAI_API_KEY", "").strip():
        return [], "No OPENAI_API_KEY configured; using local question bank."

    skill_note = f" Prioritize these skills: {', '.join(skills[:6])}." if skills else ""
    category = "Behavioural" if role == "HR / Behavioural" else "Technical"
    prompt = (
        f"Generate {count} {difficulty}-level {category} interview questions for a {role}.{skill_note} "
        "Return a JSON array where each element has keys: "
        "'question_text' (string), 'expected_concepts' (list of 4 short strings), "
        "and 'reference_outline' (2-3 sentence model answer). Return valid JSON only."
    )

    raw = _call_chat_completion(
        system_prompt="You are a helpful technical interview coach. Respond with strict JSON only.",
        user_prompt=prompt,
    )
    if not raw:
        return [], "AI service unavailable; fell back to local question bank."

    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()

    try:
        parsed = json.loads(cleaned)
        if not isinstance(parsed, list):
            return [], "Unexpected AI response format; fell back to local question bank."
        validated: list[dict[str, Any]] = []
        for item in parsed[:count]:
            if not isinstance(item, dict):
                continue
            q_text = str(item.get("question_text", "")).strip()
            concepts = item.get("expected_concepts", [])
            outline = str(item.get("reference_outline", "")).strip()
            if q_text and isinstance(concepts, list) and outline:
                validated.append(
                    {
                        "role": role,
                        "category": category,
                        "difficulty": difficulty,
                        "question_text": q_text,
                        "expected_concepts": [str(c).strip() for c in concepts if str(c).strip()],
                        "reference_outline": outline,
                        "is_generated": True,
                    }
                )
        if not validated:
            return [], "AI returned no usable questions; fell back to local question bank."
        return validated, f"Added {len(validated)} AI-generated question(s) (review recommended)."
    except (ValueError, TypeError):
        return [], "Could not parse AI questions; fell back to local question bank."


def generate_ai_feedback_note(
    question_text: str,
    answer_text: str,
    missing_concepts: list[str],
    allow_external_ai: bool = False,
) -> str | None:
    """Optionally request concise natural-language coaching wording from an LLM."""
    if not is_ai_configured(allow_external_ai):
        return None

    missing_note = ", ".join(missing_concepts) if missing_concepts else "None"
    prompt = (
        f"Question: {question_text}\n"
        f"Candidate practice answer: {answer_text}\n"
        f"Concepts not yet clearly covered: {missing_note}\n"
        "Give 2-3 sentences of constructive, encouraging coaching feedback. "
        "Do not assign a hiring decision or numerical score."
    )
    return _call_chat_completion(
        system_prompt="You are a supportive interview practice tutor.",
        user_prompt=prompt,
    )
