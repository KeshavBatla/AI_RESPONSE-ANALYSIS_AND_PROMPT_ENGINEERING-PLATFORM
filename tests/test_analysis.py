import pytest

from Gurshant.database_analysis import (
    analyze_response,
    compare_responses,
    get_database_url,
    get_evaluation_session,
    list_evaluation_sessions,
    save_evaluation_session,
)


SCORE_FIELDS = ("relevance", "clarity", "conciseness", "completeness", "structure")


def test_analysis_returns_five_bounded_scores_and_explanations():
    result = analyze_response(
        "Explain photosynthesis and name its inputs",
        "Photosynthesis uses sunlight, water, and carbon dioxide.\n"
        "1. Plants produce glucose.\n2. Oxygen is released.",
    )

    assert all(isinstance(result[field], int) for field in SCORE_FIELDS)
    assert all(0 <= result[field] <= 100 for field in SCORE_FIELDS)
    assert result["explanations"]
    assert result["structure"] == 100


@pytest.mark.parametrize(
    ("prompt", "response"),
    [("", "answer"), ("   ", "answer"), ("question", ""), ("question", "  ")],
)
def test_analysis_rejects_empty_inputs(prompt, response):
    with pytest.raises(ValueError):
        analyze_response(prompt, response)


def test_long_unstructured_response_remains_in_score_range_and_explains_weaknesses():
    response = " ".join(["unrelatedword"] * 500)
    result = analyze_response("Explain photosynthesis", response)

    assert all(0 <= result[field] <= 100 for field in SCORE_FIELDS)
    assert result["conciseness"] < 100
    assert result["structure"] == 50
    assert any("long" in explanation.lower() for explanation in result["explanations"])


def test_short_relevant_response_includes_positive_explanation():
    result = analyze_response(
        "Explain photosynthesis", "Photosynthesis converts sunlight into energy."
    )
    assert result["explanations"]


def test_explicit_bullet_count_requirement_impacts_completeness_and_structure():
    prompt = "Explain photosynthesis to a class 8 student in three bullet points."
    exact_bullets = (
        "- Sunlight powers chemical reactions in chlorophyll.\n"
        "- Plants absorb water and carbon dioxide to make photosynthesis sugar.\n"
        "- Oxygen is released into the air for living organisms."
    )
    plain_prose = (
        "Photosynthesis is how green plants make food from sunlight, water, "
        "and carbon dioxide while releasing oxygen."
    )

    exact_score = analyze_response(prompt, exact_bullets)
    prose_score = analyze_response(prompt, plain_prose)

    assert exact_score["completeness"] > prose_score["completeness"]
    assert exact_score["structure"] > prose_score["structure"]
    assert exact_score["relevance"] == 100
    assert not any("code" in exp.lower() for exp in exact_score["explanations"])


def test_compare_responses_supports_negative_and_zero_deltas():
    prompt = "Explain photosynthesis to a class 8 student in three bullet points."
    strong_original = (
        "- Photosynthesis uses sunlight to turn water and carbon dioxide into glucose.\n"
        "- Chlorophyll in leaves captures light energy for class 8 science.\n"
        "- Oxygen is released as a useful byproduct."
    )
    weak_enhanced = " ".join(["unrelated"] * 450)

    comparison = compare_responses(prompt, strong_original, weak_enhanced)

    assert comparison["is_heuristic"] is True
    assert comparison["weighting"] == "equal"
    assert comparison["overall_delta"] < 0
    assert comparison["metric_deltas"]["conciseness"] < 0
    assert comparison["metric_deltas"]["structure"] < 0

    identical = compare_responses(prompt, strong_original, strong_original)
    assert identical["overall_delta"] == 0.0
    assert all(delta == 0 for delta in identical["metric_deltas"].values())


def test_database_persistence_roundtrip(tmp_path):
    db_file = tmp_path / "test_eval.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    comparison = compare_responses(
        "Explain photosynthesis in three bullet points.",
        "Plants make food using sunlight.",
        "- Sunlight drives photosynthesis.\n- Water and CO2 form glucose.\n- Oxygen is released.",
    )
    saved = save_evaluation_session(
        original_prompt="Explain photosynthesis in three bullet points.",
        original_response="Plants make food using sunlight.",
        enhanced_prompt="Act as a science teacher. Explain photosynthesis in 3 clear bullets.",
        enhanced_response="- Sunlight drives photosynthesis.\n- Water and CO2 form glucose.\n- Oxygen is released.",
        prompt_improvements=["Added science teacher role", "Preserved 3-bullet rule"],
        comparison=comparison,
        model="gemini-3.1-flash-lite",
        mode="live",
        db_url=db_url,
    )

    assert saved["id"] >= 1
    listed = list_evaluation_sessions(limit=10, db_url=db_url)
    assert len(listed) == 1
    assert listed[0]["model"] == "gemini-3.1-flash-lite"

    fetched = get_evaluation_session(saved["id"], db_url=db_url)
    assert fetched is not None
    assert fetched["enhanced_overall"] == comparison["enhanced_overall"]


def test_get_database_url_normalizes_postgres_schemes():
    assert get_database_url("postgres://user:pass@host:5432/db") == (
        "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert get_database_url("postgresql://user:pass@host:5432/db") == (
        "postgresql+psycopg://user:pass@host:5432/db"
    )
    assert get_database_url("postgresql+psycopg2://user:pass@host:5432/db") == (
        "postgresql+psycopg2://user:pass@host:5432/db"
    )
