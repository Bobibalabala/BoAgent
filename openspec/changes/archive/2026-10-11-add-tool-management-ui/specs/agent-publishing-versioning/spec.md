## ADDED Requirements

### Requirement: Agent publishing validates tool availability while preserving immutable snapshots
The system SHALL validate every selected tool before creating a new Agent publication. A selected tool SHALL exist, be enabled, be implementation-available, and pass its runtime configuration validation. The publication SHALL store the resolved tool metadata and configuration in the new immutable snapshot, while existing published snapshots and the current published pointer remain unchanged on validation failure.

#### Scenario: Publish with usable tool binding
- **WHEN** an authorized user publishes an Agent whose selected tools all exist and are enabled and implementation-available
- **THEN** publication succeeds and the new immutable snapshot contains the validated tool configurations

#### Scenario: Reject disabled tool binding
- **WHEN** an authorized user publishes an Agent with a selected tool that an administrator has disabled
- **THEN** publication fails with a stable conflict error and the current published version and published snapshot remain unchanged

#### Scenario: Catalog update does not mutate historical snapshot
- **WHEN** an administrator edits or disables a tool after an Agent has been published
- **THEN** the existing published snapshot remains unchanged and continues to represent the configuration captured at publication time
