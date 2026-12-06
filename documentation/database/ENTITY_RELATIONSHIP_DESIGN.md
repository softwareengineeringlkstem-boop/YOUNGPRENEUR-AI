# Conceptual Entity Relationship Design

**Purpose:** Show key ownership/relationship patterns without committing premature physical tables. Diagram is conceptual and excludes many attributes/constraints; see [TABLE_CATALOGUE.md](TABLE_CATALOGUE.md). Not implemented.

```mermaid
erDiagram
  USER ||--o{ MEMBERSHIP : joins
  ORGANIZATION ||--o{ MEMBERSHIP : grants
  ORGANIZATION ||--o{ BUSINESS : contains
  BUSINESS ||--o{ BRANCH : operates
  BUSINESS ||--o{ DEPARTMENT : organizes
  MEMBERSHIP ||--o{ ROLE_GRANT : receives
  BUSINESS ||--o{ IDEA : incubates
  BUSINESS ||--o{ JOURNAL_ENTRY : records
  JOURNAL_ENTRY ||--|{ JOURNAL_LINE : balances
  BUSINESS ||--o{ PRODUCT : catalogs
  BUSINESS ||--o{ STOCK_MOVEMENT : tracks
  BUSINESS ||--o{ CUSTOMER : serves
  BUSINESS ||--o{ PROJECT : plans
  PROJECT ||--o{ TASK : contains
  USER ||--o{ ENROLLMENT : learns
  COURSE ||--o{ ENROLLMENT : enrolls
  BUSINESS ||--o{ AI_AGENT : configures
  AI_AGENT ||--o{ AI_SESSION : conducts
  AI_SESSION ||--o{ AI_ACTION : proposes
  AI_ACTION ||--o| APPROVAL : requires
  BUSINESS ||--o{ DOCUMENT : archives
  DOCUMENT ||--o{ DOCUMENT_VERSION : versions
  DOCUMENT_VERSION ||--o{ DOCUMENT_CHUNK : extracts
  BUSINESS ||--o{ AUDIT_EVENT : records
```

## Relationship rules
- User identity is global; role grants/membership are scoped, revocable and time-bounded where needed.
- Organization and business are distinct; a business may have organization ownership plus legal/business settings.
- All operational entities bind to one authoritative tenant scope; cross-tenant references are prohibited unless explicitly designed and audited.
- Journal entry lines must balance and reference valid accounts; posted entries are corrected by reversal.
- AI agent actions are proposals unless a separate policy permits the exact action; approval binds to immutable action payload/version.
- Document versions preserve checksum/provenance; chunks/embeddings inherit source ACL and deletion rules.
- Guardian relationships require verified authority/state and do not imply unrestricted access to every learner record.

## Constraints and acceptance
Physical ERD must include PK/FK/unique/check constraints, indexes, cascades/soft-delete behavior and retention per entity before migrations. Test tenant isolation and financial invariants. Dependencies: product/legal decisions and query/load profile. Risk: a conceptual diagram can be misread as completed schema; status remains planning-only.

## Related documents
[DATABASE_ARCHITECTURE.md](DATABASE_ARCHITECTURE.md), [TENANT_ISOLATION.md](TENANT_ISOLATION.md), [DATA_RETENTION.md](DATA_RETENTION.md).