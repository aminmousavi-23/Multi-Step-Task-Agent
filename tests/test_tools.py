from multi_step_task_agent.application.tools import (
    CalculatorTool,
    ChecklistGeneratorTool,
    RiskAssessmentTool,
    TextAnalyzerTool,
    ToolRegistry,
    default_tool_registry,
)


def test_default_registry_contains_only_controlled_tools() -> None:
    assert default_tool_registry().names == (
        "calculator",
        "checklist_generator",
        "risk_assessment",
        "text_analyzer",
    )


def test_calculator_handles_arithmetic_without_evaluating_python() -> None:
    registry = ToolRegistry((CalculatorTool(),))
    result = registry.dispatch("calculator", {"expression": "(12 + 8) / 4"})
    assert result.ok is True
    assert result.data["result"] == 5

    rejected = registry.dispatch(
        "calculator",
        {"expression": "__import__('os').getcwd()"},
    )
    assert rejected.ok is False


def test_registry_returns_safe_observations_for_unknown_or_invalid_calls() -> None:
    registry = ToolRegistry((TextAnalyzerTool(),))
    assert registry.dispatch("unknown", {}).error == "tool is not registered"
    assert registry.dispatch("text_analyzer", {"text": "ok", "extra": "no"}).error == (
        "tool arguments failed validation"
    )


def test_text_checklist_and_risk_tools_return_structured_data() -> None:
    registry = ToolRegistry((
        TextAnalyzerTool(),
        ChecklistGeneratorTool(),
        RiskAssessmentTool(),
    ))
    analysis = registry.dispatch("text_analyzer", {"text": "One. Two!"})
    checklist = registry.dispatch("checklist_generator", {"items": ["Plan", "Review"]})
    risk = registry.dispatch(
        "risk_assessment",
        {"risks": ["security exposure", "adoption delay"]},
    )
    assert analysis.data == {"characters": 9, "words": 2, "sentences": 2}
    assert checklist.data["items"] == ["[ ] Plan", "[ ] Review"]
    assert [item["severity"] for item in risk.data["assessments"]] == ["high", "medium"]


def test_registry_rejects_duplicate_names() -> None:
    try:
        ToolRegistry((TextAnalyzerTool(), TextAnalyzerTool()))
    except ValueError as exc:
        assert "duplicate tool name" in str(exc)
    else:
        raise AssertionError("duplicate tool names should be rejected")
