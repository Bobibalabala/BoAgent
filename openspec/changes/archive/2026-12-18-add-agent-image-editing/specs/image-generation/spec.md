## MODIFIED Requirements

### Requirement: Image generation models SHALL expose a verified capability

The model management module SHALL represent image-capable models with the single `image` model kind. It SHALL independently probe the `image_generation` and `image_editing` operation capabilities and record a separate status, support value, latency, and safe error for each applicable operation. Image-generation probes SHALL use the adapter selected by the model record's provider and SHALL test text input with image output. Image-editing probes SHALL use the same provider adapter factory and SHALL test text plus image input with image output. An error or skipped result for one operation SHALL NOT erase an independently supported or previously confirmed other image operation.

#### Scenario: Probe both image operations on an image model
- **WHEN** an administrator probes a model whose kind is `image`
- **THEN** the model service independently probes generation and editing through the provider-specific image adapter and stores both operation results

#### Scenario: Preserve successful generation when editing probe fails
- **WHEN** an image model's generation probe succeeds and its editing probe errors or is skipped
- **THEN** `image_generation` remains available for confirmation and the partial probe failure is recorded for `image_editing`

#### Scenario: Probe Google Gemini with the configured endpoint
- **WHEN** an image model has provider `google` and an optional custom `base_url`
- **THEN** both image-generation and image-editing probes use the official `google-genai` adapter and the configured endpoint, or the SDK default endpoint when `base_url` is empty

#### Scenario: Probe an OpenAI-compatible image service
- **WHEN** an image model has provider `openai_compatible`
- **THEN** generation uses `/images/generations` and editing uses `/images/edits` through the OpenAI-compatible adapter

### Requirement: Image capabilities SHALL be confirmed from operation-specific evidence

The model service SHALL allow administrators to confirm `image_generation` only when its latest applicable probe reports `supported=true`, and SHALL allow confirmation of `image_editing` only when its latest applicable edit probe reports `supported=true`. Probe evidence SHALL be evaluated per operation, not by the overall aggregate probe status. Confirming one image operation SHALL NOT imply the other operation is supported.

#### Scenario: Confirm supported image generation after partial probe
- **WHEN** `image_generation` is supported while `image_editing` has an error status
- **THEN** the administrator can confirm `image_generation`, but cannot confirm `image_editing`

#### Scenario: Reject editing without supported evidence
- **WHEN** an administrator confirms `image_editing` after its probe is error, unsupported, skipped, or absent
- **THEN** the request fails with the model capability conflict and stores no editing confirmation

#### Scenario: Confirm both supported image operations
- **WHEN** both image operation probes report `supported=true`
- **THEN** the administrator can confirm both operations independently with their correct input and output modalities

### Requirement: Image provider adapters SHALL be selected by the model record

The AICore media image capability SHALL expose one provider-neutral asynchronous protocol for generation, editing, and client closure. Provider-specific adapters SHALL live under `core/aicore/media/image/`. The runtime SHALL select an adapter from the model record's provider, model name, API key, and optional base URL. Model records SHALL be the only source of provider connection credentials and endpoint configuration; Agent model roles SHALL reference model IDs and SHALL NOT copy API keys or base URLs. Model capability probes and Agent runtime execution SHALL use the same adapter factory and provider configuration.

#### Scenario: Select the OpenAI adapter from the model record
- **WHEN** a bound image model has provider `openai`
- **THEN** runtime selects the official OpenAI image adapter and uses the model record credentials and optional endpoint override

#### Scenario: Select an OpenAI-compatible adapter from the model record
- **WHEN** a bound image model has provider `openai_compatible`
- **THEN** runtime selects the OpenAI-compatible image adapter and uses the model record API key and base URL

#### Scenario: Select the Google adapter from the model record
- **WHEN** a bound image model has provider `google`
- **THEN** runtime selects the official `google-genai` adapter and uses the model record API key and optional custom base URL

#### Scenario: Keep Agent configuration limited to model references
- **WHEN** an Agent binds `image_generation` or `image_editing` roles
- **THEN** the Agent configuration stores the model ID and role options only, while provider, model name, credential, and endpoint are resolved from the model management record

### Requirement: Legacy image model kinds SHALL be normalized to image during compatibility rollout

The model management service SHALL treat legacy model rows whose kind is `image_generation` or `image_editing` as unified image models while the compatibility rollout is active. New and updated image model rows SHALL use the single `image` kind. Agent role validation SHALL check the selected model's confirmed operation capability independently of the legacy kind value. The compatibility mapping SHALL be removed only after stored rows have been migrated.

#### Scenario: Read a legacy generation model
- **WHEN** the model directory loads a legacy model row with kind `image_generation`
- **THEN** API and runtime treat it as model kind `image` while retaining its model ID and confirmed generation capability

#### Scenario: Read a legacy editing model
- **WHEN** the model directory loads a legacy model row with kind `image_editing`
- **THEN** API and runtime treat it as model kind `image` while retaining its model ID and confirmed editing capability

#### Scenario: Create a new image model
- **WHEN** an administrator creates or updates a Google, OpenAI, or OpenAI-compatible image model
- **THEN** the model record uses `model_kind=image` and stores generation/editing as independent probe and capability operations

## REMOVED Requirements

### Requirement: Image generation adapter SHALL use a bounded OpenAI-compatible contract

**Reason**: The image API contract is provider-specific; Gemini uses `google-genai` `generate_content`, while OpenAI-compatible providers use Images API endpoints.

**Migration**: Provider-specific request and response behavior is defined by the unified image provider protocol and the adapter selected from the model management record.
