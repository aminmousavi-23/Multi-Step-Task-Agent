# Milestone 7: Evaluation, refinement, and uncertainty

## Goal

Evaluate successful task results, retry a bounded number of times after refining task instructions, and expose
unresolved quality or uncertainty as a failed task result.

## Delivered

- Added validated evaluation reports with acceptance, confidence, feedback, and uncertainty notes.
- Added a provider-agnostic application executor decorator with configurable refinement and confidence limits.
- Added structured LangChain adapters for LLM-based evaluation and title/description refinement.
- Preserved task identity and execution context across refinements and capped retries at five.
- Documented evaluation behavior and updated provider/limit documentation.

## Boundaries

Evaluation and refinement are opt-in by wrapping a task executor. The graph and domain remain independent of LangChain.
An empty uncertainty list is required for acceptance, and a rejected or uncertain result cannot silently become a
successful task after the retry budget is exhausted.
