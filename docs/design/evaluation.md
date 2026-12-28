# Evaluation and refinement

`EvaluatedTaskExecutor` decorates the application `TaskExecutor` port. It runs a task, sends successful output to a
`ResultEvaluator`, and accepts the result only when the evaluator accepts it, confidence meets
`EvaluationLimits.minimum_confidence`, and the uncertainty list is empty.

When an evaluation fails these checks, the optional `TaskRefiner` may revise the task title and description. Its
changes are limited to those two fields; the task ID, dependencies, status, and metadata must remain intact. The
executor then retries within `max_refinements` (default one, maximum five). Failed execution results bypass quality
evaluation. Evaluator and refiner errors become failed task results without exposing provider exception text.

After the attempt budget is exhausted, the wrapper returns `FAILED`, preserves the last output, and includes the final
feedback and uncertainty notes in the error. This keeps unresolved work visible to workflow failure policies.

`ChatModelResultEvaluator` and `ChatModelTaskRefiner` live in `infrastructure/llm` and use LangChain structured output.
They do not enter the domain or LangGraph state. Deterministic implementations can satisfy the same application
protocols without contacting a provider.
