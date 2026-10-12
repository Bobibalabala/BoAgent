# builtin-time-tool Specification

## Purpose
TBD

## Requirements

### Requirement: Platform time tool provides UTC date and time

The system SHALL provide a platform-level time tool under `boagent/builtin_tools/time` that implements `BaseAgentTool`, accepts an empty object input, and returns the current UTC date and time using the existing common clock utilities.

#### Scenario: Invoke time tool synchronously
- **WHEN** the time tool is invoked synchronously with no arguments
- **THEN** it SHALL return a serializable UTC date/time result in the documented format

#### Scenario: Invoke time tool asynchronously
- **WHEN** the time tool is invoked asynchronously with no arguments
- **THEN** it SHALL return the same result shape and UTC convention as the synchronous method

#### Scenario: Convert time tool for an Agent
- **WHEN** the time tool is passed through the AICore conversion entry point
- **THEN** it SHALL produce a LangChain tool with complete name, description, and empty input schema
