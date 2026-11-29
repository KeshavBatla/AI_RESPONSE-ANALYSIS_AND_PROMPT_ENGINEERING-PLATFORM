"""Heuristic response analysis, fair comparison, and SQLAlchemy persistence."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text, create_engine, desc
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from sqlalchemy.pool import NullPool

# ---------------------------------------------------------------------------
# 1. Database schema & persistence (SQLite locally, PostgreSQL via DATABASE_URL)
# ---------------------------------------------------------------------------

Base = declarative_base()

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SQLITE_PATH = REPO_ROOT / "responselens.db"

METRIC_KEYS = ("relevance", "clarity", "conciseness", "completeness", "structure")

HEURISTIC_DISCLAIMER = (
    "All scores are transparent heuristic quality indicators based on observable "
    "surface features (keyword overlap, sentence length, length bounds, prompt "
    "requirement coverage, and formatting). They do not measure factual accuracy "
    "or semantic correctness."
)


class PromptRecord(Base):
    __tablename__ = "prompts"

    id = Column(Integer, primary_key=True)
    text = Column(Text, nullable=False)
    task_type = Column(String(50))
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    responses = relationship("ResponseRecord", back_populates="prompt")


class ResponseRecord(Base):
    __tablename__ = "responses"

    id = Column(Integer, primary_key=True)
    prompt_id = Column(Integer, ForeignKey("prompts.id"))
    text = Column(Text, nullable=False)
    model = Column(String(50))
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    prompt = relationship("PromptRecord", back_populates="responses")
    analysis = relationship("AnalysisRecord", back_populates="response", uselist=False)


class AnalysisRecord(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True)
    response_id = Column(Integer, ForeignKey("responses.id"))
    relevance = Column(Float)
    clarity = Column(Float)
    conciseness = Column(Float)
    completeness = Column(Float)
    structure = Column(Float)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    response = relationship("ResponseRecord", back_populates="analysis")


class EvaluationSession(Base):
    """Persisted end-to-end prompt engineering evaluation session."""

    __tablename__ = "evaluation_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    original_prompt = Column(Text, nullable=False)
    original_response = Column(Text, nullable=False)
    enhanced_prompt = Column(Text, nullable=False)
    enhanced_response = Column(Text, nullable=False)
    prompt_improvements_json = Column(Text, nullable=False, default="[]")
    original_scores_json = Column(Text, nullable=False)
    enhanced_scores_json = Column(Text, nullable=False)
    original_overall = Column(Float, nullable=False)
    enhanced_overall = Column(Float, nullable=False)
    overall_delta = Column(Float, nullable=False)
    model = Column(String(120), nullable=False)
    mode = Column(String(20), nullable=False, default="live")
    scorer_type = Column(String(20), nullable=False, default="heuristic")
    verdict = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


def get_database_url(db_url: Optional[str] = None) -> str:
    raw_url = (db_url or os.getenv("DATABASE_URL", "")).strip()
    if not raw_url:
        return f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg://", 1)
    if raw_url.startswith("postgresql://"):
        return raw_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return raw_url


def build_engine(db_url: Optional[str] = None):
    resolved = get_database_url(db_url)
    if resolved.startswith("sqlite"):
        return create_engine(
            resolved,
            connect_args={"check_same_thread": False},
            poolclass=NullPool,
            future=True,
        )
    return create_engine(resolved, pool_pre_ping=True, future=True)


def init_db(db_url: Optional[str] = None):
    engine = build_engine(db_url)
    Base.metadata.create_all(engine)
    # Lightweight schema sync for existing SQLite/Postgres databases missing new columns
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    if "evaluation_sessions" in inspector.get_table_names():
        existing_cols = {col["name"] for col in inspector.get_columns("evaluation_sessions")}
        with engine.begin() as conn:
            if "scorer_type" not in existing_cols:
                conn.execute(
                    text("ALTER TABLE evaluation_sessions ADD COLUMN scorer_type VARCHAR(20) NOT NULL DEFAULT 'heuristic'")
                )
            if "verdict" not in existing_cols:
                conn.execute(
                    text("ALTER TABLE evaluation_sessions ADD COLUMN verdict TEXT")
                )
    return engine


def get_session(db_url: Optional[str] = None):
    engine = init_db(db_url)
    return sessionmaker(bind=engine, expire_on_commit=False)()


def save_evaluation_session(
    *,
    original_prompt: str,
    original_response: str,
    enhanced_prompt: str,
    enhanced_response: str,
    prompt_improvements: List[str],
    comparison: Dict[str, Any],
    model: str,
    mode: str = "live",
    db_url: Optional[str] = None,
) -> Dict[str, Any]:
    """Persist a completed four-panel evaluation session and return its serialized record."""
    session = get_session(db_url)
    try:
        record = EvaluationSession(
            original_prompt=original_prompt,
            original_response=original_response,
            enhanced_prompt=enhanced_prompt,
            enhanced_response=enhanced_response,
            prompt_improvements_json=json.dumps(prompt_improvements),
            original_scores_json=json.dumps(comparison["original_scores"]),
            enhanced_scores_json=json.dumps(comparison["enhanced_scores"]),
            original_overall=float(comparison["original_overall"]),
            enhanced_overall=float(comparison["enhanced_overall"]),
            overall_delta=float(comparison["overall_delta"]),
            model=model[:120],
            mode=mode[:20],
            scorer_type=str(comparison.get("scorer_type") or ("heuristic" if comparison.get("is_heuristic", True) else "judge"))[:20],
            verdict=comparison.get("verdict"),
        )
        session.add(record)
        session.commit()
        session.refresh(record)
        return serialize_evaluation_session(record)
    finally:
        session.close()


def list_evaluation_sessions(
    limit: int = 20,
    db_url: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Return recent persisted evaluation sessions newest-first."""
    safe_limit = max(1, min(int(limit), 100))
    session = get_session(db_url)
    try:
        rows = (
            session.query(EvaluationSession)
            .order_by(desc(EvaluationSession.created_at), desc(EvaluationSession.id))
            .limit(safe_limit)
            .all()
        )
        return [serialize_evaluation_session(row) for row in rows]
    finally:
        session.close()


def get_evaluation_session(
    session_id: int,
    db_url: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    session = get_session(db_url)
    try:
        row = session.get(EvaluationSession, session_id)
        return serialize_evaluation_session(row) if row is not None else None
    finally:
        session.close()


def serialize_evaluation_session(row: EvaluationSession) -> Dict[str, Any]:
    created_at = row.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return {
        "id": row.id,
        "original_prompt": row.original_prompt,
        "original_response": row.original_response,
        "enhanced_prompt": row.enhanced_prompt,
        "enhanced_response": row.enhanced_response,
        "prompt_improvements": json.loads(row.prompt_improvements_json or "[]"),
        "original_scores": json.loads(row.original_scores_json),
        "enhanced_scores": json.loads(row.enhanced_scores_json),
        "original_overall": row.original_overall,
        "enhanced_overall": row.enhanced_overall,
        "overall_delta": row.overall_delta,
        "model": row.model,
        "mode": row.mode,
        "scorer_type": getattr(row, "scorer_type", "heuristic") or "heuristic",
        "verdict": getattr(row, "verdict", None),
        "created_at": created_at.isoformat(),
    }


# ---------------------------------------------------------------------------
# 2. Heuristic response analysis & fair comparison engine
# ---------------------------------------------------------------------------

@dataclass
class AnalysisResult:
    relevance: int
    clarity: int
    conciseness: int
    completeness: int
    structure: int
    explanations: List[str] = field(default_factory=list)


_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "to", "of", "in", "on",
    "and", "or", "for", "with", "this", "that", "it", "as", "be", "at",
    "by", "from", "into", "about", "how", "what", "why", "when", "where",
    "who", "which", "your", "you", "me", "my", "can", "could", "would",
    "should", "do", "does", "did", "have", "has", "had", "will", "just",
}

_INSTRUCTION_VERBS = {
    "explain", "describe", "write", "create", "generate", "give", "list",
    "summarize", "compare", "analyze", "analyse", "make", "provide",
    "show", "tell", "outline", "please", "help",
}

_FORMAT_META_WORDS = {
    "bullet", "bullets", "point", "points", "step", "steps", "numbered",
    "item", "items", "word", "words", "sentence", "sentences", "paragraph",
    "paragraphs", "table", "json", "heading", "headings", "section", "sections",
    "student", "students", "class", "grade", "beginner", "beginners", "audience",
    "brief", "concise", "short", "summary", "one", "two", "three", "four",
    "five", "six", "seven", "eight", "nine", "ten",
}

_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}


def _tokenize_keywords(text: str, drop_instruction_verbs: bool = False) -> set[str]:
    words = {w for w in re.findall(r"\w+", text.lower()) if w not in _STOPWORDS and len(w) > 1}
    if drop_instruction_verbs:
        filtered = words - _INSTRUCTION_VERBS - _FORMAT_META_WORDS
        if filtered:
            return filtered
        fallback = words - _INSTRUCTION_VERBS
        if fallback:
            return fallback
    return words


def _keyword_overlap(prompt: str, response: str, drop_instruction_verbs: bool = False) -> float:
    prompt_words = _tokenize_keywords(prompt, drop_instruction_verbs=drop_instruction_verbs)
    response_words = _tokenize_keywords(response, drop_instruction_verbs=False)
    if not prompt_words:
        return 100.0

    matched = 0.0
    for pw in prompt_words:
        if pw in response_words:
            matched += 1.0
        elif len(pw) >= 5 and any(
            rw.startswith(pw[:5]) or pw.startswith(rw[:5])
            for rw in response_words
            if len(rw) >= 5
        ):
            matched += 0.75

    overlap = matched / len(prompt_words)
    return round(min(overlap, 1.0) * 100, 1)


def _strip_code_blocks(text: str) -> str:
    return re.sub(r"```.*?```", " ", text, flags=re.DOTALL)


def _avg_sentence_length(text: str) -> float:
    prose = _strip_code_blocks(text)
    lines = [line.strip() for line in prose.splitlines() if line.strip()]
    normalized = " ".join(
        re.sub(r"^\s*(?:[-*•]+|\d+[.)]|#+)\s+", "", line) for line in lines
    )
    sentences = re.split(r"[.!?]+", normalized)
    sentences = [s.strip() for s in sentences if s.strip()]
    if not sentences:
        return 0.0
    words_per_sentence = [len(s.split()) for s in sentences]
    return sum(words_per_sentence) / len(words_per_sentence)


def _extract_list_items(text: str) -> tuple[int, int]:
    """Return (bullet_count, numbered_count) found in markdown/plain text."""
    bullet_count = 0
    numbered_count = 0
    for line in text.splitlines():
        if re.match(r"^\s*[-*•]\s+\S", line):
            bullet_count += 1
        elif re.match(r"^\s*\d+[.)]\s+\S", line):
            numbered_count += 1
    return bullet_count, numbered_count


def _has_structure_markers(text: str) -> bool:
    bullet_count, numbered_count = _extract_list_items(text)
    has_heading = bool(re.search(r"(^|\n)\s*#{1,6}\s+\S", text))
    has_code_block = "```" in text
    has_table = bool(re.search(r"(^|\n)\s*\|.+\|\s*\n\s*\|[\s:|-]+\|", text))
    return bullet_count > 0 or numbered_count > 0 or has_heading or has_code_block or has_table


def _parse_number_token(token: str) -> Optional[int]:
    lowered = token.strip().lower()
    if lowered.isdigit():
        return int(lowered)
    return _NUMBER_WORDS.get(lowered)


def _extract_prompt_requirements(prompt: str) -> Dict[str, Any]:
    lowered = prompt.lower()
    reqs: Dict[str, Any] = {
        "bullet_count": None,
        "numbered_count": None,
        "item_count": None,
        "word_limit": None,
        "wants_bullets": bool(re.search(r"\bbullet(?:s|\s+points?)?\b", lowered)),
        "wants_numbered": bool(re.search(r"\b(?:numbered|steps?)\b", lowered)),
        "wants_json": bool(re.search(r"\bjson\b", lowered)),
        "wants_table": bool(re.search(r"\btable\b", lowered)),
        "wants_code": bool(
            re.search(
                r"\b(?:code|coding|script|function|method|algorithm|sql|python|javascript|typescript|react|html|css|(?:write|create|implement|define)\s+(?:a\s+)?class)\b",
                lowered,
            )
        ),
        "wants_brief": bool(re.search(r"\b(?:brief|concise|short|summary|summarize)\b", lowered)),
    }

    bullet_match = re.search(
        r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+bullet(?:\s*points?|s)?\b",
        lowered,
    )
    if bullet_match:
        reqs["bullet_count"] = _parse_number_token(bullet_match.group(1))
        reqs["wants_bullets"] = True

    numbered_match = re.search(
        r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:numbered\s+points?|steps?)\b",
        lowered,
    )
    if numbered_match:
        reqs["numbered_count"] = _parse_number_token(numbered_match.group(1))
        reqs["wants_numbered"] = True

    generic_count_match = re.search(
        r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:points?|items?|examples?|reasons?|tips?|ways?)\b",
        lowered,
    )
    if generic_count_match:
        reqs["item_count"] = _parse_number_token(generic_count_match.group(1))

    word_limit_match = re.search(
        r"\b(?:under|within|max(?:imum)?|at\s+most|in|around|about)\s+(\d+)\s+words\b",
        lowered,
    )
    if word_limit_match:
        reqs["word_limit"] = int(word_limit_match.group(1))

    return reqs


def analyze_response(prompt: str, response: str) -> Dict[str, Any]:
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt must be a non-empty string")
    if not isinstance(response, str) or not response.strip():
        raise ValueError("response must be a non-empty string")

    explanations: List[str] = []
    reqs = _extract_prompt_requirements(prompt)
    word_count = len(response.split())
    bullet_count, numbered_count = _extract_list_items(response)
    total_list_items = bullet_count + numbered_count

    # 1. Relevance: topic keyword overlap between prompt and response
    relevance = _keyword_overlap(prompt, response, drop_instruction_verbs=True)
    if relevance < 40:
        explanations.append(
            "Relevance is low — the response shares few key terms with the prompt."
        )

    # 2. Clarity: sentence length and readability (skip code blocks for sentence splitting)
    avg_len = _avg_sentence_length(response)
    if avg_len == 0:
        clarity = 70
    else:
        clarity = max(0, min(100, round(100 - max(0, avg_len - 20) * 3)))
    if avg_len > 25:
        explanations.append(
            "Sentences are long on average, which may reduce clarity for a general audience."
        )

    # 3. Conciseness: length relative to explicit limit or sensible general budget
    word_limit = reqs["word_limit"]
    if word_limit is not None and word_limit > 0:
        if word_count <= word_limit:
            conciseness = 100
        else:
            overflow_ratio = (word_count - word_limit) / max(1, word_limit)
            conciseness = max(0, round(100 - overflow_ratio * 80))
            explanations.append(
                f"The response is {word_count} words, exceeding the requested ~{word_limit}-word target."
            )
    else:
        soft_cap = 180 if reqs["wants_brief"] else 250
        conciseness = 100 if word_count <= soft_cap else max(0, 100 - (word_count - soft_cap) // 10)
        if word_count > 400:
            explanations.append(
                "The response is long; consider whether the prompt requested this level of detail."
            )

    # 4. Completeness: coverage of prompt sub-clauses + explicit output requirements
    prompt_parts = [
        part.strip()
        for part in re.split(r",|;| and | plus ", prompt)
        if part.strip()
    ]
    if not prompt_parts:
        prompt_parts = [prompt]
    covered = sum(
        1 for part in prompt_parts
        if _keyword_overlap(part, response, drop_instruction_verbs=True) > 25
    )
    part_coverage = (covered / len(prompt_parts)) * 100

    req_checks: List[float] = []
    if reqs["bullet_count"] is not None:
        target = reqs["bullet_count"]
        actual = bullet_count if bullet_count > 0 else total_list_items
        if actual == target:
            req_checks.append(100.0)
        elif actual > 0:
            req_checks.append(max(40.0, 100.0 - abs(actual - target) * 20.0))
            explanations.append(
                f"Prompt asked for {target} bullet point(s), while the response contains {actual} list item(s)."
            )
        else:
            req_checks.append(25.0)
            explanations.append(
                f"Prompt asked for {target} bullet point(s), but no bullet list was detected."
            )
    elif reqs["numbered_count"] is not None:
        target = reqs["numbered_count"]
        actual = numbered_count if numbered_count > 0 else total_list_items
        if actual == target:
            req_checks.append(100.0)
        elif actual > 0:
            req_checks.append(max(40.0, 100.0 - abs(actual - target) * 20.0))
            explanations.append(
                f"Prompt asked for {target} numbered item(s), while {actual} item(s) were detected."
            )
        else:
            req_checks.append(25.0)
            explanations.append(
                f"Prompt asked for {target} numbered item(s), but no list was detected."
            )
    elif reqs["item_count"] is not None:
        target = reqs["item_count"]
        if total_list_items == target:
            req_checks.append(100.0)
        elif total_list_items > 0:
            req_checks.append(max(45.0, 100.0 - abs(total_list_items - target) * 18.0))
        else:
            req_checks.append(35.0)
            explanations.append(
                f"Prompt asked for {target} point(s), but list items were not explicitly formatted."
            )

    if reqs["wants_json"]:
        stripped = response.strip()
        is_json_like = ("{" in stripped and "}" in stripped) or ("[" in stripped and "]" in stripped)
        req_checks.append(100.0 if is_json_like else 20.0)
        if not is_json_like:
            explanations.append("Prompt asked for JSON output, which was not detected.")

    if reqs["wants_table"]:
        has_table = bool(re.search(r"\|.+\|", response))
        req_checks.append(100.0 if has_table else 25.0)
        if not has_table:
            explanations.append("Prompt asked for a table, but no Markdown table was detected.")

    if reqs["wants_code"]:
        has_code = "```" in response or bool(re.search(r"\b(def |class |function |const |SELECT )\b", response))
        req_checks.append(100.0 if has_code else 35.0)
        if not has_code:
            explanations.append("Prompt appears to ask for code, but no code block was detected.")

    if req_checks:
        req_avg = sum(req_checks) / len(req_checks)
        completeness = round(part_coverage * 0.55 + req_avg * 0.45, 1)
    else:
        completeness = round(part_coverage, 1)

    if completeness < 60 and not any("prompt" in e.lower() for e in explanations):
        explanations.append(
            "Some parts of the prompt may not be fully addressed in the response."
        )

    # 5. Structure: headings, lists, tables, code blocks, and format adherence
    has_markers = _has_structure_markers(response)
    if not has_markers:
        structure = 50
        if reqs["wants_bullets"] or reqs["wants_numbered"] or reqs["wants_table"]:
            structure = 35
            explanations.append(
                "The prompt requested structured formatting, but the response is plain unformatted text."
            )
        elif word_count > 150:
            explanations.append(
                "A longer response like this could benefit from headings or bullet points."
            )
    else:
        structure = 100
        if reqs["bullet_count"] is not None:
            actual = bullet_count if bullet_count > 0 else total_list_items
            if actual != reqs["bullet_count"]:
                structure = max(65, 100 - abs(actual - reqs["bullet_count"]) * 12)
        elif reqs["wants_bullets"] and bullet_count == 0 and numbered_count > 0:
            structure = 85

    if not explanations:
        explanations.append("Response aligns well with the prompt on the measured criteria.")

    def clamp(score: float) -> int:
        return max(0, min(100, int(round(score))))

    return AnalysisResult(
        relevance=clamp(relevance),
        clarity=clamp(clarity),
        conciseness=clamp(conciseness),
        completeness=clamp(completeness),
        structure=clamp(structure),
        explanations=explanations,
    ).__dict__


def compute_overall_score(scores: Dict[str, Any]) -> float:
    """Equal-weighted mean of the five heuristic metrics."""
    total = sum(int(scores[key]) for key in METRIC_KEYS)
    return round(total / len(METRIC_KEYS), 1)


def compare_responses(
    original_prompt: str,
    original_response: str,
    enhanced_response: str,
) -> Dict[str, Any]:
    """Fairly evaluate both responses against the SAME original prompt."""
    original_scores = analyze_response(original_prompt, original_response)
    enhanced_scores = analyze_response(original_prompt, enhanced_response)

    original_overall = compute_overall_score(original_scores)
    enhanced_overall = compute_overall_score(enhanced_scores)

    metric_deltas = {
        key: int(enhanced_scores[key]) - int(original_scores[key])
        for key in METRIC_KEYS
    }
    overall_delta = round(enhanced_overall - original_overall, 1)

    comparison_summary: List[str] = []
    for key in METRIC_KEYS:
        label = key.capitalize()
        orig_val = int(original_scores[key])
        enh_val = int(enhanced_scores[key])
        delta = metric_deltas[key]
        if delta > 0:
            comparison_summary.append(
                f"{label} improved by +{delta} points ({orig_val} → {enh_val})."
            )
        elif delta < 0:
            comparison_summary.append(
                f"{label} decreased by {delta} points ({orig_val} → {enh_val})."
            )
        else:
            comparison_summary.append(
                f"{label} remained unchanged at {orig_val}/100."
            )

    return {
        "original_scores": original_scores,
        "enhanced_scores": enhanced_scores,
        "original_overall": original_overall,
        "enhanced_overall": enhanced_overall,
        "metric_deltas": metric_deltas,
        "overall_delta": overall_delta,
        "comparison_summary": comparison_summary,
        "weighting": "equal",
        "is_heuristic": True,
        "disclaimer": HEURISTIC_DISCLAIMER,
    }
