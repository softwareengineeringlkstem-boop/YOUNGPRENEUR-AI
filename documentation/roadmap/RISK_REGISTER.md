# Risk Register

**Purpose:** Track major product, technology, safety and delivery risks. Initial qualitative ratings are planning estimates, not measured probabilities. Review owner and rating at every phase gate.

| ID | Risk | Likelihood / impact (initial) | Mitigation / trigger | Owner / status |
|---|---|---|---|---|
| R-01 | Scope breadth delays a usable product | High / High | Prioritize one vertical slice, phase gates, research; trigger: repeated scope growth. | Product / Open |
| R-02 | Cross-tenant data leakage | Medium / Critical | Tenant model, scoped query patterns, RLS evaluation and broad negative tests. | Security/Engineering / Open |
| R-03 | AI hallucination or unsupported business/legal guidance | High / High | Source grounding, uncertainty, professional boundaries, evaluation and user correction. | AI/Product / Open |
| R-04 | AI tool/Autopilot performs unauthorized side effect | Medium / Critical | External policy engine, allowlist, limits, exact approval, revalidation, kill switch. | Security/AI / Open |
| R-05 | Child safeguarding or privacy failure | Medium / Critical | Age/guardian legal review, safe design, moderation and trained operations before youth release. | Safeguarding/Privacy / Open |
| R-06 | Kenya legal/privacy obligations misinterpreted | Medium / High | Qualified counsel, ODPC assessment, DPIA and change monitoring. | Legal/Privacy / Open |
| R-07 | Provider region/availability/terms/cost unsuitable | Medium / High | Due diligence, adapters, quotes, fallback/exit and no unverified assumptions. | Product/Operations / Open |
| R-08 | Data transfer or provider use conflicts with expectations | Medium / High | Data map, DPA/transfer assessment, minimization and consent. | Privacy / Open |
| R-09 | Incorrect financial records or duplicated payments | Medium / Critical | Double entry, Decimal, idempotency, signed webhooks, reconciliation and UAT. | Finance/Engineering / Open |
| R-10 | Backups cannot restore or expose bulk data | Medium / Critical | Separate credentials, encryption, restore drills, access alerts. | Operations / Open |
| R-11 | Content/IP licensing breach | Medium / High | Source/license registry, provenance and takedown/deletion. | Product/Legal / Open |
| R-12 | Service costs exceed ability to operate | High / High | No unnecessary Phase 1 purchase, caps, usage tracking, staged procurement. | Owner/Finance / Open |
| R-13 | Accessibility or localization excludes users | Medium / High | WCAG review, user testing in English/Kiswahili and low-bandwidth research. | Design/Product / Open |
| R-14 | Sensitive HR/customer data over-collection | Medium / High | Minimization, field-level scope, retention and privacy review. | Privacy/Product / Open |
| R-15 | Small team lacks support/incident coverage | High / High | Define owners, reduce scope, operational rota before launch. | Project Owner / Open |
| R-16 | Vendor/platform lock-in or outage | Medium / Medium | Portable exports, adapters, recovery plans and tested exit. | Architecture / Open |

## Open decisions and risk acceptance
No risk is accepted solely by this register. Assign named accountable owners, treatment, due date, evidence and residual risk approval. Related [ARCHITECTURAL_DECISIONS.md](../architecture/ARCHITECTURAL_DECISIONS.md), [THREAT_MODEL.md](../security/THREAT_MODEL.md).