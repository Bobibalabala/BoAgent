## ADDED Requirements

### Requirement: Runtime spec contains Agent construction identity
The runtime spec SHALL contain `agent_info.agent_type` copied from the Agent configuration, and SHALL preserve the value required to select the corresponding AICore Agent Creator without inferring a default.

#### Scenario: React Agent type is preserved
- **WHEN** an Agent is configured with `agent_type` equal to `react`
- **THEN** the generated spec contains `agent_info.agent_type` equal to `react`

#### Scenario: Planning Agent type is preserved
- **WHEN** an Agent is configured with `agent_type` equal to `planning`
- **THEN** the generated spec contains `agent_info.agent_type` equal to `planning`

### Requirement: Runtime spec contains complete encrypted model connection data
The runtime spec SHALL contain the associated Model's `primary_model`, `provider`, `model_kind`, `base_url`, and API Key ciphertext. The API Key SHALL be copied from the Model's existing encrypted storage value, SHALL never be decrypted during generation, and SHALL never be persisted as plaintext.

#### Scenario: Spec contains model base URL and ciphertext
- **WHEN** an Agent references a Model with a base URL and encrypted API Key
- **THEN** the generated spec contains the exact base URL and exact stored ciphertext in the model object

#### Scenario: Missing model secret remains absent
- **WHEN** the referenced Model has no API Key configured
- **THEN** the generated spec contains a null API Key field and does not create an empty or synthetic secret

#### Scenario: No model relation produces a normalized model object
- **WHEN** an Agent has no available Model relation
- **THEN** the generated spec contains null model identity, base URL, and API Key fields with an empty configuration object

### Requirement: Runtime spec generation protects credentials
Runtime spec generation and atomic persistence SHALL not expose complete API Key plaintext or ciphertext in logs, errors, HTTP responses, or test diagnostics. The generated spec file SHALL be treated as sensitive configuration because its ciphertext can be decrypted by a trusted runtime possessing the crypto key.

#### Scenario: Diagnostics do not contain credentials
- **WHEN** a spec write or payload generation fails
- **THEN** the resulting diagnostic does not include the complete API Key plaintext or ciphertext

#### Scenario: Generated file uses encrypted credential only
- **WHEN** a spec is successfully written
- **THEN** its model credential field contains ciphertext or null, never plaintext
