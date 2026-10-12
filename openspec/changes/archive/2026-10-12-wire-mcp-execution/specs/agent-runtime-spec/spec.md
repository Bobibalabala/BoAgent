## MODIFIED Requirements

### Requirement: Runtime spec payload must exclude management metadata
The runtime spec SHALL be generated from the database Agent record and its associated model record, and SHALL contain exactly the top-level fields `agent_info`, `model`, `prompt`, `agent_config`, `tools`, `mcps`, and `skills`. `agent_info` SHALL contain `agent_id`, `name`, `version`, and `agent_type`, where `version` is the Agent database status `draft` or `published`, and `agent_type` is copied from the Agent database record without a guessed fallback. `model` SHALL contain the associated model's `model_name` as `primary_model`, plus its `provider`, `model_kind`, `base_url`, existing encrypted API Key as `api_key`, and the Agent's `model_config` as `config`; it SHALL NOT contain the database `model_id` or plaintext credentials. The `api_key` value SHALL be copied byte-for-byte from `api_key_ciphertext` without decrypting or re-encrypting it. `prompt` SHALL contain the Agent's JSON prompt configuration, including `system` and `developer` values. `agent_config` SHALL contain the normalized Agent database `agent_config` object. The supported `agent_config.context.history_turns` value SHALL be normalized as a non-negative integer, default to `10` when missing, and SHALL NOT exceed the platform hard limit of `50`; values above the limit SHALL be rejected during configuration validation. The value SHALL control the maximum number of completed Session Turns injected into runtime context and SHALL be fixed in the immutable published snapshot. Session and turn requests SHALL NOT override it. `tools` SHALL contain runtime-instantiable snapshots resolved server-side from the Agent's ordered `tool_ids` for draft specs, or copied from the immutable publication snapshot for published specs. Each tool entry SHALL include the fields required by `AgentAssembler` to instantiate the registered builtin or configured HTTP implementation, including identity/type, input schema, parameter definitions, and safe runtime configuration. No plaintext tool authentication secret SHALL be written. `mcps` SHALL be an array where each item is a self-contained MCP connection configuration carrying the `mcp_id`, the binding's `allowed_tools`, and a `config` object with the transport, `tool_namespace`, transport-specific connection fields (url/command/args/env/cwd), headers, authentication configuration, and timeout required for `AgentAssembler` to reconstruct an MCP runtime without querying business ORM records. Both draft and published specs SHALL use the same self-contained MCP item shape; draft specs SHALL resolve the configuration from `boagent_mcps` at save time and published specs SHALL freeze it in the immutable snapshot at publish time. MCP authentication values in `config.auth_config` SHALL be Fernet-encrypted direct ciphertext, and the spec SHALL NOT contain plaintext credentials or `auth_ref` reference-name fields. `skills` SHALL remain an empty array. The spec SHALL NOT contain `description`, `owner_id`, `enabled`, `created_at`, `updated_at`, `deleted_at`, `schema_version`, `fallback_models`, `tool_call_model`, or `instruction_blocks`.

#### Scenario: Persist canonical runtime payload with tool snapshots
- **WHEN** a runtime spec is generated from an Agent and its associated model
- **THEN** the JSON object contains only `agent_info`, `model`, `prompt`, `agent_config`, `tools`, `mcps`, and `skills`, and `tools` contains runtime-instantiable snapshots for the Agent's selected tool IDs

#### Scenario: Resolve model information from the database relation
- **WHEN** an Agent has a `model_id` referencing an existing model record
- **THEN** `model.primary_model` contains that record's `model_name`, `model.provider` contains its provider, `model.model_kind` contains its model kind, `model.base_url` contains its base URL, and `model.api_key` contains its stored encrypted API Key without writing `model_id`

#### Scenario: Preserve context history configuration
- **WHEN** an Agent has `agent_config.context.history_turns` configured as a non-negative integer at most `50`
- **THEN** the runtime spec preserves that value and execution uses it as the maximum number of completed historical Turns injected into context

#### Scenario: Apply default context history configuration
- **WHEN** an Agent omits `context.history_turns`
- **THEN** the runtime spec and execution use `history_turns = 10`

#### Scenario: Reject out-of-range context history configuration
- **WHEN** an Agent has a negative, non-integer, or greater-than-50 `context.history_turns` value
- **THEN** configuration validation rejects it before the value can become an effective published runtime spec

#### Scenario: Omit management metadata while retaining encrypted credential
- **WHEN** a runtime spec is generated
- **THEN** it contains no description, ownership, enabled state, timestamps, deletion state, database model ID, plaintext credentials, schema version, fallback model, tool-call model, or instruction block fields

#### Scenario: Normalize missing configuration
- **WHEN** an Agent has null or empty prompt, model configuration, Agent configuration, or resource lists
- **THEN** prompt fields use null values, configuration fields use `{}`, and `tools`, `mcps`, and `skills` use `[]` when their corresponding bindings are empty

#### Scenario: Generate a spec without a selected model
- **WHEN** an Agent has no `model_id` or its associated Model is unavailable
- **THEN** the system generates the canonical payload with null `primary_model`, `provider`, `model_kind`, `base_url`, and `api_key` fields and does not write a model ID

#### Scenario: Reject or surface missing Agent type
- **WHEN** a runtime spec is generated from an Agent whose `agent_type` is null or blank
- **THEN** generation MUST fail with a configuration error rather than writing a spec with an inferred default Agent type

#### Scenario: Draft spec resolves MCP IDs to self-contained connection configuration
- **WHEN** an Agent draft is created, updated, or rebuilt during startup with valid `mcp_bindings`
- **THEN** the system resolves each `mcp_id` from `boagent_mcps` and writes a self-contained MCP connection configuration item into the draft spec's `mcps` array, including transport, connection fields, encrypted credentials, namespace, timeout, and the binding's `allowed_tools`, without copying MCP tool definitions or plaintext secrets

#### Scenario: Published spec uses immutable MCP connection configuration
- **WHEN** a published spec is materialized or reconciled from its immutable publication snapshot
- **THEN** its `mcps` items are taken from that snapshot's self-contained configuration and do not drift when the MCP catalog changes later

#### Scenario: Draft and published MCP item shapes are identical
- **WHEN** a draft and a published spec are generated from equivalent Agent MCP bindings
- **THEN** both files use the same MCP item shape with `mcp_id`, `allowed_tools`, and a `config` object, differing only in whether the configuration is the current catalog state or the frozen snapshot

#### Scenario: MCP credentials are encrypted ciphertext only
- **WHEN** a runtime spec is generated for an Agent with MCP bindings whose MCP has configured credentials
- **THEN** the spec's MCP `config.auth_config` contains only Fernet-encrypted direct ciphertext and contains no plaintext secret and no `auth_ref` reference-name field

#### Scenario: Assembly reads MCP config from the spec without querying business ORM
- **WHEN** the execution assembler processes a spec with non-empty `mcps`
- **THEN** it reconstructs each MCP runtime from the spec's self-contained `config` and does not query `boagent_mcps` or any business module during assembly

#### Scenario: Tool secrets remain protected
- **WHEN** a tool configuration contains authentication secrets
- **THEN** generated draft and published specs do not contain plaintext secret values

### Requirement: Published runtime specs must be materialized from supported snapshots
The system SHALL transform the Route A snapshot into the existing runtime spec format. It SHALL resolve model configuration from the model record referenced by snapshot `model_id`, preserve the existing encrypted API key representation in the runtime spec, and SHALL NOT store that credential in the publication snapshot. The publication snapshot SHALL store each MCP binding's self-contained connection configuration with encrypted direct credentials and the binding's original-name `allowed_tools`; it SHALL NOT store plaintext credentials, `auth_ref` reference names, LangChain/FastMCP objects, or a copied MCP tool catalog.

#### Scenario: Resolve model by snapshot reference
- **WHEN** a published snapshot contains a valid `model_id`
- **THEN** the materializer reads the corresponding model record and constructs the model object required by the existing runtime spec contract

#### Scenario: Preserve published context policy
- **WHEN** a published snapshot contains a validated context history configuration
- **THEN** the materialized published spec contains the same `context.history_turns` value and a published Turn uses that value rather than the current draft value

#### Scenario: Snapshot has no model
- **WHEN** a snapshot contains no `model_id`
- **THEN** materialization follows the existing draft-spec behavior for an Agent without a selected model

#### Scenario: Preserve runtime payload shape
- **WHEN** a draft or published spec is generated from equivalent Agent configuration
- **THEN** both files use the same runtime spec top-level fields and differ only in the supported configuration values represented by the snapshot

#### Scenario: Published snapshot freezes self-contained MCP configuration
- **WHEN** a publication record is created for an Agent with MCP bindings
- **THEN** the snapshot stores each binding's reconstructable MCP connection configuration with encrypted direct credentials, namespace, timeout, and original-name allowlist, and does not store plaintext credentials or runtime objects
