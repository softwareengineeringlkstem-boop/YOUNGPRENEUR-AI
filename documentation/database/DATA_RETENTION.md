# Data Retention, Deletion and Portability Plan

**Purpose:** Establish lifecycle requirements for live records, AI-derived artifacts, archives and backups. Final periods and legal bases require qualified Kenya and future-jurisdiction review. No retention schedule is approved or implemented in Phase 1.

## Policy principles
Collect only necessary data for a documented purpose; define controller/processor and lawful basis; set retention by category and jurisdiction; honor access/correction/objection/deletion rights subject to verified legal exceptions; document legal holds; minimize backup retention; never promise permanent storage. Records retained for legal reasons are access-restricted and not reused for unrelated AI training.

## Category plan
- Account/security: retain minimum evidence needed for security, fraud prevention and legal obligations; credential/session expiry separate.
- Learning/child data: strict minimization, institution/guardian rules, safeguarding and age transitions; schedule requires specialist review.
- Business/finance/tax/HR: business-defined and statutory retention varies by jurisdiction; configure policy and preserve required audit trail.
- Customer/marketing: consent, purpose, suppression and deletion propagation; respect unsubscribe state.
- AI prompts, outputs, retrieval logs and memory: configurable minimal retention, redaction, tenant ACL and provider terms review; no default training reuse.
- Files/archive: retention label, owner, legal hold, version/checksum, deletion state and export capability.
- Audit/security: preserve only defined security/accountability period; tightly restrict and avoid payload content.
- Backups: encrypted, time-bounded rolling retention; deleted data may persist until backup expiry under disclosed policy; restored systems reapply deletion/tombstone ledger before serving.

## Deletion propagation
On approved deletion, identify relational copies, object versions, search indexes, embeddings, caches, derived reports, third-party processors and scheduled jobs. Record completion/exception; do not leave AI memory retrievable. Legal hold or required records are isolated and documented. Test restore workflows to reapply subsequent deletion events.

## Export and archival integrity
Provide portable export formats with manifest, schema/version, checksums, timestamps, access controls and encryption where appropriate. Restore into an isolated environment, verify checksums and relational consistency, and log authorization. Archive accessibility is not an excuse to override retention/deletion law.

## Dependencies, risks and acceptance
Requires records inventory, legal basis, jurisdiction schedules, processor contracts, data mapping and rights workflow. Acceptance: every implemented category has owner, retention trigger/duration, deletion mechanism, backup expiry, legal exception and test evidence. Related [PRIVACY_AND_DATA_GOVERNANCE.md](../privacy/PRIVACY_AND_DATA_GOVERNANCE.md), [BACKUP_AND_DISASTER_RECOVERY.md](../deployment/BACKUP_AND_DISASTER_RECOVERY.md).