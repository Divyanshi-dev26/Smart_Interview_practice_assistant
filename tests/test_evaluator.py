"""Unit tests for the transparent NLP and rubric answer evaluator."""

from __future__ import annotations

import pytest

from modules.answer_evaluator import RubricWeights, evaluate_answer

SAMPLE_QUESTION = {
    "role": "Python Developer",
    "category": "Technical",
    "difficulty": "Beginner",
    "question_text": "What is the difference between a list and a tuple in Python, and when would you use each?",
    "expected_concepts": [
      {"name": "Mutability", "synonyms": ["mutable", "immutable", "cannot be changed", "modified in place"]},
      {"name": "Syntax", "synonyms": ["square brackets", "parentheses", "[]", "()"]},
      {"name": "Performance and memory", "synonyms": ["faster", "memory", "lightweight", "smaller footprint"]},
      {"name": "Use cases", "synonyms": ["fixed data", "dictionary key", "hashable", "dynamic collection"]},
    ],
    "reference_outline": (
        "A list is mutable, written with square brackets, and supports adding or removing items dynamically. "
        "A tuple is immutable, written with parentheses, uses less memory, and is slightly faster. "
        "Use lists for changing collections and tuples for fixed records or hashable dictionary keys."
    ),
}


def test_empty_answer_raises_validation_error() -> None:
    """TC-04: Submitting an empty or whitespace-only answer must raise ValueError."""
    with pytest.raises(ValueError):
        evaluate_answer("", SAMPLE_QUESTION)
    with pytest.raises(ValueError):
        evaluate_answer("   \n\t  ", SAMPLE_QUESTION)


def test_strong_relevant_answer_scores_high() -> None:
    """TC-05: A thorough, well-structured answer earns high relevance, coverage, and total score."""
    strong_answer = (
        "First, a Python list is mutable and written with square brackets, which means you can append, "
        "remove, or modify items in place. In contrast, a tuple is immutable and uses parentheses, so its "
        "contents cannot be changed after creation. Because tuples have a fixed size, they consume less "
        "memory and iterate slightly faster. For example, I use a list for a dynamic collection of tasks, "
        "and a tuple for fixed coordinates or as a hashable dictionary key."
    )
    result = evaluate_answer(strong_answer, SAMPLE_QUESTION)
    assert result["relevance_score"] >= 70.0
    assert result["coverage_score"] == 100.0
    assert result["completeness_score"] >= 75.0
    assert result["clarity_score"] >= 75.0
    assert result["total_score"] >= 78.0
    assert len(result["missing_concepts"]) == 0


def test_unrelated_answer_scores_low_relevance() -> None:
    """TC-06: An off-topic answer receives low relevance and low concept coverage."""
    unrelated = (
        "Yesterday I went to the grocery store to buy fresh apples, bread, and coffee beans "
        "because the weather was sunny and pleasant all afternoon."
    )
    result = evaluate_answer(unrelated, SAMPLE_QUESTION)
    assert result["relevance_score"] < 20.0
    assert result["coverage_score"] == 0.0
    assert result["total_score"] < 35.0
    assert len(result["missing_concepts"]) == 4


def test_concise_correct_answer_still_credits_synonyms() -> None:
    """Concise answers using different wording (e.g. 'cannot be changed') still earn concept credit."""
    concise = (
        "Lists can be modified in place using square brackets, whereas tuples cannot be changed "
        "and are written with parentheses. Tuples are useful as dictionary keys and take less memory."
    )
    result = evaluate_answer(concise, SAMPLE_QUESTION)
    assert result["coverage_score"] >= 75.0
    assert "Mutability" in result["covered_concepts"]
    assert "Syntax" in result["covered_concepts"]


def test_keyword_stuffing_is_penalized() -> None:
    """A raw comma-separated keyword list should not earn high completeness or clarity."""
    stuffed = "mutable, immutable, brackets, parentheses, memory, faster, hashable, key"
    result = evaluate_answer(stuffed, SAMPLE_QUESTION)
    assert result["completeness_score"] <= 25.0
    assert result["clarity_score"] <= 30.0
    assert "full explanatory sentences" in result["improvement_tip"].lower()


def test_custom_weights_validation() -> None:
    with pytest.raises(ValueError):
        RubricWeights(relevance=0.5, coverage=0.5, completeness=0.5, clarity=0.5)
