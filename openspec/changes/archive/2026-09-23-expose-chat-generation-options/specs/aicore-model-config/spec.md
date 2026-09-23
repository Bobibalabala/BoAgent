## ADDED Requirements

### Requirement: Explicit chat generation defaults

The system SHALL expose optional `temperature`, `max_tokens`, and `top_p` fields on `ModelConfig` as chat generation defaults. When a field is `None`, model construction SHALL leave the corresponding LangChain or provider default unchanged. When explicitly set, the field SHALL be mapped by the selected chat Builder to that integration's supported constructor parameter. `max_tokens` SHALL represent the output token limit and SHALL be mapped to the provider integration's corresponding parameter. `temperature` SHALL be non-negative, `max_tokens` SHALL be a positive integer, and `top_p` SHALL be within the inclusive range from 0 to 1.

#### Scenario: Map configured generation defaults for a chat model
- **WHEN** a caller creates a chat `ModelConfig` with one or more of `temperature`, `max_tokens`, and `top_p` set
- **THEN** the selected Builder passes each explicitly configured value using the LangChain integration's corresponding constructor parameter

#### Scenario: Preserve integration defaults for omitted generation values
- **WHEN** a caller creates a chat `ModelConfig` leaving any generation field as `None`
- **THEN** the selected Builder omits that parameter and preserves the integration default

#### Scenario: Reject chat generation values for embeddings
- **WHEN** a caller sets any of `temperature`, `max_tokens`, or `top_p` on a ModelConfig whose `model_kind` is `embedding`
- **THEN** ModelConfig construction raises `ModelConfigError`

#### Scenario: Reject duplicated explicit and extension values
- **WHEN** a caller sets a generation field and also provides the same public parameter name in `options`
- **THEN** ModelConfig construction raises `ModelConfigError` identifying the duplicate parameter

#### Scenario: Reject invalid generation values
- **WHEN** a caller sets a negative temperature, a non-positive or non-integer max_tokens, or top_p outside the inclusive range from 0 to 1
- **THEN** ModelConfig construction raises `ModelConfigError`

#### Scenario: Reject unsupported provider generation mapping
- **WHEN** a caller explicitly configures a generation field that the selected chat Builder cannot map to its LangChain integration
- **THEN** model creation raises `ModelConfigError` identifying the unsupported field and provider
