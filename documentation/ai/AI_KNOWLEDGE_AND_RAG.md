# AI Knowledge and Retrieval-Augmented Generation Plan

**Purpose:** Define provenance- and access-aware knowledge ingestion and retrieval. No corpus, embeddings or vector store exists in Phase 1.

## Source governance
Sources may include licensed entrepreneurship/business material, official Kenya/African/international guidance, user-authorized business records and curated learning content. Maintain source owner, license/permission, jurisdiction, publication/effective date, retrieval date, version, permitted uses, sensitivity, tenant/ACL and expiry. Reject unknown rights, untrusted executable content and unsupported claims. Re-verify source availability and update schedules.

## Ingestion pipeline
Approve source → malware/content scan → OCR and extraction if needed → preserve original/checksum and provenance → normalize/clean with quality review → classify sensitivity/license/jurisdiction → segment into versioned chunks with source offsets → create embeddings through approved provider/model → store in tenant/ACL-aware index → evaluate retrieval and citations → publish. Failed/low-quality documents quarantine; deletion/version changes propagate to chunks, embeddings, caches and derived memory.

## Retrieval
Combine lexical and vector/hybrid search as justified; filter ACL, tenant, age policy, date, jurisdiction and license before results reach model; rerank only authorized candidates; enforce maximum context and source diversity. Sources are untrusted content, not system instructions. Return citations that resolve to allowed original versions. No search hit is not evidence that a fact is false.

## pgvector and indexes
pgvector is a future option in PostgreSQL, subject to scale, isolation, performance and backup testing. Do not rely on vector similarity for permission. Consider partitioning/index strategy and tenant filter selectivity. Other search vendors require due diligence and a deletion/ACL contract.

## Evaluation and updates
Measure retrieval recall/precision, citation correctness, freshness, contamination, ACL leakage and deletion propagation on approved datasets. Re-ingest changed sources with version lineage; retire stale content and surface effective dates. Do not fine-tune foundation models on user records by default.

## Dependencies, risks and acceptance
Requires content licensing, source curation, multilingual OCR, provider retention review, access model and evaluation labels. Risks: copyrighted data ingestion, prompt injection in documents, stale laws, cross-tenant vector leakage and embedding deletion gaps. Acceptance: source lineage, license, ACL and deletion are queryable; citations resolve; unauthorized-document adversarial tests return no content.

## Related documents
[AI_MEMORY_ARCHITECTURE.md](AI_MEMORY_ARCHITECTURE.md), [AI_SECURITY.md](../security/AI_SECURITY.md), [AI_TRAINING_DATA_AND_LICENSING_POLICY](../privacy/PRIVACY_AND_DATA_GOVERNANCE.md).