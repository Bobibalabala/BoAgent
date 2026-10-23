## MODIFIED Requirements

### Requirement: Agent draft and published specs contain runtime-instantiable tool snapshots
When materializing a draft runtime spec, the system SHALL resolve each Agent `tool_id` through the tool catalog and store a runtime snapshot containing all fields required by `AgentAssembler` to instantiate the builtin or HTTP tool, and SHALL resolve each MCP binding through `boagent_mcps` and store a self-contained MCP connection configuration item in the `mcps` array carrying the transport, `tool_namespace`, transport-specific connection fields, encrypted direct credentials, timeout, and the binding's `allowed_tools`. The Agent database edit-state SHALL continue to store only tool IDs and MCP binding objects. Draft and published snapshots SHALL use a consistent runtime tool and MCP shape; published snapshots SHALL remain immutable once published. A snapshot SHALL NOT contain plaintext authentication secrets or `auth_ref` reference-name fields. Missing, duplicate, disabled, deleted, or implementation-unavailable tool IDs SHALL not be materialized as executable tools. MCP bindings referencing a missing, disabled, or deleted MCP SHALL not be materialized.

#### Scenario: Save Agent with a builtin tool
- **WHEN** an Agent with a valid enabled implementation-available builtin tool is created or updated
- **THEN** its edit-state stores only the builtin `tool_id` and its draft spec contains the builtin runtime snapshot needed for registry-based instantiation

#### Scenario: Save Agent with an HTTP tool
- **WHEN** an Agent with a valid enabled implementation-available HTTP tool is created or updated
- **THEN** its edit-state stores only the HTTP `tool_id` and its draft spec contains the schema, parameters, and safe runtime configuration required by the HTTP assembler

#### Scenario: Save Agent with an MCP binding
- **WHEN** an Agent with a valid enabled non-deleted MCP binding is created or updated
- **THEN** its edit-state stores only the binding object and its draft spec `mcps` array contains a self-contained MCP connection configuration item resolved from `boagent_mcps`, with encrypted direct credentials and the binding's original-name `allowed_tools`

#### Scenario: Runtime assembler instantiates spec tools and MCP runtimes
- **WHEN** the execution assembler receives a valid generated draft or published spec
- **THEN** it instantiates the tools described in the spec and reconstructs MCP runtimes from the spec's self-contained MCP configuration without querying business ORM records

#### Scenario: Reject invalid tool binding during materialization
- **WHEN** a bound tool ID is duplicated, missing, disabled, deleted, or implementation-unavailable
- **THEN** the system rejects the save or publication before replacing the effective runtime spec and reports a stable error

#### Scenario: Reject invalid MCP binding during materialization
- **WHEN** a bound MCP is missing, disabled, or deleted at save time
- **THEN** the system rejects the save before replacing the effective draft spec and reports a stable error

#### Scenario: Keep secrets out of spec snapshots
- **WHEN** a tool or MCP configuration contains authentication secrets
- **THEN** the runtime spec contains no plaintext secret values and no `auth_ref` reference-name fields, and runtime execution uses only supported safe configuration or encrypted direct credentials

#### Scenario: Preserve published tool and MCP snapshots
- **WHEN** a bound tool's or MCP's catalog configuration changes after an Agent publication
- **THEN** the existing published spec continues to use its immutable tool and MCP snapshots while a newly saved draft may use the current catalog configuration

### Requirement: Agent management endpoints must expose CRUD and lifecycle operations
The system SHALL expose authenticated REST operations for list, create, detail, update, soft delete, duplicate, archive, enable, disable, publish, published-version list/detail, and rollback-to-draft under `/api/v1/agents`. Successful lifecycle operations SHALL synchronize the database-derived canonical Agent runtime spec according to the Agent runtime spec capability: create, update, and duplicate SHALL create or overwrite a draft spec containing self-contained tool and MCP snapshots; enable and disable SHALL update only database state; soft delete SHALL delete the Agent's managed specs; archive SHALL leave specs unchanged. Publish SHALL create an immutable publication record and materialize the published spec before switching the current published version pointer. Rollback SHALL restore a selected published snapshot to editable draft fields including MCP bindings without changing the current published version. MCP bindings SHALL be validated through live MCP discovery at publication before a usable publication is created.

#### Scenario: Publish selected MCP tools
- **WHEN** an authorized owner publishes an Agent with a concrete MCP allowlist and all names are currently advertised
- **THEN** publication succeeds with the MCP binding captured in the immutable snapshot using original names and frozen self-contained namespace and connection configuration

#### Scenario: Reject stale MCP tool selection
- **WHEN** an Agent publication contains a concrete MCP tool name that live discovery no longer advertises
- **THEN** publication fails without changing the current published version or effective published spec

#### Scenario: Publish wildcard MCP binding
- **WHEN** an Agent publication contains `allowed_tools: ['*']`
- **THEN** publication records wildcard semantics and does not persist a copied MCP tool catalog

#### Scenario: Rollback restores MCP bindings
- **WHEN** an authorized owner rolls back to a version whose snapshot contains MCP bindings
- **THEN** the draft Agent record is restored with those `mcp_bindings` and derived `mcp_ids` and the regenerated draft spec contains self-contained MCP configuration for those bindings
