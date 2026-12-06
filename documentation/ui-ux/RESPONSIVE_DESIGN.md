# Responsive Design Specification

**Purpose:** Define experience across desktop, tablet and mobile browsers. No breakpoints have been implemented.

## Layout goals
Desktop supports dense work surfaces and collapsible sidebar; tablet prioritizes task/summary panels and compact navigation; mobile supports core read/create/review flows with touch-sized controls and accessible navigation. Avoid desktop-only functions for safety-critical review/approval unless deliberate risk analysis supports it.

## Behavior
Use content-driven CSS breakpoints; fluid grids; reflow at 320 CSS px where feasible; avoid horizontal page scrolling except intentional data tables with accessible alternative; preserve visible tenant context; prioritize key tasks; dialog/drawer fits viewport and keyboard. Charts have text equivalents. Touch target size and spacing meet selected accessibility target.

## Performance and connectivity
Optimize fonts/images, lazy-load noncritical assets, provide useful timeout/offline feedback, preserve safe drafts without sensitive browser persistence. Low-bandwidth and intermittent connectivity need research; never queue financial/AI actions locally for later automatic submission without explicit reauthorization.

## Dependencies, risks and acceptance
Browser/device matrix, user research and API latency. Acceptance: evaluate desktop, tablet and representative mobile sizes, 200% zoom, keyboard, portrait/landscape, slow network, and no loss of critical information. Related [ACCESSIBILITY.md](ACCESSIBILITY.md), [PAGE_SPECIFICATIONS.md](PAGE_SPECIFICATIONS.md).