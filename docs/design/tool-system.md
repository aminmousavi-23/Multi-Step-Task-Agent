# Tool system

Tools are explicit local capabilities. A `ToolRegistry` is constructed from application-owned tool instances; model
output can request only a name in that registry. Each tool declares a Pydantic `args_schema`; its JSON schema is
included in the available-tool descriptions passed to the model, and dispatch validates arguments before calling its
implementation. Unknown tools, invalid arguments, and tool exceptions return bounded `ToolObservation` errors to the
agent.

The default registry contains:

| Tool                  | Responsibility                             | Boundary                                                                                                                           |
|-----------------------|--------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------|
| `calculator`          | Basic arithmetic                           | AST allowlist for numeric constants, parentheses, unary signs, and basic arithmetic operators; no Python evaluation or names/calls |
| `text_analyzer`       | Character, word, and sentence-like counts  | Input text capped at 20,000 characters                                                                                             |
| `checklist_generator` | Format supplied actions as unchecked items | 1 to 50 supplied items, each at most 1,000 characters                                                                              |
| `risk_assessment`     | Deterministic keyword-based initial triage | 1 to 50 supplied risks, each at most 1,000 characters; output includes the matched rule basis and is not a business judgment       |

Tool implementations return JSON-compatible dictionaries. The registry checks JSON serialization before exposing data to
the model. No tool runs arbitrary model-generated code or performs external side effects.
