# AI Agent Catalogue

**Purpose:** Catalog planned specialist agents. All entries are design proposals, not active autonomous agents. Common guardrails: least privilege, tenant-scoped retrieval, bounded tools, citations/uncertainty, output validation, usage budget, human escalation, audit, suspend/revoke. No agent can self-expand authority.

| Agent ID | Agent | Purpose and permitted output (planned) | Key data / controls |
|---|---|---|---|
| AG-EDU-01 | Entrepreneurship Mentor | Explain, coach, quiz and suggest a learning path. | Course/learner context; age and source controls. |
| AG-INC-01 | Idea Research | Structure opportunity hypotheses and research plan. | User idea, sources, assumptions labeled. |
| AG-INC-02 | Market Research | Summarize evidence and estimate ranges. | Licensed sources/date/geography; no fabricated citations. |
| AG-INC-03 | Business Plan | Draft plan from approved workspace data. | User-reviewed source records and assumptions. |
| AG-FIN-01 | Financial | Explain scenarios and finance indicators. | Authorized records; not professional advice or transaction executor. |
| AG-FIN-02 | Accounting | Categorization suggestions and reconciliation assistance. | Ledger evidence; posting requires human/policy authorization. |
| AG-OPS-01 | Operations | Identify workflow/process improvements. | Approved SOP/KPI records. |
| AG-MKT-01 | Marketing | Draft campaign/content recommendations. | Consent, brand and spend limits. |
| AG-SAL-01 | Sales | Summarize pipeline and draft outreach. | CRM ACL; no unsolicited send. |
| AG-CRM-01 | Customer Support | Triage tickets and draft replies. | Customer ACL; escalation for uncertainty/sensitive cases. |
| AG-INV-01 | Inventory | Explain stock/reorder signals. | Movement data; draft requisitions only. |
| AG-PROC-01 | Procurement | Compare authorized quotes and draft requests. | Supplier evidence; no purchase authority. |
| AG-HR-01 | HR | Explain process and draft administrative materials. | Strict employee data; no hiring/firing/performance decision. |
| AG-TECH-01 | Technology | Explain technical options and draft designs. | Approved repository/docs; no arbitrary code execution. |
| AG-DATA-01 | Data Analyst | Answer scoped questions and explain metrics. | Semantic metric definitions, ACL, query allowlist. |
| AG-RISK-01 | Risk | Identify/score candidate risks and controls. | Source-linked evidence; human risk acceptance. |
| AG-SEC-01 | Security | Triage authorized security signals and recommend response. | Restricted telemetry; no unsupervised defensive changes. |
| AG-RPT-01 | Reporting | Draft source-linked summaries. | Authorized reports/definitions and period. |
| AG-ARC-01 | Archive | Locate historical records and cite provenance. | ACL/retention-aware search; no record restoration without authorization. |
| AG-LEARN-01 | Learning | Recommend practice and progress explanations. | Learner/course scope and age policy. |
| AG-GROW-01 | Growth | Compare growth experiments and opportunities. | Evidence and assumptions separated. |
| AG-COORD-01 | Executive Coordinator | Prepare meeting briefs and action summaries. | Invitee visibility and confidential meeting boundaries. |
| AG-COMP-01 | Compliance Information | Find applicable official materials and summarize. | Jurisdiction/date/source; not legal advice. |
| AG-DOC-01 | Document | Classify/extract/summarize permitted files. | Malware scan, ACL, OCR provenance, retention. |
| AG-AUTO-01 | Automation | Translate an approved user request into a workflow draft. | Allowlisted triggers/actions; human review before activation. |

## Executive and assistant profiles
The 25 AI executive positions and 16 specialist assistant profiles are catalogued in [FIVE_PILLARS.md](../product/FIVE_PILLARS.md). Agents are capabilities; an executive profile is a governed configuration and does not create legal authority.

## Dependencies, risks and acceptance
Requires task-specific evaluations, licensed/authorized data, policy engine and incident ownership. Risks: overlapping agents, unsupported authority and inconsistent outputs. Acceptance: each implemented agent has owner, scope, model/prompt version, eval set, tool list, data ACL and rollback/suspension procedure.