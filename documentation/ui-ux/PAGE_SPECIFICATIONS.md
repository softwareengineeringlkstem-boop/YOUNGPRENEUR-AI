# Page Specifications

**Purpose:** Define key page purpose, content, interactions, data and states. These specifications are planning artifacts; no prototype or functional interface is included in Phase 1.

## Public key pages
- **Home:** identify product/tagline, five pillars, target audiences, transparent AI/privacy positioning and accessible calls to explore/register. No unsupported customer metrics/testimonials.
- **About/How It Works:** vision, staged journeys and planned-vs-live disclosure.
- **Features/Pillar pages:** explain module groups with availability status and limitations.
- **Pricing:** only published after business model/provider cost decisions; no invented price or fake checkout.
- **Students/Schools/Businesses:** audience-specific value, eligibility and safeguarding/privacy explanations.
- **Login/Register:** accessible form, errors, terms/consent version, age eligibility route, secure recovery; buttons only if connected to tested flow.

## Authenticated core pages
- **Dashboard:** active business context, permitted priorities, verified data freshness; empty state for no records. No fabricated live KPIs.
- **Academy:** learning path, lessons, assessment progress, accessibility and institution context.
- **Incubator:** ideas, research evidence/assumptions, experiments and plan versions.
- **Business Operations:** domain overview, task/action status, module navigation and permission-aware summaries.
- **Finance:** ledger/report status, period and currency, approval queue; strict roles and no hidden execution.
- **AI Mentor:** session context, source citations, limitations, feedback/report controls and privacy notice.
- **AI Executives/Boardroom:** selected profiles, explicit AI status, permissions, meeting records and pending approvals.
- **Autopilot:** mode, schedule, allowed scope/limits, active jobs, emergency pause and audit; no ambiguous “on” state.
- **Intelligence/Reports:** metric definition, period, freshness, source and export access.
- **Legacy Vault:** folder taxonomy, search, ACL, version/checksum, retention and restore/export status.

## Administration pages
Elevated roles, purpose, risk and audit visibility; separate platform/tenant admin; just-in-time support access; confirmation for destructive changes; no credential display. AI provider screen stores secret references, never reveals secret values.

## Shared page states
Loading (accessible); empty with safe next step; validation/error with recovery; no permission; offline/timeout; stale data; demo state labeled; success with record/action ID; approval required; suspended integration. Never show a button that falsely implies an operation succeeded.

## Dependencies, risks and acceptance
Needs finalized API, roles, data sensitivity, user research and design tokens. Acceptance: every page has permission/data/interaction/state spec, responsive behavior, accessibility checklist and distinction between static prototype and live capability. Related [NAVIGATION_MAP.md](NAVIGATION_MAP.md), [COMPONENT_SPECIFICATION.md](COMPONENT_SPECIFICATION.md).