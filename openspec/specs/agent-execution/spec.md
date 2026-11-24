## Purpose

Define how execution assembles a selected Agent runtime with bounded workspace, Skill, tool, and MCP capabilities.
## Requirements
### Requirement: Assemble bound Skills independently from Session workspace
The execution module SHALL resolve and expose all bound Skill roots whenever `skills` is non-empty, regardless of `workspace_enabled`. It SHALL create an ordinary Session workspace root only when `workspace_enabled` is true. Both capabilities SHALL use the existing single filesystem tool set; Skill paths under `/skills/<skill_id>/` SHALL be read-only and ordinary workspace paths SHALL be writable only when the ordinary root is enabled.

#### Scenario: Assemble Skill-only Agent
- **WHEN** the selected spec has bound Skills and `workspace_enabled` is false
- **THEN** execution creates the existing filesystem tools with bound Skill read/list/search access and no ordinary writable Session root

#### Scenario: Assemble Agent with Skills and workspace
- **WHEN** the selected spec has bound Skills and `workspace_enabled` is true
- **THEN** execution creates the same filesystem tools with both Skill read-only routes and ordinary Session workspace read/write access

#### Scenario: Do not add duplicate Skill tools
- **WHEN** execution assembles an Agent with bound Skills
- **THEN** it adds no separate `read_skill_file` or `list_skills` tool and uses the existing filesystem tools for both namespaces

### Requirement: Inject a compact Skill catalog into Agent context
The execution context SHALL include one compact Skill catalog entry per bound Skill containing `skill_id`, `name`, `description`, and `instructions_file` equal to `/skills/<skill_id>/SKILL.md`. It SHALL instruct the Agent to read the entry file with the existing workspace file tool when the task is relevant and then load referenced files progressively. It SHALL explicitly prohibit `skills://` URIs, `skills__list`, `tools.skills__list`, guessed Skill IDs, and any unregistered external Skill tool. It MUST NOT inject the full `SKILL.md` or all package file paths by default.

#### Scenario: Provide an explicit Skill entry path
- **WHEN** an Agent spec contains a bound Skill with indexed metadata
- **THEN** the system prompt includes its ID, name, description, and `/skills/<skill_id>/SKILL.md` path

#### Scenario: Progressively load Skill content
- **WHEN** the Agent determines a Skill is relevant
- **THEN** the prompt directs it to use the existing workspace read file tool for `SKILL.md`, and any further reference files are read only when the instructions require them

#### Scenario: Reject external Skill discovery instructions
- **WHEN** the Agent spec contains a bound Skill
- **THEN** the prompt explicitly rejects `skills://`, `skills__list`, `tools.skills__list`, guessed paths, and unregistered external Skill tools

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

### Requirement: Execution SHALL defer resource assembly until supported
For the first execution implementation, `tools` and `mcps` SHALL be validated as arrays and SHALL be empty unless their existing supported paths are enabled. Bound `skills` SHALL be accepted only when their local materializations have been resolved and passed as read-only workspace resources; execution SHALL reject malformed Skill bindings or unavailable materializations with a stable runtime configuration error. Execution SHALL pass an empty or configured tool collection to AgentRuntime construction and SHALL reject unsupported resource lists instead of silently dropping them.

#### Scenario: Assemble with no managed resources
- **WHEN** the selected spec contains empty `tools`, `mcps`, and `skills` arrays
- **THEN** execution constructs the AgentRuntime with no tools and does not create MCP or Skill objects

#### Scenario: Reject a configured tool before tool management exists
- **WHEN** the selected spec contains a non-empty `tools` array and no supported tool assembly path is available
- **THEN** execution fails with an explicit unsupported-resource error instead of silently dropping the tools

#### Scenario: Assemble with bound materialized Skills
- **WHEN** the selected spec contains valid Skill bindings and every referenced local materialization is available
- **THEN** execution constructs the AgentRuntime with those read-only Skill directories available through the workspace file operations

#### Scenario: Reject an unavailable bound Skill
- **WHEN** the selected spec contains a Skill binding whose local materialization is unavailable or malformed
- **THEN** execution fails with an explicit runtime configuration error instead of silently dropping the Skill
