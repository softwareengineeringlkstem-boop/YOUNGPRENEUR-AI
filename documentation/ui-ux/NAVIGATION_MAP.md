# Navigation Map and Page Catalogue

**Purpose:** Canonical page inventory for public, authenticated and administrative navigation. All pages are planned; no navigation is implemented in Phase 1.

## Public pages
- Home; About; How It Works; Features; Academy; Incubator; AI Executives; Pricing; Students; Schools; Businesses; Resources; FAQ; Contact; Login; Register; Legal pages (Terms, Privacy, Cookies, Acceptable Use, AI, Safeguarding as reviewed).

## Authenticated pages
- Dashboard; Profile; Academy; Incubator; Businesses; Business Operations; Finance; Inventory; Sales; CRM; Procurement; Marketing; HR; Projects; AI Mentor; AI Executives; AI Boardroom; Autopilot; Intelligence; Reports; Legacy Vault; Integrations; Notifications; Community; Billing; Support; Settings.

## Administration pages
- Admin Dashboard; User Management; Business Management; Roles and Permissions; AI Providers; AI Usage; Courses; Moderation; Integrations; Support; Security; Audit Logs; System Configuration; Platform Analytics; Backups; Releases.

## Proposed IA hierarchy
Public header: logo/tagline → product overview/pillars → audience/resource/pricing links → language/theme → sign-in/register. Auth shell: tenant/business switcher → global search → notifications → profile; sidebar sections for Home, Learn (Academy), Build (Incubator), Operate (Business OS), Lead (Executives/Boardroom/Autopilot), Understand & Preserve (Intelligence/Reports/Legacy), Organization, Integrations, Billing/Support/Settings. Admin area separate with elevated-access notice.

## Access and responsive behavior
Navigation visibility reflects current grant for usability; API remains authoritative. Show active tenant/business and role context. Desktop sidebar collapses; tablet uses compact rail/drawer; mobile uses accessible drawer/bottom-level navigation with no hidden critical action. Deep links re-check access. Preserve context after login only if safe.

## Dependencies, risks and acceptance
Requires information architecture testing, module naming, permission model, responsive design and language strategy. Large sitemap risks overload; progressive disclosure and search. Acceptance: every page maps to user goal, permission, empty/loading/error state, owner and module ID; unauthorized routes deny safely.

## Related documents
[PAGE_SPECIFICATIONS.md](PAGE_SPECIFICATIONS.md), [RESPONSIVE_DESIGN.md](RESPONSIVE_DESIGN.md), [USER_JOURNEYS.md](../requirements/USER_JOURNEYS.md).