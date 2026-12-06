# Frontend Architecture

**Purpose:** Plan a responsive, accessible, Vite-built web frontend using only HTML, CSS and vanilla JavaScript. **Status:** No frontend or prototype is implemented in Phase 1.

## Page convention
Every HTML page contains its semantic page structure, page CSS in `<style>`, and page behavior in `<script type="module">`. Shared utilities (API client, theme, validation helpers), icons, images and fonts may be separate. Avoid a mandatory per-page CSS/JS split and avoid SPA frameworks prohibited by the stack.

## Suggested structure
`frontend/index.html`; `frontend/pages/` for pages when added; `frontend/prototypes/`; `frontend/shared/` for JS utilities; `frontend/assets/{images,icons,fonts,avatars,logos}/`; `vite.config.js` and `package.json`. Create only folders needed by actual pages/assets; do not fill placeholders with fake functionality.

## Responsibilities
- Semantic, progressive HTML; keyboard-operable controls and accessible names.
- CSS custom properties for the documented theme and component tokens.
- Page modules call a shared API client; no secrets, business authorization or trust decisions in the browser.
- Theme preference: dark default, light, system; persist only non-sensitive preference.
- Explicit loading/empty/error/offline/permission-denied states.
- Responsive navigation, user context and tenant indicator.
- Secure rendering: treat server/model text as untrusted; escape/sanitize before insertion; no unsafe HTML by default.

## API client and session
Use a same-origin API proxy or explicitly configured trusted API origin; CORS allowlist is narrow. Choose cookie/session or token model in Phase 2 with CSRF/XSS threat review. Never store provider credentials or sensitive auth tokens in local storage. Handle 401/403/429/timeouts and request IDs consistently.

## Dependencies and risks
Requires API contracts, design tokens, authentication/session decision, accessibility and privacy reviews. Risks include cross-origin misconfiguration, XSS, inaccessible dialogs, over-fetching sensitive data and inconsistent page styles.

## Acceptance criteria
Every page keeps inline page structure/style/logic; shared utilities remain framework-free; keyboard/screen-reader/contrast checks pass; no frontend authorization is treated as authoritative; responsive layouts work on agreed browser matrix.

## Related documents
[BRAND_GUIDELINES.md](../ui-ux/BRAND_GUIDELINES.md), [PAGE_SPECIFICATIONS.md](../ui-ux/PAGE_SPECIFICATIONS.md), [ACCESSIBILITY.md](../ui-ux/ACCESSIBILITY.md), [API_CONVENTIONS.md](../api/API_CONVENTIONS.md).