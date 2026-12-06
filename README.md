# YOUNGPRENEUR AI

**DREAM. BUILD. AUTOMATE. GROW.**  
Product owner: Lion King STEM Limited  
Target geography: Kenya → Africa → Worldwide.

## Repository status
This repository currently contains the Phase 1 product and architecture planning baseline. It is not a running application. No authentication, business records, AI provider, payment integration, production infrastructure, UI prototype or tests are implemented. Do not treat any planned feature as available.

## Phase 1 documentation
- Product vision, overview, scope, users and all five pillars: [documentation/product](documentation/product/PRODUCT_VISION.md)
- Product requirements, functional/nonfunctional requirements, journeys and roles: [documentation/requirements](documentation/requirements/PRODUCT_REQUIREMENTS_DOCUMENT.md)
- System, technology, frontend/backend, multi-tenant and deployment architecture: [documentation/architecture](documentation/architecture/SYSTEM_ARCHITECTURE.md)
- Brand, color, typography, components, navigation, pages and accessibility: [documentation/ui-ux](documentation/ui-ux/BRAND_GUIDELINES.md)
- PostgreSQL conceptual design, entity relationships, catalogue, tenant isolation and retention: [documentation/database](documentation/database/DATABASE_ARCHITECTURE.md)
- Versioned API conventions/catalogue/errors/webhooks: [documentation/api](documentation/api/API_ARCHITECTURE.md)
- AI gateway, orchestrator, agents, RAG, executives, boardroom, autopilot and evaluation: [documentation/ai](documentation/ai/AI_SYSTEM_ARCHITECTURE.md)
- Security, threat and incident planning: [documentation/security](documentation/security/SECURITY_ARCHITECTURE.md)
- Privacy, child safeguarding, data rights and cross-border planning: [documentation/privacy](documentation/privacy/PRIVACY_AND_DATA_GOVERNANCE.md)
- Integrations, tests, deployment, costs and roadmap: see corresponding directories beneath `documentation/`.
- Phase 1 status and Phase 2 ordered handover: [PHASE_1_COMPLETION_REPORT.md](documentation/roadmap/PHASE_1_COMPLETION_REPORT.md), [PHASE_2_HANDOVER.md](documentation/roadmap/PHASE_2_HANDOVER.md).

## Required stack
Frontend: HTML5, CSS3, vanilla JavaScript and Vite. Each HTML page keeps its structure, styles and page script together; shared utilities/assets may be separate. Backend: Python Flask with application factory, Blueprints, SQLAlchemy, migrations, Pydantic, REST and OpenAPI. Primary database: PostgreSQL. AI providers are accessed through a backend-only provider-independent gateway.

## Phase 2
Follow [the Phase 2 handover](documentation/roadmap/PHASE_2_HANDOVER.md) before adding code or dependencies. Provider pricing/availability, legal applicability, hosting regions and versions must be verified before commitment. Never put real credentials in the repository; use a secret manager in deployed environments and local ignored environment files only for development.

## Security and legal note
Documentation is planning, not legal advice, compliance certification, security assurance or a guarantee of permanent record preservation. Qualified Kenyan privacy/legal and child-safeguarding review is required before relevant processing or public launch. Consult the risk register and applicable policies as they are approved.