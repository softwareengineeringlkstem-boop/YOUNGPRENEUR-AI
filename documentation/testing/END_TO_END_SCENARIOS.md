# End-to-End Acceptance Scenarios

**Purpose:** Define future end-to-end gates; these scenarios have not been executed.

1. **E2E-01 Create business:** user creates business with jurisdiction/currency; membership and audit persist; unverified fields remain marked.
2. **E2E-02 Tenant boundary:** user A cannot access B via direct IDs, search, counts, exports, AI retrieval, files, caches, reports, notifications or worker jobs.
3. **E2E-03 Restricted finance:** employee without grant cannot view finance APIs, summaries, exports or AI-generated inference.
4. **E2E-04 Age/safeguarding:** eligible student follows age-appropriate consent/guardian flow; unauthorized adult access and unsafe content are denied/escalated.
5. **E2E-05 Authorized Mentor RAG:** allowed course source is cited; forbidden tenant source is absent; missing evidence is disclosed.
6. **E2E-06 Duplicate payment webhook:** valid signed event processed once; replay/altered signature denied; ledger remains consistent.
7. **E2E-07 AI permission boundary:** agent cannot self-elevate, call non-allowlisted tools, transfer money or bypass approval.
8. **E2E-08 Purchase approval:** request above configured limit remains pending; exact action approved by authorized separate approver before execution.
9. **E2E-09 Browser-independent Autopilot:** scheduled workflow runs after browser closes, respects pause/revocation and records audit/notification.
10. **E2E-10 Job retry safety:** worker failure and duplicate delivery do not duplicate side effects; exhausted job enters monitored dead-letter state.
11. **E2E-11 Historical answer:** AI answer references accessible original record versions and states uncertainty/missing evidence.
12. **E2E-12 Verified archive restore:** encrypted export manifest/checksums verify and controlled restore preserves ACL/versions while applying deletion tombstones.

## Test evidence
Record environment, build, setup, expected/observed results, artifacts, defect IDs and reviewer. Any unrun item remains not verified. Related [ACCEPTANCE_CRITERIA.md](../requirements/ACCEPTANCE_CRITERIA.md), [TESTING_STRATEGY.md](TESTING_STRATEGY.md).