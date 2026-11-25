## MODIFIED Requirements

### Requirement: Generated image downloads SHALL use authenticated asset content

The application SHALL download generated images through the existing authenticated asset-content endpoint using the current user Bearer Token. The download SHALL use the asset filename as the suggested local filename, preserve the returned image Blob, and release temporary browser object URLs after the download is initiated. The application SHALL not expose provider URLs, API keys, or base64 payloads.

#### Scenario: Download a generated image successfully

- **WHEN** a user activates the visible “下载” control for a generated image
- **THEN** the application requests the asset content with the current Bearer Token, triggers a browser download using the generated filename, and cleans up the temporary object URL

#### Scenario: Report a failed generated image download

- **WHEN** the authenticated asset-content request fails or the response cannot be read as a Blob
- **THEN** the image remains visible, the action area reports a download failure, and no incomplete download is triggered

#### Scenario: Use a UTC timestamp in a generated image filename

- **WHEN** the system creates a generated image asset
- **THEN** its filename SHALL use the form `image-YYYY-MM-DD_HH-mm-ss-SSS.<ext>`, where the timestamp is UTC, `SSS` is a sequence number starting at `001` for images generated in that second, and `<ext>` matches the validated image format (`png`, `jpg`, or `webp`)

#### Scenario: Distinguish images generated within the same second

- **WHEN** the same running service creates multiple image assets during one UTC second
- **THEN** each asset SHALL receive a different sequence number and filename, with the sequence increasing for each asset created in that second
