# 24 Object Storage Architecture

Phase 2 provides a local development storage abstraction. Future storage uses private S3-compatible or Cloudflare R2 adapters, private buckets, tenant/object ACL metadata, signed URLs, size/type validation, malware scanning, checksums and retention.

Do not store large confidential files in PostgreSQL or expose local uploads publicly. Paid storage is not configured.