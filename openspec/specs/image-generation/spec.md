# image-generation Specification

## Purpose
TBD - created by archiving change add-agent-image-generation. Update Purpose after archive.
## Requirements
### Requirement: Image generation models SHALL expose a verified capability
The model management module SHALL support an `image_generation` operation with text input and image output. It SHALL probe an OpenAI-compatible `/images/generations` endpoint, accept URL or base64 image data, validate the resulting image, and distinguish supported, unsupported, and error states.

#### Scenario: Probe a URL image result
- **WHEN** a configured generation endpoint returns one reachable valid PNG, JPEG, or WebP URL
- **THEN** the probe stores `image_generation.status=supported` and `supported=true` without storing the URL

#### Scenario: Probe a base64 image result
- **WHEN** the endpoint returns valid `b64_json` image data
- **THEN** the probe decodes and validates the image and records supported without persisting base64 data

#### Scenario: Reject invalid generation output
- **WHEN** the endpoint returns empty data, invalid base64, non-image bytes, an oversized image, or excessive pixel dimensions
- **THEN** the probe records an error or unsupported result and does not allow capability confirmation

#### Scenario: Record explicit provider rejection
- **WHEN** the endpoint explicitly reports that image generation is unsupported
- **THEN** the probe records `status=unsupported` and `supported=false`

#### Scenario: Record transient probe failure
- **WHEN** the generation request times out or encounters a network or response parsing failure
- **THEN** the probe records `status=error` and `supported=null` with a redacted error summary

### Requirement: Image generation adapter SHALL use a bounded OpenAI-compatible contract
The runtime adapter SHALL send a model, prompt, and bounded optional generation parameters, and SHALL return validated binary image data without exposing raw provider responses or credentials.

#### Scenario: Generate from a prompt
- **WHEN** the scoped runtime tool calls the adapter with a non-empty prompt and configured model
- **THEN** the adapter sends a compatible generation request and returns one validated image result

#### Scenario: Reject unsafe or excessive response
- **WHEN** the provider response exceeds configured byte, timeout, or pixel limits
- **THEN** the adapter aborts or rejects the result with a stable safe error

#### Scenario: Do not persist provider location
- **WHEN** the provider returns a URL
- **THEN** the adapter downloads it under server-controlled restrictions and returns bytes without exposing or persisting the provider URL

### Requirement: Image generation capability SHALL be confirmed only from successful evidence
The model service SHALL accept `image_generation` confirmation only when the latest probe explicitly reports supported. Error, unsupported, skipped, or missing probe evidence SHALL be rejected.

#### Scenario: Confirm supported generation
- **WHEN** an administrator confirms an operation matching a successful image-generation probe
- **THEN** the model stores `name=image_generation`, `input_modalities=[text]`, and `output_modalities=[image]` with audit metadata

#### Scenario: Reject unproven generation
- **WHEN** an administrator confirms image generation after an error, unsupported, skipped, or absent probe
- **THEN** the request fails with the model capability conflict and stores no such confirmed operation

