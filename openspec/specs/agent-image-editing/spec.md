# agent-image-editing Specification

## Purpose
Define scoped single-image editing for Agents, including provider selection, historical asset resolution, safe persistence, and formal/Debug history behavior.

## Requirements
### Requirement: Agent SHALL provide a scoped single-image editing tool
The execution layer SHALL expose an `image_editing` tool only when the Agent has an independently configured `image_editing` model role bound to an enabled unified `image` model with confirmed `image_editing` capability. The tool SHALL accept an editing prompt and one `asset_id` source reference. The Agent MAY select any image asset identity present in loaded conversation history. The tool SHALL not preload or scan all historical images and SHALL not accept a provider object key or arbitrary storage path.

#### Scenario: Assemble editing tool for a confirmed model binding
- **WHEN** a published or debug Agent binds an enabled image model whose confirmed capabilities include `image_editing`
- **THEN** runtime resolves provider configuration from the model record and assembles one scoped `image_editing` tool

#### Scenario: Keep generation and editing bindings independent
- **WHEN** an Agent binds the same image model to both `image_generation` and `image_editing`
- **THEN** runtime assembles both tools using the same model record and provider adapter factory

#### Scenario: Do not assemble an unconfirmed editing tool
- **WHEN** an Agent has no editing model binding or the bound image model lacks confirmed `image_editing`
- **THEN** runtime does not expose `image_editing`

#### Scenario: Reject an unknown or cross-session source asset
- **WHEN** the Agent calls `image_editing` with an asset ID that cannot be resolved in the current owner, Agent, and Session scope
- **THEN** the tool returns a stable missing-resource error without invoking the provider

### Requirement: Image editing SHALL resolve source bytes through server-owned metadata
The editing tool SHALL resolve the selected source image by `asset_id` through server-owned Turn asset metadata. It SHALL validate owner, Agent, Session/DebugSession, image MIME type, size limits, and private object namespace before reading bytes. It SHALL never trust a model-supplied object key or construct an object key from an unvalidated asset ID.

#### Scenario: Edit an identified historical asset
- **WHEN** the Agent supplies an asset ID present in an accessible completed Turn
- **THEN** the service resolves its metadata, reads the private object on demand, and sends the image bytes and MIME type to the selected provider adapter

#### Scenario: Reject unauthorized asset metadata
- **WHEN** an asset's owner, Agent, Session, MIME type, or object namespace does not match the current execution scope
- **THEN** the service returns a stable safe failure and does not expose storage details

### Requirement: Image editing SHALL use the provider-specific adapter selected from model management
The execution layer SHALL pass the bound model record's provider, model name, API key, and optional base URL to the AICore image adapter factory. Google SHALL use `google-genai` multimodal `generate_content`; OpenAI SHALL use its official image client; OpenAI-compatible services SHALL use the configured Images API endpoints. Provider request details SHALL remain inside the respective adapters.

#### Scenario: Edit through Gemini
- **WHEN** the bound image model provider is `google`
- **THEN** the adapter sends the edit prompt and source image as multimodal `generate_content` input and returns a validated image

#### Scenario: Edit through an OpenAI-compatible service
- **WHEN** the bound image model provider is `openai_compatible`
- **THEN** the adapter sends a multipart `/images/edits` request using the model record's endpoint and credential

#### Scenario: Use a custom Google endpoint consistently
- **WHEN** the Google image model record contains a custom base URL
- **THEN** both capability probing and Agent execution use that URL through `google-genai` `HttpOptions`

#### Scenario: Keep secrets and provider responses private
- **WHEN** the adapter succeeds or fails
- **THEN** tool results and persisted answers contain no API key, provider URL, raw provider response body, or source image bytes

### Requirement: Successful edits SHALL create a new private Turn asset
A successful edit SHALL write a new private image asset, register safe metadata on the current Turn, and return an image block containing the new asset identity and display metadata. The source image SHALL remain unchanged. The asset source SHALL identify image editing and the result SHALL be eligible for later selection from loaded conversation history.

#### Scenario: Persist an edited image
- **WHEN** the provider returns a valid image
- **THEN** the service stores a new image asset, appends safe metadata to the current Turn, and returns an image block with asset ID, filename, and MIME type

#### Scenario: Preserve the source image
- **WHEN** an image is edited successfully
- **THEN** the source attachment or asset remains readable and its metadata is not overwritten

#### Scenario: Continue an edit chain
- **WHEN** a later Turn selects the asset produced by a previous edit
- **THEN** the service creates another independent asset

### Requirement: Editing failures SHALL be safe and observable
Editing errors SHALL be represented as stable safe tool failures. They SHALL not include API keys, provider credentials, private object keys, raw provider response bodies, or image bytes. A failed edit SHALL not register a usable image asset.

#### Scenario: Invalid or missing source asset
- **WHEN** the prompt is empty or the source asset cannot be resolved in the current scope
- **THEN** the tool returns a stable error before calling the provider

#### Scenario: Provider failure
- **WHEN** the selected provider rejects the request or times out
- **THEN** the tool returns a redacted failure and creates no usable image asset
