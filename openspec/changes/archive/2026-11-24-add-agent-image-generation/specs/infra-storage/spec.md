## ADDED Requirements

### Requirement: Storage SHALL support private generated image objects
The storage boundary SHALL support writing validated generated image bytes under `boagent/images/{asset_id}.{extension}` and deleting an unreferenced staged object when the caller can establish that it is not referenced by a formal Turn `assets` entry. It SHALL not create public URLs or expose provider locations.

#### Scenario: Write a generated image object
- **WHEN** the generation service uploads validated bytes with a server-generated asset ID
- **THEN** storage writes the object under the private generated-image namespace with the requested MIME type

#### Scenario: Delete an unreferenced generated object
- **WHEN** generation fails before a formal Turn references the asset
- **THEN** storage deletes the object idempotently without affecting other generated images

#### Scenario: Preserve private storage
- **WHEN** a generated image is stored
- **THEN** no permanent public URL or provider URL is returned by the storage boundary
