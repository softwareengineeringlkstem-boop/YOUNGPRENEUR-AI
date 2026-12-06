# Phase 6 to Phase 7 Handover

Phase 7 should build the AI Entrepreneurship Academy on top of the Phase 6 gateway, Mentor, conversations, usage and knowledge foundations.

Reuse the provider-independent gateway and do not call external providers from Academy routes or frontend code. Learning course models, enrollments, assessments and certificates remain outside Phase 6.

Before Phase 7:
- Add a licensed course corpus and verified knowledge sources.
- Decide PostgreSQL/pgvector or full-text retrieval.
- Test live providers under real credentials.
- Implement SSE if deployment supports it.
- Add usage limit enforcement and authenticated provider configuration.
