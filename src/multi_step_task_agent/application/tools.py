"""Explicitly registered, validated, deterministic tools."""

from __future__ import annotations

import ast
import json
import operator
from collections.abc import Iterable
from typing import Annotated, Any, Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class ToolError(ValueError):
    """Raised for a tool request that cannot be safely executed."""


class ToolObservation(BaseModel):
    """Bounded tool result returned to the agent as an observation."""

    model_config = ConfigDict(extra="forbid")

    tool_name: str = Field(min_length=1, max_length=100)
    ok: bool
    data: dict[str, Any] = Field(default_factory=dict)
    error: str | None = Field(default=None, max_length=500)


class Tool(Protocol):
    """Contract implemented by an explicitly registered local tool."""

    name: str
    description: str
    args_schema: type[BaseModel]

    def execute(self, arguments: BaseModel) -> dict[str, Any]:
        """Run validated arguments and return JSON-compatible data."""


class ToolRegistry:
    """Dispatch only to tools registered by application code."""

    def __init__(self, tools: Iterable[Tool]) -> None:
        tool_map: dict[str, Tool] = {}
        for tool in tools:
            if tool.name in tool_map:
                raise ValueError(f"duplicate tool name: {tool.name}")
            tool_map[tool.name] = tool
        self._tools = tool_map

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._tools))

    def descriptions(self) -> tuple[dict[str, Any], ...]:
        return tuple(
            {
                "name": name,
                "description": self._tools[name].description,
                "parameters": self._tools[name].args_schema.model_json_schema(),
            }
            for name in self.names
        )

    def dispatch(self, name: str, arguments: dict[str, Any]) -> ToolObservation:
        tool = self._tools.get(name)
        if tool is None:
            return ToolObservation(
                tool_name=name or "unknown",
                ok=False,
                error="tool is not registered",
            )
        try:
            validated = tool.args_schema.model_validate(arguments)
        except ValidationError:
            return ToolObservation(
                tool_name=name,
                ok=False,
                error="tool arguments failed validation",
            )
        try:
            data = tool.execute(validated)
            # Keep return values JSON-compatible across the tool boundary.
            json.dumps(data, allow_nan=False)
        except Exception as exc:  # noqa: BLE001 - convert tool failures to observations
            return ToolObservation(
                tool_name=name,
                ok=False,
                error=f"tool execution failed: {type(exc).__name__}",
            )
        return ToolObservation(tool_name=name, ok=True, data=data)


class CalculatorArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    expression: str = Field(min_length=1, max_length=200)


class CalculatorTool:
    name = "calculator"
    description = (
        "Evaluate arithmetic expressions with numeric constants and +, -, *, /, //, %, **, "
        "and parentheses."
    )
    args_schema = CalculatorArgs
    _binary_operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }
    _unary_operators = {ast.UAdd: operator.pos, ast.USub: operator.neg}

    def execute(self, arguments: BaseModel) -> dict[str, Any]:
        expression = CalculatorArgs.model_validate(arguments).expression
        try:
            tree = ast.parse(expression, mode="eval")
            result = self._evaluate(tree.body)
        except (SyntaxError, ValueError, TypeError, ZeroDivisionError, OverflowError) as exc:
            raise ToolError("unsupported or invalid arithmetic expression") from exc
        if isinstance(result, float) and not (float("-inf") < result < float("inf")):
            raise ToolError("result is outside the supported numeric range")
        return {"expression": expression, "result": result}

    @classmethod
    def _evaluate(cls, node: ast.AST) -> int | float:
        if isinstance(node, ast.Constant) and type(node.value) in {int, float}:
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in cls._binary_operators:
            left = cls._evaluate(node.left)
            right = cls._evaluate(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ToolError("exponent is outside the supported range")
            value = cls._binary_operators[type(node.op)](left, right)
            if abs(value) > 1e100:
                raise ToolError("result is outside the supported numeric range")
            return value
        if isinstance(node, ast.UnaryOp) and type(node.op) in cls._unary_operators:
            return cls._unary_operators[type(node.op)](cls._evaluate(node.operand))
        raise ToolError("expression contains an unsupported operation")


class TextAnalyzerArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=20_000)


class TextAnalyzerTool:
    name = "text_analyzer"
    description = "Count characters, words, and sentence-like segments in text."
    args_schema = TextAnalyzerArgs

    def execute(self, arguments: BaseModel) -> dict[str, Any]:
        text = TextAnalyzerArgs.model_validate(arguments).text
        parts = text.replace("!", ".").replace("?", ".").split(".")
        sentences = [segment for segment in (part.strip() for part in parts) if segment]
        return {"characters": len(text), "words": len(text.split()), "sentences": len(sentences)}


class ChecklistGeneratorArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    items: list[Annotated[str, Field(min_length=1, max_length=1_000)]] = Field(
        min_length=1,
        max_length=50,
    )


class ChecklistGeneratorTool:
    name = "checklist_generator"
    description = "Format supplied action items as a numbered checklist."
    args_schema = ChecklistGeneratorArgs

    def execute(self, arguments: BaseModel) -> dict[str, Any]:
        items = ChecklistGeneratorArgs.model_validate(arguments).items
        cleaned = [item.strip() for item in items]
        if any(not item for item in cleaned):
            raise ToolError("checklist items must not be empty")
        return {"items": [f"[ ] {item}" for item in cleaned], "count": len(cleaned)}


class RiskAssessmentArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    risks: list[Annotated[str, Field(min_length=1, max_length=1_000)]] = Field(
        min_length=1,
        max_length=50,
    )


class RiskAssessmentTool:
    name = "risk_assessment"
    description = (
        "Assign a preliminary severity from risk wording. This deterministic triage aid is "
        "not a business judgment."
    )
    args_schema = RiskAssessmentArgs
    _high_terms = ("security", "legal", "regulatory", "data loss", "fraud", "safety")
    _medium_terms = ("delay", "cost", "capacity", "dependency", "quality", "adoption")

    def execute(self, arguments: BaseModel) -> dict[str, Any]:
        risks = RiskAssessmentArgs.model_validate(arguments).risks
        assessments = []
        for risk in risks:
            normalized = risk.casefold()
            if any(term in normalized for term in self._high_terms):
                level = "high"
                basis = "matched a high-impact triage keyword"
            elif any(term in normalized for term in self._medium_terms):
                level = "medium"
                basis = "matched a moderate-impact triage keyword"
            else:
                level = "low"
                basis = "no configured impact keyword matched"
            assessments.append({"risk": risk, "severity": level, "basis": basis})
        return {"assessments": assessments}


def default_tool_registry() -> ToolRegistry:
    """Return the four explicitly supported deterministic business tools."""

    return ToolRegistry(
        (CalculatorTool(), TextAnalyzerTool(), ChecklistGeneratorTool(), RiskAssessmentTool())
    )
