## ADDED Requirements

### Requirement: Representative image editing probe input

The system SHALL use a 512×512 non-transparent white PNG as the source image for image-editing capability probes and SHALL request that the provider turns the whole image black without adding other content.

#### Scenario: Probe sends representative white image

- **WHEN** an image-editing capability probe is executed
- **THEN** the image adapter receives a PNG source with 512×512 dimensions and a prompt requesting a full-image white-to-black edit
- **AND** the request remains a single-image edit with `n=1`

#### Scenario: Probe does not use user assets

- **WHEN** an image-editing capability probe is executed
- **THEN** the source image is generated in memory by the service
- **AND** no user attachment, session asset, or object-storage image is read

### Requirement: Validate effective image editing result

The system SHALL only mark an image-editing probe as supported when the provider returns a valid image whose declared format is supported and whose average brightness is materially lower than the all-white input. The 512×512 size requirement applies to the probe input; provider output dimensions SHALL NOT be required to match the input dimensions.

#### Scenario: Provider returns an effectively edited image

- **WHEN** the provider returns a decodable PNG, JPEG, or WebP image of any valid provider output dimensions
- **AND** the returned image has an average brightness below the configured edit threshold
- **THEN** the probe result SHALL be `status=supported` and `supported=true`

#### Scenario: Provider returns an unchanged white image

- **WHEN** the provider returns a valid image
- **AND** its average brightness does not materially decrease from the all-white source
- **THEN** the probe result SHALL be `status=error` and `supported=null`
- **AND** the error SHALL identify that the editing result did not satisfy the content check

#### Scenario: Provider returns an invalid image

- **WHEN** the provider returns a response without a valid image or an unsupported image format
- **THEN** the probe result SHALL be `status=error` and `supported=null`
- **AND** the error SHALL identify that the editing result validation failed

### Requirement: Preserve provider and probe error semantics

The system SHALL continue to use the existing image provider adapter contract and SHALL preserve the distinction between explicitly unsupported providers and probes that fail because of request, response, or content validation errors.

#### Scenario: Provider explicitly does not support editing

- **WHEN** the adapter reports an image-editing operation as unsupported
- **THEN** the probe result SHALL be `status=unsupported` and `supported=false`

#### Scenario: Probe request or validation fails

- **WHEN** the adapter raises an image provider error or the returned image fails content validation
- **THEN** the probe result SHALL be `status=error` and `supported=null`
- **AND** the adapter SHALL be closed after the probe completes
