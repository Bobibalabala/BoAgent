## MODIFIED Requirements

### Requirement: Execution SHALL assemble a runnable AgentRuntime from a selected spec
The execution module SHALL create the configured chat model through AICore and, when the selected spec contains a valid `image_generation` role, SHALL re-check the current model state and assemble a scoped platform image-generation tool before creating the AgentRuntime. It SHALL preserve existing stable errors for missing or incompatible models and SHALL not query arbitrary client model IDs during a turn. When a selected Agent model role omits `thinking`, execution SHALL pass an explicit disabled thinking configuration to AICore; explicit enabled thinking SHALL be preserved.

#### Scenario: Assemble a chat-only runtime
- **WHEN** execution receives a valid spec with a chat model and no image-generation role
- **THEN** it creates the chat model and AgentRuntime without a generation tool

#### Scenario: Assemble a runtime with generation tool
- **WHEN** execution receives a published spec with a valid image-generation role whose model remains enabled and confirmed
- **THEN** it creates the chat model, scoped generation adapter/tool, and AgentRuntime with the tool bound

#### Scenario: Disable thinking when omitted
- **WHEN** execution receives an Agent spec whose chat model configuration has no `thinking` field
- **THEN** the model creator receives `ThinkingConfig(enabled=False)` and OpenAI-compatible builders emit an explicit disabled thinking parameter

#### Scenario: Preserve enabled thinking
- **WHEN** execution receives an Agent spec whose chat model configuration has `thinking.enabled=true` and an optional effort
- **THEN** the model creator receives the enabled configuration and the same effort

#### Scenario: Reject a model disabled after publication
- **WHEN** the image-generation model was valid at publication but is disabled or deleted before execution
- **THEN** execution fails with a stable configuration or capability error before the Agent can call the tool

#### Scenario: Keep existing embedding rejection
- **WHEN** the primary chat role resolves to an embedding model
- **THEN** execution fails before invoking the Agent Creator
