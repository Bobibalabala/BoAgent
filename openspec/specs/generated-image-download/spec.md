# generated-image-download Specification

## Purpose

Define the contextual download interaction and authenticated download behavior for generated images across conversation, debug, and historical session views.

## Requirements

### Requirement: Generated images SHALL expose a contextual download action

The web application SHALL render a generated image inside an interactive container. When the pointer hovers over the image or the container receives keyboard focus, the container SHALL reveal a semi-transparent action area anchored to the bottom of the image. The action area SHALL display a download icon and the text “下载”, and SHALL remain within the image container without changing the image layout.

#### Scenario: Reveal download action on pointer hover

- **WHEN** a user moves the pointer over a successfully loaded generated image
- **THEN** the image bottom action area becomes visible and displays “下载”

#### Scenario: Hide download action after pointer leaves

- **WHEN** a user moves the pointer away from the generated image and its action area is not focused
- **THEN** the action area becomes hidden without changing the image dimensions

#### Scenario: Reveal download action by keyboard focus

- **WHEN** a keyboard user focuses the generated image container or its download button
- **THEN** the action area is visible and the download control has an accessible name indicating that it downloads the image

### Requirement: Touch users SHALL be able to reveal the download action

On devices or interaction modes without pointer hover, tapping the generated image container SHALL toggle the visibility of the bottom action area. Tapping the download control SHALL perform the download instead of merely toggling the action area.

#### Scenario: Reveal action area by tapping an image

- **WHEN** a touch user taps a successfully loaded generated image outside the download control
- **THEN** the bottom action area becomes visible

#### Scenario: Download control remains actionable after touch reveal

- **WHEN** a touch user taps the visible “下载” control
- **THEN** the application starts the generated image download and does not treat the tap as a second image-toggle action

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

### Requirement: All generated image views SHALL use the same download interaction

The formal conversation view, Agent debug panel, and historical session view SHALL expose the same contextual download behavior for generated images while preserving their existing image loading and authorization scope.

#### Scenario: Download from formal conversation

- **WHEN** a user activates “下载” on a generated image in a formal conversation
- **THEN** the image is downloaded using that conversation’s Agent, Session, asset ID, and authorization token

#### Scenario: Download from debug panel

- **WHEN** a user activates “下载” on a generated image in the Agent debug panel
- **THEN** the image is downloaded using debug mode and the current debug session authorization context

#### Scenario: Download from historical session

- **WHEN** a user activates “下载” on a generated image in a historical session
- **THEN** the image is downloaded using the historical session’s Agent, Session, asset ID, and authorization token
