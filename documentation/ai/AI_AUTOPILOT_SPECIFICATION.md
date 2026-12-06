# AI Autopilot and Business Automation Specification

**Purpose:** Plan browser-independent supervised workflow operations. No autopilot is implemented. Full Autopilot is not an unrestricted authority grant.

## Operating modes
- **Active:** business operating with normal human supervision and configured workflows.
- **School:** restrict user/agent activity to approved school hours/content; route business actions for later review.
- **Boarding School:** limited contact window and strict emergency escalation; details require user research and safeguarding review.
- **Sleep:** pause noncritical notifications/actions; retain emergency monitoring only where configured and lawful.
- **Away:** delegate only explicitly scoped tasks with expiration and escalation.
- **Vacation:** reduced contact; no expanded agent permissions; authorized human backup is named.
- **Team-Managed:** human team has operating control under role/approval matrix; AI remains bounded.
- **Full Autopilot:** highest configured automation within explicit workflow, action, spend, schedule and duration ceilings; never overrides prohibited actions or human approvals.
- **Emergency:** freeze high-risk actions, revoke/hold queues, alert contacts and preserve evidence; recovery requires authorized human review.

## Configuration
Mode/schedule/time zone; authorized users and agents; workflow allowlist; spending/action caps; approval matrix; escalation contacts; notification channels; pause/shutdown; expiry; exception policy; maximum runtime and budget. Changes are versioned, step-up authenticated for high-impact rules, approved by designated human and audited.

## Workflow
Business event → Policy lookup → Permission verification → Approval check → Execution → Verification → Record update → Audit → Notification. Re-check policy immediately before side effect. Approval binds to exact action, parameters, amount, tenant and expiry. Any changed payload requires new approval.

## Future runtime
Celery workers + Redis, durable schedules, outbox/inbox pattern, idempotency keys, bounded exponential retry with jitter, dead-letter queue, replay protection, cancellation, circuit breakers, job leases, worker health and alerting. Browser closure must not interrupt server-side schedule. Redis is not sole durable system of record.

## Failure, escalation and emergency stop
Ambiguous external side effect, timeout after submission, verification mismatch, expired/revoked permission, exceeded cap or provider outage → stop/reconcile before retry; never duplicate a payment/order. Shutdown blocks new work and cancels where safe; already-sent external side effects require reconciliation and incident workflow.

## Dependencies and risks
Requires workers/queues, policy engine, stable business events, approvals, provider idempotency semantics, monitoring and incident ownership. Risks: duplicate transactions, race conditions, unattended stale policy, timezone/schedule errors and malicious triggers.

## Acceptance criteria
Test with closed browser; duplicate/reordered events; worker crash; timeout ambiguity; approval expiry; membership revocation; emergency shutdown and restored backup. No action exceeds authority or acts without audit. Related [TESTING_STRATEGY.md](../testing/TESTING_STRATEGY.md), [AI_EXECUTIVE_SPECIFICATION.md](AI_EXECUTIVE_SPECIFICATION.md).