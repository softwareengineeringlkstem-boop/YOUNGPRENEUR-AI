# Five-Pillar Product and Module Catalogue

**Purpose:** Canonical module index. Module descriptions are planned product intent, not implemented features. IDs are stable planning identifiers; detailed cross-cutting requirements live in the Requirements, AI, Database and API documents. Unless a row states otherwise, business records are tenant-scoped, actions require backend authorization, sensitive events are audited, and AI is advisory unless separately approved by an external policy engine.

## Catalogue field conventions
Each entry gives **purpose/actions → data/output; access/AI; dependencies & acceptance**. “Authorized” means a server-enforced role/attribute grant in the active tenant, with least privilege. P0/P1 implementation priorities are phased in the roadmap, not a commitment to current availability. Shared module security baseline: tenant scope, input validation, auditability, retention and export/deletion rules. Shared API pattern: versioned REST endpoints under `/api/v1/`; database records use relational constraints and migrations. AI use is optional and must cite evidence or mark assumptions.

## Pillar 1 — EDU: AI Entrepreneurship Academy
Target users: learners, educators, mentors and institution administrators. Outputs: learning content/progress, assessment outcomes and reports. Dependencies: identity, age/safeguarding controls, content licensing and accessible delivery. Acceptance: progress is attributable to the correct learner/tenant, assessment rules are explicit, and no completion/certificate is fabricated.

| ID | Module | Planned purpose, user actions, data/output and specific acceptance |
|---|---|---|
| EDU-01 | Learning Dashboard | Learner reviews enrolled courses, progress, next activities and achievements; aggregates authorized enrollment/progress data; dashboard updates only from persisted records. |
| EDU-02 | Entrepreneurship Fundamentals | Presents staged foundational lessons and exercises; content/version and completion records; learners can resume a versioned lesson. |
| EDU-03 | Business Education | Covers business concepts and practical exercises; topic/content records; learning objectives map to lessons. |
| EDU-04 | Financial Literacy | Teaches budgeting, cash flow and financial concepts with educational examples; no examples become business transactions. |
| EDU-05 | Marketing Education | Teaches customer, positioning and marketing fundamentals; activities distinguish educational examples from campaigns. |
| EDU-06 | Business Operations Education | Teaches processes, quality and operations; learners can practice process design without changing live operations. |
| EDU-07 | Leadership Education | Teaches leadership, governance and collaboration; learner reflections have scoped visibility. |
| EDU-08 | Technology Entrepreneurship | Covers digital products and technology venture concepts; examples identify assumptions and changing technical context. |
| EDU-09 | Legal and Compliance Awareness | Provides general educational materials and official-source links; never presents content as legal advice; jurisdiction/date shown. |
| EDU-10 | AI Business Tutor | Gives age- and course-aware explanations, quizzes and study guidance using permitted course sources; citations and safety rules apply. |
| EDU-11 | Business Simulations | Runs sandbox scenarios for decisions and trade-offs; simulation state is separated from real finance/business records. |
| EDU-12 | Case Studies | Presents licensed or authorized cases and analysis prompts; source/license metadata retained. |
| EDU-13 | Assessments | Delivers quizzes/questions, attempts, scoring and feedback under published rules; immutable attempt history and accommodations supported. |
| EDU-14 | Entrepreneurship Challenges | Creates cohort or individual challenges with deadlines, rubrics and submissions; submissions visible only to authorized reviewers. |
| EDU-15 | Learning Paths | Sequences lessons by goals/skills; path version and progress persisted; prerequisites are explainable. |
| EDU-16 | Certificates and Achievements | Records eligible completion and achievement issuance; verification status and issuer shown; issuance cannot be spoofed by UI. |
| EDU-17 | Learning Resources | Catalogues documents, media and external links with license, accessibility and provenance metadata. |
| EDU-18 | Learning Analytics | Summarizes cohort/learner activity for permitted educators; aggregate by default where possible, with privacy thresholds. |
| EDU-19 | Language Learning Support | Supports English/Kiswahili and later localization; tracks language preference and content locale without implying machine translation is verified. |
| EDU-20 | Institutional Academy | Manages institution spaces, cohorts, educators, course assignment and institution-level reports; strict institution tenant isolation. |

## Pillar 2 — INC: AI Business Incubator
Target users: aspiring entrepreneurs, founders, mentors and incubator staff. Data includes idea hypotheses, sources, research, models and plans. Dependencies: evidence provenance, authorized research/search services, localization and consent where customer research collects personal data. Acceptance: assumptions, sourced facts and generated estimates are visibly distinguishable; no success or funding outcome is promised.

| ID | Module | Planned purpose, user actions, data/output and specific acceptance |
|---|---|---|
| INC-01 | Idea Generator | Brainstorms ideas from user constraints; stores prompts/criteria and candidate ideas; output labeled generated hypotheses. |
| INC-02 | Idea Workspace | Organizes ideas, notes, collaborators and versions; access follows workspace membership and changes are traceable. |
| INC-03 | Problem Discovery | Captures problem statements, interview hypotheses and evidence; evidence records retain source/date/consent context. |
| INC-04 | Opportunity Assessment | Evaluates attractiveness, feasibility and risk; scoring rubric/version and uncertainty shown. |
| INC-05 | Market Research | Collects authorized market facts and estimates; citations, access dates, geography and assumptions accompany claims. |
| INC-06 | Customer Research | Plans interviews/surveys/personas; personal data minimized and consent/retention configured. |
| INC-07 | Competitor Intelligence | Tracks competitor claims and sources; source freshness and uncertainty visible; no unauthorized access. |
| INC-08 | Business Model Designer | Builds Business Model Canvas and value propositions; versions, assumptions and collaborators recorded. |
| INC-09 | Business Plan Generator | Drafts a plan from approved workspace data; user reviews/edit/exports; generated material is not represented as verified. |
| INC-10 | Financial Projections | Models pricing, costs, revenue and scenarios with exact decimal assumptions; clearly marked estimates, not accounting entries. |
| INC-11 | Product Development | Defines customer needs, MVP scope, requirements and release milestones; links decisions to evidence. |
| INC-12 | Brand Development | Organizes names, positioning, messaging and visual briefs; rights/conflict checks remain external and explicitly unverified. |
| INC-13 | Business Registration Guidance | Provides jurisdiction-configured process references and official links; date/source visible; legal review required. |
| INC-14 | Launch Management | Coordinates launch checklist, owners and milestones; completion derived from authorized records. |
| INC-15 | Pitch Deck Studio | Structures pitch narrative and sourced metrics; every material claim linked or marked assumption. |
| INC-16 | Funding Readiness | Checks completeness and readiness indicators; not investment advice or funding guarantee. |
| INC-17 | Incubator Mentorship | Matches/schedules mentors and stores scoped feedback; consent and conflict handling defined. |
| INC-18 | Business Validation | Designs experiments, hypotheses, thresholds and results; outcome can be inconclusive or negative. |
| INC-19 | Startup Progress Tracking | Tracks milestones, risks and validated learning; reports preserve history and attribution. |
| INC-20 | Idea Portfolio | Compares/archives ideas and ownership/access; export and deletion rules apply. |

## Pillar 3 — OPS: AI Business Operating System
Target users: owners, managers, employees, accountants and approved advisers. Each domain API/database schema is separately authorized and auditable. Exact financial values use decimal types; accounting uses balanced, immutable journal entries and controlled reversals. Integrations are optional and future-phase.

### Business management
| ID | Module | Purpose, data/output and acceptance |
|---|---|---|
| OPS-BIZ-01 | Business profiles | Create/update legal/trading identity, jurisdiction, currency and lifecycle; verified fields have provenance. |
| OPS-BIZ-02 | Business workspaces | Isolate teams, records and settings; cross-business access denied by default. |
| OPS-BIZ-03 | Multiple businesses | Switch among explicit memberships; active tenant context is visible and server-validated. |
| OPS-BIZ-04 | Branches and locations | Maintain branch/time-zone/address records; location visibility follows role. |
| OPS-BIZ-05 | Business goals | Define owner, target, period and status; report progress from traceable measures. |
| OPS-BIZ-06 | Business settings | Configure locale, tax regime, currency and policies by jurisdiction; configuration is versioned. |
| OPS-BIZ-07 | Business calendar | Schedule authorized events and deadlines; timezone conversion is explicit. |
| OPS-BIZ-08 | Business documents | Link controlled documents and metadata; document permission is checked on every retrieval. |
| OPS-BIZ-09 | Business activity history | Record relevant events with actor, time, tenant and provenance; tamper resistance planned. |

### Finance and accounting
| ID | Module | Purpose, data/output and acceptance |
|---|---|---|
| OPS-FIN-01 | Chart of accounts | Manage versioned accounts and classifications; changes preserve historical mappings. |
| OPS-FIN-02 | Double-entry accounting | Post balanced journal entries and lines; debits equal credits and posted entries are not silently edited. |
| OPS-FIN-03 | Transactions | Capture categorized financial events and attachments; source/status/approval retained. |
| OPS-FIN-04 | Income and expenses | Record business income/costs; authoritative amounts use exact decimal and currency. |
| OPS-FIN-05 | Budgets | Set period/category budgets and variance; approval and version history retained. |
| OPS-FIN-06 | Cash flow | Present actual and projected flows separately; forecast assumptions are visible. |
| OPS-FIN-07 | Invoices | Issue and track invoice lifecycle; numbering, tax and jurisdiction rules require configuration/review. |
| OPS-FIN-08 | Quotations | Draft, revise and approve offers; accepted quote conversion is traceable. |
| OPS-FIN-09 | Bills and payables | Track supplier obligations, due dates and approval; payment is a separate authorized action. |
| OPS-FIN-10 | Receivables | Track customer amounts and aging; reconciliation ties to source records. |
| OPS-FIN-11 | Profit and loss | Generate period report from ledger and defined accounting policies; totals reconcile. |
| OPS-FIN-12 | Balance sheets | Report assets/liabilities/equity from balanced ledger; as-of time and basis stated. |
| OPS-FIN-13 | Bank reconciliation | Match imported statements to ledger; import provenance and unmatched items preserved. |
| OPS-FIN-14 | Tax records | Store jurisdiction-specific records; no unreviewed tax determination or filing claim. |
| OPS-FIN-15 | Financial forecasts | Model scenarios with assumptions/confidence; not posted as actuals. |
| OPS-FIN-16 | Financial reports | Export access-controlled financial statements and audit context. |
| OPS-FIN-17 | Financial approvals | Route sensitive postings/payments by independent policy; approver, limits and decision logged. |

### Inventory
| ID | Module | Purpose, data/output and acceptance |
|---|---|---|
| OPS-INV-01 | Products | Maintain SKU, unit, cost/price and tax metadata; uniqueness is tenant-scoped. |
| OPS-INV-02 | Product categories | Organize items with controlled hierarchy and stable IDs. |
| OPS-INV-03 | Stock management | Record on-hand/reserved/available quantity from movements; totals reconcile. |
| OPS-INV-04 | Warehouses | Configure storage locations and access; tenant/branch scoped. |
| OPS-INV-05 | Stock transfers | Move items between locations with dispatch/receipt states and audit. |
| OPS-INV-06 | Stock adjustments | Record counted variance, reason, actor and approval. |
| OPS-INV-07 | Batch and serial tracking | Track lot/serial, expiry and provenance where applicable; uniqueness enforced. |
| OPS-INV-08 | Inventory valuation | Calculate via configured policy and exact amounts; method is explicit. |
| OPS-INV-09 | Reorder management | Set thresholds and draft replenishment suggestions; no purchase without authorization. |
| OPS-INV-10 | Inventory forecasting | Estimate demand from permitted history; source window and uncertainty shown. |

### Sales and orders
| ID | Module | Purpose, data/output and acceptance |
|---|---|---|
| OPS-SAL-01 | Sales | Record completed sales linked to customer/items and payment status; no unsupported live metric. |
| OPS-SAL-02 | Orders | Track order lifecycle, fulfillment and changes; idempotency protects integrations. |
| OPS-SAL-03 | Order items | Persist product, quantity, price/tax snapshot; historical totals remain stable. |
| OPS-SAL-04 | Quotations | Prepare and revise customer offers; integrates with finance quotation lifecycle. |
| OPS-SAL-05 | Receipts | Issue receipt records against completed payment; jurisdiction rules reviewed. |
| OPS-SAL-06 | Discounts | Define authorized discount type/limit and approval trail. |
| OPS-SAL-07 | Returns | Track returned items, condition and disposition; stock and finance effects linked. |
| OPS-SAL-08 | Refunds | Request/approve/reconcile refund; execution requires permitted provider and approval. |
| OPS-SAL-09 | Sales analytics | Aggregate authorized sales by period/product/channel; metric definitions documented. |

### CRM
| ID | Module | Purpose, data/output and acceptance |
|---|---|---|
| OPS-CRM-01 | Customer profiles | Maintain minimum necessary contact/preferences; consent and retention tracked. |
| OPS-CRM-02 | Leads | Capture prospect origin, owner and status; marketing consent distinguished. |
| OPS-CRM-03 | Opportunities | Track value/stage/probability as estimate; transitions auditable. |
| OPS-CRM-04 | Customer interactions | Log authorized communications and purpose; sensitive content access scoped. |
| OPS-CRM-05 | Support tickets | Intake, assign, resolve and export support history; SLA definitions configurable. |
| OPS-CRM-06 | Customer feedback | Collect feedback with provenance/consent; aggregate/anonymize where feasible. |
| OPS-CRM-07 | Customer segmentation | Define transparent criteria; avoid unlawful or sensitive inference. |
| OPS-CRM-08 | Customer retention | Track permitted retention indicators and actions; no manipulative targeting. |

### Procurement
| ID | Module | Purpose, data/output and acceptance |
|---|---|---|
| OPS-PROC-01 | Supplier directory | Store supplier profile, contacts and risk flags; access limited to procurement role. |
| OPS-PROC-02 | Supplier quotations | Compare dated supplier offers and terms; source documents retained. |
| OPS-PROC-03 | Purchase requisitions | Request items/budget/need and route for approval; request is not an order. |
| OPS-PROC-04 | Purchase orders | Issue approved order, lines and lifecycle; authority and spending limits enforced. |
| OPS-PROC-05 | Purchase approvals | Apply independent approval matrix and separation of duties. |
| OPS-PROC-06 | Goods received | Record inspected receipt against PO and stock movement; discrepancy workflow. |
| OPS-PROC-07 | Supplier invoices | Match invoice to PO/receipt and route to payable; mismatch blocks automatic payment. |
| OPS-PROC-08 | Supplier performance | Summarize authorized delivery/quality data with transparent methodology. |

### Human resources
| ID | Module | Purpose, data/output and acceptance |
|---|---|---|
| OPS-HR-01 | Employee records | Maintain minimal employment profile and access-controlled documents; retention jurisdiction-specific. |
| OPS-HR-02 | Recruitment | Track candidates and consented applications; lawful purpose and deletion schedule. |
| OPS-HR-03 | Onboarding | Assign tasks and collect permitted records; checklist completion auditable. |
| OPS-HR-04 | Departments | Maintain organizational units and manager assignments. |
| OPS-HR-05 | Teams | Manage membership and team-level access. |
| OPS-HR-06 | Attendance | Capture attendance under policy; access and monitoring transparency required. |
| OPS-HR-07 | Leave | Request/approve leave; only necessary details exposed. |
| OPS-HR-08 | Performance | Record goals/reviews with fairness, access and appeal considerations. |
| OPS-HR-09 | Training | Assign courses and track completion; link to Academy only with permission. |
| OPS-HR-10 | Employee documents | Store metadata and controlled file versions; scanning and access logs required. |
| OPS-HR-11 | Offboarding | Revoke access and manage retention/export checklist; ownership reassigned through approved process. |

### Marketing
| ID | Module | Purpose, data/output and acceptance |
|---|---|---|
| OPS-MKT-01 | Marketing strategies | Plan audience, goals, channels and evidence; version decisions. |
| OPS-MKT-02 | Brand management | Manage approved brand assets/usage; licensing and access metadata retained. |
| OPS-MKT-03 | Campaigns | Plan and track campaign lifecycle/budget; spend requires limits and approvals. |
| OPS-MKT-04 | Campaign budgets | Set authorized budgets and actuals; no model may spend beyond policy. |
| OPS-MKT-05 | Social media management | Connect accounts only through secure provider authorization; least scope. |
| OPS-MKT-06 | Content creation | Draft content with human review and rights checks; generated text is labeled internally. |
| OPS-MKT-07 | Post scheduling | Schedule authorized content with cancel/retry/audit controls. |
| OPS-MKT-08 | Email campaigns | Send only through consent/compliance-configured service; suppression respected. |
| OPS-MKT-09 | SMS campaigns | Require opt-in, country rules and provider verification; cost preview/approval. |
| OPS-MKT-10 | WhatsApp campaigns | Use approved Business Platform and templates; consent, policy and country availability checked. |
| OPS-MKT-11 | Marketing analytics | Reconcile provider data and document metric definitions. |
| OPS-MKT-12 | SEO | Recommend content/technical improvements; no ranking guarantee. |
| OPS-MKT-13 | Customer acquisition | Attribute permitted campaigns and costs; avoid unsupported attribution claims. |

### Website and online store
| ID | Module | Purpose, data/output and acceptance |
|---|---|---|
| OPS-WEB-01 | Website builder | Configure pages/templates and publishing rights; preview before deploy. |
| OPS-WEB-02 | Website pages | Version page content and metadata; safe rendering and accessibility checks. |
| OPS-WEB-03 | Product catalogue | Publish approved products/prices/availability; source of truth defined. |
| OPS-WEB-04 | Online store | Present tenant-branded catalogue and policies; tenant boundaries verified. |
| OPS-WEB-05 | Shopping cart | Maintain temporary cart with expiry and integrity controls. |
| OPS-WEB-06 | Checkout | Confirm price, delivery, tax and consent; no payment data stored outside compliant provider. |
| OPS-WEB-07 | Payments | Initiate provider checkout and reconcile signed webhooks idempotently. |
| OPS-WEB-08 | Orders | Connect storefront order lifecycle to Sales without duplicate records. |
| OPS-WEB-09 | Delivery | Record delivery status/provider events; external availability verified. |
| OPS-WEB-10 | Website analytics | Collect privacy-configured measures and honor consent/retention. |

### Communication
| ID | Module | Purpose, data/output and acceptance |
|---|---|---|
| OPS-COM-01 | Internal messaging | Exchange scoped messages with retention/moderation controls. |
| OPS-COM-02 | Team channels | Manage channel membership and content visibility. |
| OPS-COM-03 | Email | Send transactional/approved messages via provider; delivery status reconciled. |
| OPS-COM-04 | SMS | Send only authorized, consented messages; cost and delivery status tracked. |
| OPS-COM-05 | WhatsApp | Connect approved Business Platform workflows; templates/policy verified. |
| OPS-COM-06 | Meeting scheduling | Schedule participants, time zones and permissions. |
| OPS-COM-07 | Notifications | Route preferences and urgency with retry/deduplication. |
| OPS-COM-08 | Communication history | Store scoped metadata/content by configured retention and legal basis. |

### Projects and tasks
| ID | Module | Purpose, data/output and acceptance |
|---|---|---|
| OPS-PRJ-01 | Projects | Define scope, owner, dates and status; tenant membership enforced. |
| OPS-PRJ-02 | Tasks | Assign actionable work with due dates; updates attributed. |
| OPS-PRJ-03 | Subtasks | Model child work and roll-up status without hiding blockers. |
| OPS-PRJ-04 | Dependencies | Declare predecessor relationships and prevent invalid cycles. |
| OPS-PRJ-05 | Deadlines | Schedule reminders in correct time zone; escalation configurable. |
| OPS-PRJ-06 | Assignments | Assign authorized members and preserve reassignment history. |
| OPS-PRJ-07 | Kanban boards | Render workflow columns from persisted tasks and permission rules. |
| OPS-PRJ-08 | Timelines | Present dependency-aware milestones and changes. |
| OPS-PRJ-09 | Comments | Add scoped discussion with moderation/retention rules. |
| OPS-PRJ-10 | Attachments | Store scanned, access-controlled object references with checksums. |
| OPS-PRJ-11 | Progress reports | Summarize status from source records and show date/definition. |

### Business automation
| ID | Module | Purpose, data/output and acceptance |
|---|---|---|
| OPS-AUT-01 | Sales workflows | Trigger approved sales steps from validated events; idempotency and audit required. |
| OPS-AUT-02 | Inventory workflows | Draft reorder/stock alerts; execution remains policy controlled. |
| OPS-AUT-03 | Finance workflows | Route reconciliations/approvals; never bypass human financial controls. |
| OPS-AUT-04 | Marketing workflows | Schedule approved content/campaign steps with consent and spend checks. |
| OPS-AUT-05 | Customer support workflows | Categorize/route cases; human escalation and safe response controls. |
| OPS-AUT-06 | Procurement workflows | Automate request preparation/matching; purchase/payment requires approved authority. |
| OPS-AUT-07 | Team workflows | Trigger assignments/reminders using authorized role and schedule data. |
| OPS-AUT-08 | Scheduled workflows | Run browser-independent jobs with idempotent retry, dead-letter and monitoring. |
| OPS-AUT-09 | Notifications and escalations | Notify configured contacts based on policy; delivery outcomes and escalation logged. |

## Pillar 4 — EXE: AI Executive Leadership System
Target users: founders, directors and explicitly authorized administrators. All 25 executives use unique immutable internal IDs; abbreviations are display labels only. The permission engine is external to model output. Each selected role receives scoped knowledge/tools/objectives/KPIs and approval limits; no automatic role provisioning grants real-world authority.

| ID | Role / planned capability | Purpose, required data/output and acceptance |
|---|---|---|
| EXE-001 | AI CEO | Synthesizes strategy and accountable recommendations; cannot act as legal human CEO. |
| EXE-002 | AI COO | Analyzes processes and drafts operational priorities. |
| EXE-003 | AI CFO | Analyzes authorized finance records and flags assumptions; cannot move money. |
| EXE-004 | AI CTO | Advises technical strategy and architecture. |
| EXE-005 | AI CMO | Advises market positioning/campaigns with consent constraints. |
| EXE-006 | AI CIO | Advises information systems and data governance. |
| EXE-007 | AI CHRO | Supports policy/process analysis; human decisions required for employment actions. |
| EXE-008 | AI CSO | Supports corporate strategy; unique ID disambiguates title. |
| EXE-009 | AI CCO | Supports commercial strategy and sales operations. |
| EXE-010 | AI CXO | Supports customer experience analysis. |
| EXE-011 | AI CDO | Supports data stewardship, quality and analytics. |
| EXE-012 | AI CISO | Advises security posture; cannot waive controls or conceal incidents. |
| EXE-013 | AI CINO | Supports innovation pipeline and experiments. |
| EXE-014 | AI CPO | Supports product strategy and roadmap. |
| EXE-015 | AI CLO | Provides sourced legal/compliance information only; never legal representation/advice. |
| EXE-016 | AI CRO | Identifies risk and controls; risk acceptance stays with authorized humans. |
| EXE-017 | Procurement Executive | Reviews procurement pipeline and supplier evidence. |
| EXE-018 | AI CSCO | Supports supply-chain visibility and scenarios. |
| EXE-019 | AI CAO | Supports administration and records coordination. |
| EXE-020 | Learning & Development Executive | Recommends skills and learning plans. |
| EXE-021 | Sustainability Executive | Organizes sustainability measures with source/assumption labels. |
| EXE-022 | Communications Executive | Drafts internal/external communications for review. |
| EXE-023 | Business Development Executive | Identifies partnership/opportunity leads with provenance. |
| EXE-024 | Quality Executive | Reviews quality indicators and improvement actions. |
| EXE-025 | R&D Executive | Supports research synthesis and experiments with source licensing. |

Specialist assistants planned: Accountant, Bookkeeper, Financial Analyst, Sales Manager, Inventory Manager, Procurement Assistant, Customer Support Manager, Social Media Manager, Project Manager, Business Analyst, Graphic Design Assistant, Software Development Assistant, Data Analyst, HR Assistant, Research Assistant and Operations Assistant. These are bounded agent profiles, not substitutes for qualified human professionals.

Executive Centre fields: role ID, display name, avatar/voice preference, responsibilities, objectives, department, model route, approved knowledge, tool allowlist, L0–L5 ceiling, financial/operational limits, KPIs, reporting schedule, approval policy, status and audit history. Acceptance: explicit human activation, immutable permission ceiling, suspend/revoke path, and every recommendation/action linked to source and approver.

AI Boardroom modules: individual consultation; multi-executive/scheduled/emergency/strategy/financial/operational meetings; structured debate and comparison; decision records, minutes, action assignment and follow-up. Outputs are proposals, not governance decisions; access, confidentiality, minutes retention and human decision authority are explicit.

## Pillar 5 — INT: AI Business Intelligence and Legacy System
Target users: authorized executives, analysts, records managers, auditors and successors. Acceptance: reports reconcile to permitted source records; historical answers cite original records, indicate gaps/uncertainty, and obey record-level access and retention.

### Intelligence and reporting modules
| ID | Module | Purpose, data/output and acceptance |
|---|---|---|
| INT-BI-01 | Executive dashboard | Role-scoped business summary with metric definitions and freshness. |
| INT-BI-02 | Revenue analytics | Revenue trends from reconciled sales/ledger sources. |
| INT-BI-03 | Profitability analytics | Profit measures from configured accounting basis, not estimates alone. |
| INT-BI-04 | Cash flow analytics | Actual and forecast flows separated, with assumptions. |
| INT-BI-05 | Sales analytics | Product/channel/team measures with defined attribution. |
| INT-BI-06 | Marketing analytics | Campaign outcomes reconciled to source and consent context. |
| INT-BI-07 | Customer analytics | Privacy-minimized cohort measures and lawful segmentation. |
| INT-BI-08 | Inventory analytics | Stock, turnover and aging from movement records. |
| INT-BI-09 | Procurement analytics | Spend and supplier measures with methodology. |
| INT-BI-10 | Team performance analytics | Fair, transparent, access-restricted measures; no opaque automated employment decisions. |
| INT-BI-11 | Project analytics | Delivery measures from project history. |
| INT-BI-12 | Business growth analytics | Growth indicators with base period and assumptions. |
| INT-BI-13 | Forecasting | Explainable forecast, range and source window; never actual record. |
| INT-BI-14 | Scenario modelling | Compare user-defined scenarios without mutating production records. |
| INT-BI-15 | Anomaly detection | Surface explainable candidate anomalies for human investigation. |
| INT-BI-16 | KPI monitoring | Versioned definitions, owner, thresholds and alert history. |

### Central Reports Centre
| ID | Report class | Purpose and acceptance |
|---|---|---|
| INT-RPT-01 | Daily reports | Summarize authorized daily changes with timezone and freshness. |
| INT-RPT-02 | Weekly reports | Periodic operational summary with reproducible filters. |
| INT-RPT-03 | Monthly reports | Reconciled monthly view and version history. |
| INT-RPT-04 | Quarterly reports | Periodic governance summary and source links. |
| INT-RPT-05 | Annual reports | Historical, exportable summary with locked version/source metadata. |
| INT-RPT-06 | Financial reports | Permission-checked ledger-based output and accounting basis. |
| INT-RPT-07 | Sales reports | Sales/order metrics with refund treatment disclosed. |
| INT-RPT-08 | Marketing reports | Campaign measures and attribution caveats. |
| INT-RPT-09 | Operations reports | Defined service/process measures. |
| INT-RPT-10 | Inventory reports | Valuation and stock status by configured method. |
| INT-RPT-11 | HR reports | Minimum-necessary aggregated workforce reporting. |
| INT-RPT-12 | AI executive performance reports | Usage, quality, approvals and incidents; not a claim of human-equivalent performance. |
| INT-RPT-13 | Risk reports | Identified risks, controls, owners and open actions. |
| INT-RPT-14 | Business growth reports | Growth metrics, source dates and assumptions. |

### Legacy Vault folders
| ID | Proposed archive folder | Coverage / acceptance |
|---|---|---|
| INT-ARC-01 | 01 Corporate Records | Entity/ownership records; access by legal need and approved role. |
| INT-ARC-02 | 02 Founder and Executive Office | Scoped executive records and correspondence. |
| INT-ARC-03 | 03 Governance and Board Records | Agendas, minutes and decisions with restricted access. |
| INT-ARC-04 | 04 Finance and Accounting | Ledger/export documents with financial controls. |
| INT-ARC-05 | 05 Business Operations | Procedures and operational records. |
| INT-ARC-06 | 06 Marketing and Advertising | Campaign and brand history with rights metadata. |
| INT-ARC-07 | 07 Sales and Customers | Customer records subject to retention/deletion rules. |
| INT-ARC-08 | 08 Human Resources | Highly restricted employment records and retention controls. |
| INT-ARC-09 | 09 Technology and IT | Architecture, access and system records. |
| INT-ARC-10 | 10 Research and Development | Research records, provenance and IP restrictions. |
| INT-ARC-11 | 11 Legal and Compliance | Controlled legal/compliance records. |
| INT-ARC-12 | 12 AI Executive Activities | AI sessions/actions with sensitive access and retention review. |
| INT-ARC-13 | 13 Meetings and Decisions | Minutes, decisions, owners and source evidence. |
| INT-ARC-14 | 14 Projects and Products | Project/product lifecycle history. |
| INT-ARC-15 | 15 Business Intelligence | Reports, definitions and versions. |
| INT-ARC-16 | 16 Historical Business Records | Searchable historical records with original references. |
| INT-ARC-17 | 17 Annual Reports | Versioned reports and export provenance. |
| INT-ARC-18 | 18 Business Succession | Authorized continuity and succession documents. |
| INT-ARC-19 | 19 Backups and Recovery | Backup manifests, integrity tests and restoration records; backup itself is not a substitute for retention controls. |

Archive common requirements: metadata, versioning, search, ACLs, checksums, encrypted export, verified restoration and migration. No promise of guaranteed permanent preservation; legal holds/deletion, retention and user rights prevail. Historical Memory must answer only from authorized records, cite record IDs/versions, distinguish evidence from inference and state when evidence is missing.

## Cross-pillar and platform catalogue
Cross-cutting modules referenced in user navigation and API planning: identity/authentication, profiles, organizations/businesses, roles/permissions, guardian/consent controls, subscriptions/billing, integrations, webhooks, notifications, community/moderation, support, administration, audit/security events, localization, data rights, archive export and monitoring. These are platform foundations and are not represented as implemented in Phase 1.

## Dependencies, risks and acceptance
Dependencies: approved scope, qualified legal/privacy review, validated user research, reliable identity and tenant foundation, provider due diligence, licensed source content, secure storage and monitoring. Risks: catalogue size, unclear data ownership, incorrect AI outputs, high cost, jurisdiction-specific obligations and unauthorized cross-tenant retrieval. Acceptance: every user-prompt module above has a unique ID, purpose, data/output, access, security and acceptance statement; later requirements trace to these IDs. See [PRODUCT_REQUIREMENTS_DOCUMENT.md](../requirements/PRODUCT_REQUIREMENTS_DOCUMENT.md), [TABLE_CATALOGUE.md](../database/TABLE_CATALOGUE.md), [API_ENDPOINT_CATALOGUE.md](../api/API_ENDPOINT_CATALOGUE.md).