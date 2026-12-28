# LLM integration plan

The project adds real LLM support through an infrastructure adapter while keeping the domain, planning, and workflow
layers provider-agnostic.

## Planned approach

1. Define an application-level model interface for structured planning, ReAct decisions, and result evaluation.
2. Keep deterministic fake models for unit and integration tests.
3. Add selectable local Ollama and OpenAI-compatible chat adapters behind one application port.
5. Validate every model response with Pydantic before it enters workflow state.
6. Apply timeouts, retry limits, token or request budgets, and explicit tool permissions.

## Provider boundary

OpenAI and Ollama adapters will live in the infrastructure layer. Application contracts will receive typed requests and
return validated domain or application objects. No provider SDK types will be exposed from domain models or graph state.

## Safety and testing

Real model calls will be opt-in through configuration and will not be required for the default test suite. Tests will
use deterministic fakes and recorded fixtures where appropriate. The system will never execute arbitrary code generated
by a model, and sensitive side effects will require human approval.

## Implemented in Milestone 6

`ChatModelAgent` implements the existing `AgentModel` port. `build_chat_model` selects `ChatOllama` or `ChatOpenAI`
according to `LLM_PROVIDER`; tool calls map back into `AgentDecision` and remain validated and executed by the
application tool registry. Provider timeout, model, endpoint, and credentials are configured through `Settings`. Tests
inject fake chat models and do not call the network.
