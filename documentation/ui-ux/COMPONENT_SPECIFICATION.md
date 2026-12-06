# UI Component Specification

**Purpose:** Set behavior and visual consistency for the planned component library. No production components are implemented.

## Foundations
Use design tokens for color, spacing, radius, elevation, typography and motion; semantic HTML first; focus-visible ring (cyan on dark; dark purple/contrasting outline on light); reduced-motion support; responsive breakpoints based on content. Pillar accent is an identifier, not a background theme.

## Component standards
| Component | Required behavior |
|---|---|
| Buttons | Primary/secondary/tertiary/destructive; clear action label; disabled/busy state; keyboard focus; avoid deceptive “working” controls. |
| Cards | Consistent spacing, heading, optional status and clear click affordance only when interactive. |
| Tables | Semantic headers, sortable state, keyboard support, responsive horizontal or alternate layout, empty/error/loading states. |
| Forms/inputs | Visible labels, help text, required/invalid state, inline errors, autocomplete/input modes; never rely on placeholder alone. |
| Dropdowns | Native controls preferred; accessible name, keyboard navigation, selected state and escape handling. |
| Modals/drawers | Focus trap/return, Escape/close, accessible title, confirmation for destructive actions; avoid nested dialogs. |
| Tabs | Correct ARIA and keyboard behavior; preserve location/state where appropriate. |
| Tooltips | Nonessential supplemental text; keyboard/touch access and no critical-only content. |
| Navigation/sidebar | Current location indication, collapsed/mobile behavior, tenant context and accessible names. |
| Breadcrumbs | Ordered hierarchy with current page announced. |
| Notifications | Priority, dismiss/action, accessible live region without excessive announcements. |
| Avatars | Fallback initials/icon, alt handling, no misleading identity. |
| Charts | Text/table equivalent, labeled axes, no color-only distinction, source/period. |
| Progress/badges/status | Defined semantics, text labels and accessible contrast. |
| File uploader | Accepted types/size/scan status, progress, retry/cancel, privacy notice. |
| Search | Scope/filter, accessible label, clear, result count and safe empty/error state. |
| Empty/loading/error | Explain state and safe next step; skeletons announced appropriately; no fake data. |
| Approval panel | Exact action/amount/tenant, evidence, requester, expiry and approve/reject controls; meaningful audit feedback. |

## Risks and acceptance
Custom controls increase accessibility/security risk. Acceptance: component demos pass keyboard, screen reader, contrast, responsive and error-state review; all actions connect to real behavior before being presented as active. Related [ACCESSIBILITY.md](ACCESSIBILITY.md), [PAGE_SPECIFICATIONS.md](PAGE_SPECIFICATIONS.md).