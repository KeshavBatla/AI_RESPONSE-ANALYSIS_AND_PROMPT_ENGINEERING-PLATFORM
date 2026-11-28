import json
import pytest

from KeshavBatla.prompt_optimizer import (
    OPTIMIZER_SYSTEM_INSTRUCTION,
    build_optimizer_user_message,
    optimize_prompt_demo,
    optimize_prompt_with_provider,
    parse_optimizer_output,
)


def test_build_optimizer_user_message_wraps_prompt_as_data():
    msg = build_optimizer_user_message("Explain recursion with an example.")
    assert "<original_prompt>" in msg
    assert "</original_prompt>" in msg
    assert "Explain recursion with an example." in msg
    assert "DATA" in OPTIMIZER_SYSTEM_INSTRUCTION


def test_parse_optimizer_output_handles_structured_json():
    payload = json.dumps(
        {
            "optimized_prompt": "Act as a CS tutor. Explain recursion to a beginner in 3 bullet points.",
            "improvements": [
                "Added tutor role framing",
                "Preserved 3-bullet formatting requirement",
            ],
        }
    )
    result = parse_optimizer_output(payload, "Explain recursion in 3 bullet points")
    assert "CS tutor" in result.optimized_prompt
    assert len(result.improvements) == 2


def test_parse_optimizer_output_strips_markdown_fences():
    fenced = '```json\n{"optimized_prompt": "Write a Python function to sort numbers.", "improvements": ["Specified Python language"]}\n```'
    result = parse_optimizer_output(fenced, "write sort code")
    assert result.optimized_prompt == "Write a Python function to sort numbers."
    assert result.improvements == ["Specified Python language"]


def test_parse_optimizer_output_falls_back_on_plain_text():
    result = parse_optimizer_output(
        "Act as a senior engineer and explain Docker containers with a bullet list.",
        "explain docker",
    )
    assert "Docker" in result.optimized_prompt
    assert len(result.improvements) >= 1


def test_parse_optimizer_output_rejects_empty():
    with pytest.raises(ValueError):
        parse_optimizer_output("   ", "prompt")


def test_optimize_prompt_demo_preserves_explicit_constraints():
    result = optimize_prompt_demo(
        "Explain photosynthesis to a class 8 student in three bullet points."
    )
    assert "three bullet points" in result.optimized_prompt.lower()
    assert len(result.improvements) >= 2


def test_optimize_prompt_with_provider_calls_adapter_once():
    calls = []

    def fake_generate(user_message, system_instruction, schema):
        calls.append((user_message, system_instruction, schema))
        return json.dumps(
            {
                "optimized_prompt": "Improved standalone instruction",
                "improvements": ["Clarified output format"],
            }
        )

    result = optimize_prompt_with_provider("Summarize AI ethics", fake_generate)
    assert len(calls) == 1
    assert result.optimized_prompt == "Improved standalone instruction"
    assert result.improvements == ["Clarified output format"]
