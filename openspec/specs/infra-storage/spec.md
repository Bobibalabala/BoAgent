# infra-storage Specification

## Purpose
TBD
## Requirements
### Requirement: Storage abstraction
The system SHALL provide an abstract base class `BaseStorageClient` that defines the interface for all object storage implementations.

#### Scenario: Abstract interface enforces contract
- **WHEN** a new storage implementation is created
- **THEN** it MUST implement all abstract methods from `BaseStorageClient`

### Requirement: Object upload
The storage client SHALL support uploading objects with key, body, and content type.

#### Scenario: Upload object
- **WHEN** client calls `put_object(key, body, content_type)`
- **THEN** system stores the object and returns success

#### Scenario: Upload with metadata
- **WHEN** client calls `put_object` with additional metadata
- **THEN** system stores the object with metadata attached

### Requirement: Object download
The storage client SHALL support downloading objects by key.

#### Scenario: Download existing object
- **WHEN** client calls `get_object(key)` for an existing object
- **THEN** system returns the object body as bytes

#### Scenario: Download non-existent object
- **WHEN** client calls `get_object(key)` for a non-existent object
- **THEN** system raises an appropriate exception

### Requirement: Object deletion
The storage client SHALL support deleting objects by key.

#### Scenario: Delete existing object
- **WHEN** client calls `delete_object(key)` for an existing object
- **THEN** system removes the object

#### Scenario: Delete non-existent object
- **WHEN** client calls `delete_object(key)` for a non-existent object
- **THEN** system completes without error (idempotent)

### Requirement: Object existence check
The storage client SHALL support checking if an object exists.

#### Scenario: Check existing object
- **WHEN** client calls `exists(key)` for an existing object
- **THEN** system returns `True`

#### Scenario: Check non-existent object
- **WHEN** client calls `exists(key)` for a non-existent object
- **THEN** system returns `False`

### Requirement: S3/MinIO production implementation
The system SHALL provide an `S3Client` implementation compatible with S3 and MinIO.

#### Scenario: S3 connection from settings
- **WHEN** system initializes `S3Client`
- **THEN** it SHALL read configuration from `settings.s3_endpoint`, `settings.s3_access_key`, `settings.s3_secret_key`, `settings.s3_bucket`

#### Scenario: MinIO compatibility
- **WHEN** system connects to MinIO endpoint
- **THEN** it SHALL work the same as S3 (S3-compatible API)

### Requirement: Local storage implementation for testing
The system SHALL provide a `LocalStorageClient` implementation using local filesystem.

#### Scenario: Local file storage
- **WHEN** test code uses `LocalStorageClient`
- **THEN** all operations store files locally without requiring S3/MinIO

### Requirement: Factory function for dependency injection
The system SHALL provide a `get_storage_client()` factory function that returns the appropriate implementation.

#### Scenario: Production mode returns S3
- **WHEN** `settings.storage_type` is "s3"
- **THEN** `get_storage_client()` returns an `S3Client` instance

#### Scenario: Test mode returns local
- **WHEN** `settings.storage_type` is "local"
- **THEN** `get_storage_client()` returns a `LocalStorageClient` instance

#### Scenario: Singleton behavior
- **WHEN** `get_storage_client()` is called multiple times
- **THEN** it returns the same instance (process-level singleton)

### Requirement: Business layer key management
The storage client SHALL accept arbitrary keys, and business modules are responsible for key naming conventions.

#### Scenario: No key prefix enforcement
- **WHEN** client calls `put_object(key="any/path/file.txt", ...)`
- **THEN** system stores the object at the exact key without modification

#### Scenario: Business module controls structure
- **WHEN** a business module needs structured keys (e.g., `skills/{id}/package.zip`)
- **THEN** the module constructs the key before calling storage client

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
