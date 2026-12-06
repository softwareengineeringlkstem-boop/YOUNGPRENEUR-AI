# Infrastructure Cost Plan

**Purpose:** Establish cost categories and scenarios without inventing current prices. This is a planning worksheet, not a quotation or approved budget.

## Cost categories
1. Free development tools: Git, local editors and open-source components (license/support review still needed).
2. Paid hosting: Vercel, Render/API/workers, managed PostgreSQL, Redis, object storage, CDN/Cloudflare.
3. AI APIs: model input/output, embeddings, evaluations, moderation/voice where applicable.
4. Email/SMS/WhatsApp: per-message, sender verification and country-specific fees.
5. Voice/avatar services: usage, seats, media storage and live streaming.
6. Payment fees: transaction, settlement, FX, refunds/disputes and taxes.
7. Security/monitoring: Sentry, telemetry, scanning, penetration testing, backups.
8. Domain/DNS/TLS; legal/privacy counsel, ODPC/DPIA assessment, contracts; maintenance/support and staff time.

## Scenarios (no numerical quotes)
| Scenario | Architecture posture | Cost drivers to obtain quotes for |
|---|---|---|
| Low-cost development | Local services; small isolated staging; no paid AI or live payments; minimal test storage. | Domain, small hosting tiers if needed, database/backup baseline, development time. |
| Moderate growth | Staging + production; managed PostgreSQL, Redis/workers, object store, monitoring; limited metered AI and verified communications. | Concurrent users, DB storage/HA, worker hours, egress, AI tokens, support, security testing. |
| Production scale | Redundancy, dedicated capacity, stronger monitoring/support, multiple regions only after legal review, larger evaluation/AI workload. | Availability commitments, data residency, backup retention, traffic/egress, AI/voice, security/legal staffing. |

## Cost control plan
Obtain dated vendor quotes/pricing pages and contract estimates; model baseline/peak use; budget per tenant/provider; rate/token limits; usage alerts and hard stops; cache only safe data; evaluate smaller models; measure useful outcome cost; control storage retention/egress; require approval for spend increases. Payment-provider fees and AI prices vary and must be rechecked.

## Dependencies, risks and acceptance
Need workload assumptions, user volumes, retention, support/SLO and selected regions/providers. Risks: hidden egress, FX/tax, AI abuse, SMS costs and minimum commitments. Acceptance: dated price sources/quotes, low/moderate/scale estimates, owner and contingency before procurement. No services should be purchased solely for Phase 1.

## Related documents
[AI_USAGE_AND_COST_CONTROL.md](AI_USAGE_AND_COST_CONTROL.md), [INTEGRATION_CATALOGUE.md](../integrations/INTEGRATION_CATALOGUE.md).