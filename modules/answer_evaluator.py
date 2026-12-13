"""Transparent NLP and rubric-based interview answer evaluator."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DEFAULT_WEIGHTS: dict[str, float] = {
    "relevance": 0.30,
    "coverage": 0.30,
    "completeness": 0.20,
    "clarity": 0.20,
}

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "can",
    "could", "did", "do", "does", "for", "from", "had", "has", "have", "he",
    "her", "here", "his", "how", "i", "if", "in", "into", "is", "it", "its",
    "just", "me", "might", "more", "most", "my", "no", "not", "of", "on", "or",
    "our", "out", "over", "she", "should", "so", "some", "such", "than",
    "that", "the", "their", "them", "then", "there", "these", "they", "this",
    "those", "to", "too", "up", "us", "very", "was", "we", "were", "what",
    "when", "where", "which", "who", "will", "with", "would", "you", "your",
}

EXPLANATION_MARKERS = (
    "because", "since", "therefore", "thus", "which means", "so that",
    "allows", "prevents", "ensures", "whereas", "while", "compared to",
    "in contrast", "unlike", "helps", "works by", "results in",
)

EXAMPLE_MARKERS = (
    "for example", "for instance", "e.g.", "such as", "suppose",
    "in my project", "when i", "situation", "task", "action", "result",
    "class ", "def ", "select ", "from ", "where ", "group by", "[1, 2]",
)

STRUCTURE_MARKERS = (
    "first", "second", "third", "finally", "additionally", "however",
    "meanwhile", "overall", "in summary", "on the other hand", "next",
)

TOKEN_RE = re.compile(r"[a-z0-9_+#./()-]+")
SENTENCE_SPLIT_RE = re.compile(r"[.!?;\n]+")


@dataclass(frozen=True)
class RubricWeights:
    """Configurable rubric weights validated to sum to 1.0."""

    relevance: float = 0.30
    coverage: float = 0.30
    completeness: float = 0.20
    clarity: float = 0.20

    def __post_init__(self) -> None:
        total = self.relevance + self.coverage + self.completeness + self.clarity
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"Rubric weights must sum to 1.0, got {total:.4f}.")


def normalize_text(text: str) -> str:
    """Lowercase and normalize whitespace while preserving code/technical symbols."""
    cleaned = text.lower().strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def tokenize(text: str, remove_stopwords: bool = True) -> list[str]:
    """Extract normalized tokens suitable for similarity and overlap checks."""
    tokens = TOKEN_RE.findall(normalize_text(text))
    cleaned_tokens = [tok.strip(".,:;!?()[]{}\"'") for tok in tokens]
    cleaned_tokens = [tok for tok in cleaned_tokens if tok]
    if remove_stopwords:
        cleaned_tokens = [tok for tok in cleaned_tokens if tok not in STOPWORDS]
    return cleaned_tokens


def _extract_concept_spec(concept: Any) -> tuple[str, list[str]]:
    """Normalize either a dict concept spec or plain string into (label, phrases)."""
    if isinstance(concept, dict):
        label = str(concept.get("name", "")).strip()
        synonyms = [str(s).strip() for s in concept.get("synonyms", []) if str(s).strip()]
        phrases = [label] + synonyms if label else synonyms
        return label or (phrases[0] if phrases else "Concept"), phrases
    text = str(concept).strip()
    return text, [text]


def _phrase_matches_text(phrase: str, normalized_answer: str, answer_tokens: set[str]) -> bool:
    """Match a concept phrase using boundary-aware substring or multi-token overlap."""
    norm_phrase = normalize_text(phrase)
    if not norm_phrase:
        return False

    # Direct phrase match with word boundaries when alphanumeric
    if re.match(r"^[a-z0-9]", norm_phrase) and re.search(r"[a-z0-9]$", norm_phrase):
        pattern = r"(?<![a-z0-9])" + re.escape(norm_phrase) + r"(?![a-z0-9])"
        if re.search(pattern, normalized_answer):
            return True
    elif norm_phrase in normalized_answer:
        return True

    # Fallback: all meaningful tokens of a multi-word phrase appear in the answer
    phrase_tokens = tokenize(norm_phrase, remove_stopwords=True)
    if len(phrase_tokens) >= 2:
        matched = sum(1 for tok in phrase_tokens if tok in answer_tokens)
        if matched / len(phrase_tokens) >= 0.75:
            return True
    elif len(phrase_tokens) == 1:
        tok = phrase_tokens[0]
        if len(tok) >= 4 and any(ans_tok.startswith(tok[:5]) for ans_tok in answer_tokens if len(ans_tok) >= 5):
            return True

    return False


def _compute_relevance_score(
    answer_text: str,
    question_text: str,
    reference_outline: str,
) -> tuple[float, float]:
    """Compute relevance (0-100) and raw cosine similarity using TF-IDF + overlap."""
    reference_corpus = f"{question_text} {reference_outline}".strip()
    ans_tokens = tokenize(answer_text, remove_stopwords=True)
    ref_tokens = tokenize(reference_corpus, remove_stopwords=True)

    if not ans_tokens or not ref_tokens:
        return 0.0, 0.0

    # TF-IDF cosine similarity over cleaned non-stopword representations
    ans_doc = " ".join(ans_tokens)
    ref_doc = " ".join(ref_tokens)
    try:
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        matrix = vectorizer.fit_transform([ref_doc, ans_doc])
        cos_sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
    except ValueError:
        cos_sim = 0.0

    # Token recall against reference outline (helps when phrasing differs slightly)
    ans_set = set(ans_tokens)
    ref_set = set(ref_tokens)
    overlap_recall = len(ans_set & ref_set) / max(len(ref_set), 1)

    # Scale cosine similarity smoothly: typical strong short answers score 0.25-0.65 cosine
    scaled_cos = min(100.0, (cos_sim / 0.45) * 100.0)
    scaled_overlap = min(100.0, (overlap_recall / 0.45) * 100.0)
    relevance = 0.65 * scaled_cos + 0.35 * scaled_overlap

    # Guard against very short 1-3 word answers appearing overly relevant
    if len(ans_tokens) < 5:
        relevance *= len(ans_tokens) / 5.0

    return round(min(100.0, max(0.0, relevance)), 2), round(cos_sim, 4)


def _compute_coverage_score(
    normalized_answer: str,
    answer_tokens: set[str],
    expected_concepts: list[Any],
) -> tuple[float, list[str], list[str]]:
    """Evaluate expected concept coverage using synonym/phrase matching."""
    if not expected_concepts:
        return 100.0, [], []

    covered: list[str] = []
    missing: list[str] = []

    for concept in expected_concepts:
        label, phrases = _extract_concept_spec(concept)
        if any(_phrase_matches_text(phrase, normalized_answer, answer_tokens) for phrase in phrases):
            covered.append(label)
        else:
            missing.append(label)

    coverage = (len(covered) / len(expected_concepts)) * 100.0
    return round(coverage, 2), covered, missing


def _detect_keyword_stuffing(answer_text: str, words: list[str], sentences: list[str]) -> bool:
    """Detect answers that look like a raw list of keywords without explanation."""
    if len(words) < 4:
        return False
    comma_count = answer_text.count(",")
    if len(sentences) <= 1 and comma_count >= 3 and len(words) <= 22:
        return True
    unique_ratio = len(set(words)) / len(words)
    if len(words) >= 12 and unique_ratio < 0.40:
        return True
    return False


def _compute_completeness_score(
    normalized_answer: str,
    words: list[str],
    is_stuffed: bool,
) -> tuple[float, bool, bool]:
    """Score depth, reasoning, and concrete examples (0-100)."""
    word_count = len(words)
    if word_count >= 55:
        length_pts = 50.0
    elif word_count >= 35:
        length_pts = 42.0
    elif word_count >= 20:
        length_pts = 30.0
    elif word_count >= 10:
        length_pts = 18.0
    else:
        length_pts = max(0.0, word_count * 1.5)

    has_explanation = any(marker in normalized_answer for marker in EXPLANATION_MARKERS)
    has_example = any(marker in normalized_answer for marker in EXAMPLE_MARKERS)

    reasoning_pts = 25.0 if has_explanation else (10.0 if word_count >= 25 else 0.0)
    example_pts = 25.0 if has_example else 0.0

    score = length_pts + reasoning_pts + example_pts
    if is_stuffed:
        score = min(score, 25.0)
    return round(min(100.0, max(0.0, score)), 2), has_explanation, has_example


def _compute_clarity_score(
    normalized_answer: str,
    words: list[str],
    sentences: list[str],
    is_stuffed: bool,
) -> float:
    """Score organization, sentence flow, and readability (0-100)."""
    word_count = len(words)
    if word_count == 0:
        return 0.0

    sentence_count = len(sentences)
    avg_sentence_len = word_count / max(sentence_count, 1)

    if sentence_count >= 3:
        sentence_pts = 40.0
    elif sentence_count == 2:
        sentence_pts = 32.0
    else:
        sentence_pts = 16.0 if word_count >= 10 else 8.0

    # Ideal average sentence length is ~8 to 28 words
    if 8 <= avg_sentence_len <= 28:
        pacing_pts = 35.0
    elif 5 <= avg_sentence_len <= 38:
        pacing_pts = 24.0
    else:
        pacing_pts = 12.0

    has_transitions = any(marker in normalized_answer for marker in STRUCTURE_MARKERS)
    transition_pts = 25.0 if has_transitions else (15.0 if sentence_count >= 2 else 5.0)

    score = sentence_pts + pacing_pts + transition_pts
    if is_stuffed:
        score = min(score, 30.0)
    return round(min(100.0, max(0.0, score)), 2)


def evaluate_answer(
    answer_text: str,
    question: dict[str, Any],
    weights: RubricWeights | None = None,
) -> dict[str, Any]:
    """Evaluate a candidate's typed/transcribed answer against a question rubric.

    Raises ValueError if `answer_text` is empty or whitespace-only.
    """
    if not answer_text or not answer_text.strip():
        raise ValueError("Answer cannot be empty. Please write an answer before submitting.")

    rubric = weights or RubricWeights()
    normalized_answer = normalize_text(answer_text)
    all_words = tokenize(answer_text, remove_stopwords=False)
    content_tokens = set(tokenize(answer_text, remove_stopwords=True))
    sentences = [s.strip() for s in SENTENCE_SPLIT_RE.split(answer_text) if s.strip()]

    is_stuffed = _detect_keyword_stuffing(answer_text, all_words, sentences)

    relevance_score, cosine_sim = _compute_relevance_score(
        answer_text=answer_text,
        question_text=question.get("question_text", ""),
        reference_outline=question.get("reference_outline", ""),
    )

    coverage_score, covered_concepts, missing_concepts = _compute_coverage_score(
        normalized_answer=normalized_answer,
        answer_tokens=content_tokens,
        expected_concepts=question.get("expected_concepts", []),
    )

    completeness_score, has_explanation, has_example = _compute_completeness_score(
        normalized_answer=normalized_answer,
        words=all_words,
        is_stuffed=is_stuffed,
    )

    clarity_score = _compute_clarity_score(
        normalized_answer=normalized_answer,
        words=all_words,
        sentences=sentences,
        is_stuffed=is_stuffed,
    )

    # Anti-keyword-stuffing cap on coverage credit if answer lacks real sentences
    if is_stuffed and relevance_score < 35.0:
        coverage_score = round(coverage_score * 0.6, 2)

    total_score = round(
        rubric.relevance * relevance_score
        + rubric.coverage * coverage_score
        + rubric.completeness * completeness_score
        + rubric.clarity * clarity_score,
        2,
    )

    strengths: list[str] = []
    if relevance_score >= 65:
        strengths.append("Directly addresses the question topic.")
    if covered_concepts:
        strengths.append(f"Covered key concept(s): {', '.join(covered_concepts)}.")
    if has_explanation:
        strengths.append("Includes reasoning explaining how or why the concept works.")
    if has_example:
        strengths.append("Supports the explanation with a concrete example or scenario.")
    if clarity_score >= 70:
        strengths.append("Clear, well-paced sentence structure.")
    if not strengths:
        strengths.append("Submitted an initial attempt; expanding with key concepts will raise clarity.")

    tips: list[str] = []
    if relevance_score < 40:
        tips.append("Focus more directly on what the question is asking before adding extra details.")
    if missing_concepts:
        tips.append(f"Revisit missing concept(s): {', '.join(missing_concepts)}.")
    if not has_example:
        tips.append("Add a brief real-world or code example to make the answer more concrete.")
    if is_stuffed:
        tips.append("Write full explanatory sentences rather than listing keywords.")
    elif len(all_words) < 25:
        tips.append("Expand your answer slightly to explain both the definition and why it matters.")
    if not tips:
        tips.append("Strong practice response! Try timing yourself or answering a harder follow-up.")

    if total_score >= 80:
        summary = "Strong practice response with solid relevance and concept coverage."
    elif total_score >= 55:
        summary = "Good foundation; addressing the missing concepts and adding an example will strengthen it."
    else:
        summary = "Needs further development—review the reference outline and missing concepts below."

    return {
        "relevance_score": relevance_score,
        "coverage_score": coverage_score,
        "completeness_score": completeness_score,
        "clarity_score": clarity_score,
        "total_score": total_score,
        "cosine_similarity": cosine_sim,
        "word_count": len(all_words),
        "covered_concepts": covered_concepts,
        "missing_concepts": missing_concepts,
        "strengths": strengths,
        "improvement_tip": " ".join(tips),
        "summary": summary,
        "ai_feedback": None,
    }
