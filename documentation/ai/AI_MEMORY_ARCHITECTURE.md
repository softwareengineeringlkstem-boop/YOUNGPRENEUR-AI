# AI Memory Architecture

**Purpose:** Define transparent, scoped AI context and historical memory; no persistent model memory is implemented.

## Memory classes
1. Request context: transient, minimum necessary, expires after request.
2. Conversation history: user-visible, tenant/module scoped, retention configurable.
3. User preference: explicit, editable, non-sensitive preference only.
4. Business knowledge: source-linked records authorized by tenant ACL.
5. Executive/agent memory: typed goals, decisions, lessons and approved summaries, each with provenance, owner, ACL, creation/review/expiry and deletion state.
6. Operational event history: authoritative business/audit records, not model-generated memory.

## Controls
Memory is not an implicit authorization source. Retrieve only after current policy checks. Summaries link to source record IDs/versions and identify inference. Human correction/forget requests propagate to derived summaries, embeddings and caches. Partition by tenant and agent/profile; use encryption and access logs for sensitive memory. Do not write sensitive facts to long-lived memory without documented purpose and authorization.

## Lifecycle
Create from authorized source → classify and minimize → obtain approval where required → version/attribute source/model/prompt → review/expire → propagate corrections/deletion → retain only policy-required audit evidence. Restore procedures reapply deletion/tombstone state.

## Risks and acceptance
Risks include stale memory, hidden profiling, cross-tenant contamination, prompt injection and inability to honor deletion. Acceptance: each memory item has source, scope, purpose and expiry; user/admin controls exist; access/deletion tests include derived and cached copies.

## Related documents
[AI_KNOWLEDGE_AND_RAG.md](AI_KNOWLEDGE_AND_RAG.md), [DATA_RETENTION.md](../database/DATA_RETENTION.md), [DATA_SUBJECT_RIGHTS.md](../privacy/DATA_SUBJECT_RIGHTS.md).