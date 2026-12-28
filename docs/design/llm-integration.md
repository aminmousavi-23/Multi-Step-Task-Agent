# LLM integration plan

The project will add real LLM support in a future milestone while keeping the domain, planning, and workflow layers
provider-agnostic.

## Planned approach

1. Define an application-level model interface for structured planning, ReAct decisions, and result evaluation.
2. Keep deterministic fake models for unit and integration tests.
3. Add a production OpenAI adapter as the first real provider, configured through environment variables.
4. Add an optional local Ollama adapter behind the same interface when local model execution is required.
5. Validate every model response with Pydantic before it enters workflow state.
6. Apply timeouts, retry limits, token or request budgets, and explicit tool permissions.

## Provider boundary

OpenAI and Ollama adapters will live in the infrastructure layer. Application contracts will receive typed requests and
return validated domain or application objects. No provider SDK types will be exposed from domain models or graph state.

## Safety and testing

Real model calls will be opt-in through configuration and will not be required for the default test suite. Tests will
use deterministic fakes and recorded fixtures where appropriate. The system will never execute arbitrary code generated
by a model, and sensitive side effects will require human approval.

## Planned milestone

The ReAct loop and tool-calling contract are implemented in Milestone 5 with fake models. Real provider adapters and
model configuration are scheduled for Milestone 6, after the application contracts are stable. Provider settings will
come from environment variables; `.env.example` will contain safe placeholders, and local `.env` files will remain
untracked.
