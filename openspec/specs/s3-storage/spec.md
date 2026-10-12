# s3-storage Specification

## Purpose
TBD

## Requirements

### Requirement: Upload file to storage
The system SHALL allow uploading files to S3/MinIO storage with both synchronous and asynchronous interfaces.

#### Scenario: Successful file upload (sync)
- **WHEN** user calls `put(key, data, content_type)`
- **THEN** file is uploaded to S3 with the specified key and content type

#### Scenario: Successful file upload (async)
- **WHEN** user calls `await aput(key, data, content_type)`
- **THEN** file is uploaded to S3 asynchronously

#### Scenario: Upload with metadata
- **WHEN** user calls `put(key, data, content_type, metadata={'author': 'Alice'})`
- **THEN** file is uploaded with custom metadata attached

#### Scenario: Upload with invalid key
- **WHEN** user calls `put('', data, content_type)`
- **THEN** system raises ValueError with message "Key cannot be empty"

#### Scenario: Upload with path traversal attempt
- **WHEN** user calls `put('path/../file.txt', data, content_type)`
- **THEN** system raises ValueError with message about path traversal

### Requirement: Download file from storage
The system SHALL allow downloading files from S3/MinIO storage with both synchronous and asynchronous interfaces.

#### Scenario: Successful file download (sync)
- **WHEN** user calls `get(key)`
- **THEN** system returns file content as bytes

#### Scenario: Successful file download (async)
- **WHEN** user calls `await aget(key)`
- **THEN** system returns file content as bytes asynchronously

#### Scenario: Download non-existent file
- **WHEN** user calls `get('nonexistent.txt')`
- **THEN** system raises boto3 NoSuchKey exception

### Requirement: Delete file from storage
The system SHALL allow deleting files from S3/MinIO storage with both synchronous and asynchronous interfaces.

#### Scenario: Successful file deletion (sync)
- **WHEN** user calls `delete(key)`
- **THEN** file is removed from S3

#### Scenario: Successful file deletion (async)
- **WHEN** user calls `await adelete(key)`
- **THEN** file is removed from S3 asynchronously

#### Scenario: Delete non-existent file
- **WHEN** user calls `delete('nonexistent.txt')`
- **THEN** operation completes without error (idempotent)

### Requirement: Check file existence
The system SHALL allow checking if a file exists in S3/MinIO storage with both synchronous and asynchronous interfaces.

#### Scenario: Check existing file (sync)
- **WHEN** user calls `exists(key)` for an existing file
- **THEN** system returns True

#### Scenario: Check non-existent file (sync)
- **WHEN** user calls `exists(key)` for a non-existent file
- **THEN** system returns False

#### Scenario: Check existing file (async)
- **WHEN** user calls `await aexists(key)` for an existing file
- **THEN** system returns True

### Requirement: Get file metadata
The system SHALL allow retrieving file metadata without downloading the file content.

#### Scenario: Get metadata for existing file
- **WHEN** user calls `get_metadata(key)`
- **THEN** system returns dict with keys: size, last_modified, content_type, etag, metadata

#### Scenario: Get metadata for non-existent file
- **WHEN** user calls `get_metadata('nonexistent.txt')`
- **THEN** system raises boto3 NoSuchKey exception

### Requirement: List files in storage
The system SHALL allow listing files in S3/MinIO storage with optional prefix filtering.

#### Scenario: List all files
- **WHEN** user calls `list()`
- **THEN** system returns list of dicts with keys: key, size, last_modified, etag

#### Scenario: List files with prefix
- **WHEN** user calls `list(prefix='workspace/agent-123/')`
- **THEN** system returns only files under that prefix

#### Scenario: List with delimiter for directory-like structure
- **WHEN** user calls `list(prefix='workspace/', delimiter='/')`
- **THEN** system returns top-level entries under workspace/ (common prefixes as directories)

#### Scenario: List with max keys limit
- **WHEN** user calls `list(max_keys=10)`
- **THEN** system returns at most 10 entries

### Requirement: Normalize storage keys
The system SHALL automatically normalize all storage keys to prevent security issues and ensure consistency.

#### Scenario: Remove leading slash
- **WHEN** user calls `put('/path/file.txt', data, content_type)`
- **THEN** system normalizes key to 'path/file.txt'

#### Scenario: Remove trailing slash
- **WHEN** user calls `put('path/file.txt/', data, content_type)`
- **THEN** system normalizes key to 'path/file.txt'

#### Scenario: Merge multiple slashes
- **WHEN** user calls `put('path//to///file.txt', data, content_type)`
- **THEN** system normalizes key to 'path/to/file.txt'

#### Scenario: Reject path traversal
- **WHEN** user calls `put('path/../secret.txt', data, content_type)`
- **THEN** system raises ValueError

### Requirement: Auto-create bucket
The system SHALL automatically create the configured bucket if it does not exist on first connection.

#### Scenario: Bucket exists
- **WHEN** S3Client connects and bucket exists
- **THEN** system logs "Bucket exists" at DEBUG level and continues

#### Scenario: Bucket does not exist
- **WHEN** S3Client connects and bucket does not exist
- **THEN** system creates bucket and logs "Bucket created successfully" at INFO level

#### Scenario: Bucket creation fails
- **WHEN** S3Client tries to create bucket but lacks permission
- **THEN** system logs warning and continues (does not raise exception)

### Requirement: Retry failed operations
The system SHALL automatically retry failed S3 operations up to 3 times with adaptive backoff.

#### Scenario: Temporary network failure
- **WHEN** S3 operation fails with transient network error
- **THEN** system retries up to 3 times with adaptive backoff

#### Scenario: Permanent failure
- **WHEN** S3 operation fails with non-retriable error (e.g., 403 Forbidden)
- **THEN** system does not retry and raises exception immediately

### Requirement: Log storage operations
The system SHALL log all storage operations at DEBUG level for troubleshooting.

#### Scenario: Log successful upload
- **WHEN** file upload succeeds
- **THEN** system logs "[Storage] PUT <key> (size: <size>)" and "[Storage] PUT success: <key>"

#### Scenario: Log failed operation
- **WHEN** file operation fails
- **THEN** system logs "[Storage] <OPERATION> failed: <key>, error: <error>" at ERROR level

### Requirement: Provide storage client singleton
The system SHALL provide a factory function that returns a process-level singleton S3Client instance.

#### Scenario: Get storage client
- **WHEN** user calls `get_storage_client()`
- **THEN** system returns S3Client instance configured from settings

#### Scenario: Multiple calls return same instance
- **WHEN** user calls `get_storage_client()` multiple times
- **THEN** all calls return the same instance (singleton)

### Requirement: Configure storage with defaults
The system SHALL provide development-friendly default configuration values in settings.

#### Scenario: Default configuration
- **WHEN** no environment variables are set
- **THEN** settings use defaults: endpoint=http://localhost:9000, access_key=boagents, secret_key=boagents123, bucket=boagent

#### Scenario: Override with environment variables
- **WHEN** S3_ENDPOINT environment variable is set
- **THEN** settings use the provided value instead of default
