"""Optional resume parser and skill-based practice topic recommender."""

from __future__ import annotations

import io
import json
import re
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SKILLS_PATH = PROJECT_ROOT / "data" / "skills_dictionary.json"

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_RESUME_BYTES = 5 * 1024 * 1024  # 5 MB


def load_skills_dictionary(path: str | Path = DEFAULT_SKILLS_PATH) -> dict[str, Any]:
    """Load the configurable skills dictionary from JSON."""
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def validate_resume_file(filename: str, file_bytes: bytes) -> str:
    """Validate file extension and size; return normalized extension or raise ValueError."""
    if not filename:
        raise ValueError("Missing filename for uploaded resume.")
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise ValueError(f"Unsupported file format '{ext or 'unknown'}'. Allowed formats: {allowed}.")
    if not file_bytes:
        raise ValueError("Uploaded file is empty.")
    if len(file_bytes) > MAX_RESUME_BYTES:
        raise ValueError("Uploaded file exceeds the 5 MB size limit.")
    return ext


def extract_text_from_resume(filename: str, file_bytes: bytes) -> str:
    """Extract text safely from PDF, DOCX, or TXT resume bytes."""
    ext = validate_resume_file(filename, file_bytes)

    if ext == ".txt":
        try:
            text = file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            text = file_bytes.decode("latin-1", errors="ignore")
    elif ext == ".pdf":
        from pypdf import PdfReader

        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n".join(pages)
        except Exception as exc:
            raise ValueError(f"Could not read PDF content: {exc}") from exc
    elif ext == ".docx":
        from docx import Document

        try:
            doc = Document(io.BytesIO(file_bytes))
            parts = [p.text for p in doc.paragraphs if p.text]
            for table in doc.tables:
                for row in table.rows:
                    parts.append(" ".join(cell.text for cell in row.cells if cell.text))
            text = "\n".join(parts)
        except Exception as exc:
            raise ValueError(f"Could not read DOCX content: {exc}") from exc
    else:
        raise ValueError(f"Unsupported file format: {ext}")

    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        raise ValueError(
            "No readable text was found in this file. If it is a scanned PDF, please enter your skills manually."
        )
    return cleaned


def _alias_in_text(alias: str, text_lower: str) -> bool:
    alias_lower = alias.lower().strip()
    if not alias_lower:
        return False
    pattern = r"(?<![a-z0-9])" + re.escape(alias_lower) + r"(?![a-z0-9])"
    return bool(re.search(pattern, text_lower))


def analyze_resume_text(
    text: str,
    skills_dict_path: str | Path = DEFAULT_SKILLS_PATH,
) -> dict[str, Any]:
    """Identify skills from text and recommend roles and practice topics.

    Note: This provides study suggestions only and does not evaluate job suitability.
    """
    if not text or not text.strip():
        raise ValueError("Resume text cannot be empty.")

    skills_data = load_skills_dictionary(skills_dict_path)
    roles_map: dict[str, Any] = skills_data.get("roles", {})
    text_lower = text.lower()

    skills_by_role: dict[str, list[str]] = {}
    all_detected_skills: list[str] = []
    seen_skills: set[str] = set()

    for role_name, role_info in roles_map.items():
        matched_for_role: list[str] = []
        for canonical_skill, aliases in role_info.get("skills", {}).items():
            candidates = [canonical_skill] + list(aliases)
            if any(_alias_in_text(alias, text_lower) for alias in candidates):
                matched_for_role.append(canonical_skill)
                if canonical_skill not in seen_skills:
                    all_detected_skills.append(canonical_skill)
                    seen_skills.add(canonical_skill)
        if matched_for_role:
            skills_by_role[role_name] = matched_for_role

    ranked_roles = sorted(
        skills_by_role.items(),
        key=lambda item: len(item[1]),
        reverse=True,
    )
    recommended_roles = [role for role, _ in ranked_roles]

    recommended_topics: list[str] = []
    for role_name, _ in ranked_roles[:2]:
        for topic in roles_map[role_name].get("recommended_topics", []):
            if topic not in recommended_topics:
                recommended_topics.append(topic)

    if not recommended_topics:
        recommended_topics = [
            "Core technical fundamentals for your target role",
            "Explaining projects clearly using concrete examples",
            "Behavioural answers using the STAR structure",
        ]

    return {
        "detected_skills": all_detected_skills,
        "skills_by_role": skills_by_role,
        "recommended_roles": recommended_roles,
        "recommended_topics": recommended_topics[:6],
        "word_count": len(text.split()),
    }
