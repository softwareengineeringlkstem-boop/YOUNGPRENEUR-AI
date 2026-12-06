# Typography Specification

**Purpose:** Establish hierarchy and readable type behavior. Typeface use is subject to license and verified asset availability.

## Typeface roles
- **Poppins:** brand display and selected headings.
- **Inter:** general UI/body text.
- **Roboto Mono:** numerical, financial and technical information.

## System rules
Use responsive type scale with readable body size, line height around 1.45–1.6 for prose, limited line length, clear heading hierarchy, sentence-case labels, consistent numeral alignment in financial tables and tabular digits where supported. Never rely on weight/color alone for meaning. Respect browser zoom and user text scaling; provide robust system fallbacks until licensed font files are approved.

## Data and localization
Use locale-aware formatting for date, decimal separators, currency and language; keep underlying values canonical. Wrap/clip responsibly in narrow layouts; do not truncate critical error, consent or financial information.

## Risks and acceptance
Webfont loading can affect performance and font use rights. Acceptance: readable at mobile/desktop and 200% zoom, no layout loss, contrast verified, fallback tested. Related [BRAND_GUIDELINES.md](BRAND_GUIDELINES.md), [RESPONSIVE_DESIGN.md](RESPONSIVE_DESIGN.md).