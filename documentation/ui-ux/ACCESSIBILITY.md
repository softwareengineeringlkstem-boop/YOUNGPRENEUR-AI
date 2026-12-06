# Accessibility Requirements

**Purpose:** Set inclusive design and verification standards. Target WCAG 2.2 AA subject to expert validation; no accessibility audit has been performed.

## Requirements
Semantic landmarks/headings/forms; keyboard-only operation and visible focus; screen-reader names/status/error announcements; contrast for text, controls and focus; no color-only meaning; reflow/zoom; captions/transcripts for media; accessible charts/tables; reduced motion; predictable focus in dialogs; adequate touch target; accessible authentication and timeout extension; plain language and English/Kiswahili localization readiness.

## Testing
Automated scans supplement—not replace—manual keyboard and screen-reader testing. Include NVDA/VoiceOver or agreed screen readers, browser zoom, dark/light themes, high contrast, mobile viewport, reduced motion and disabled JavaScript where practical. Involve people with disabilities; remediate critical barriers before release.

## Risks and acceptance
Custom widgets and multilingual generated content may create barriers. Acceptance: WCAG 2.2 AA review for core journeys, documented exceptions/remediation owner, and no critical keyboard/contrast/form labeling defect at launch.

## Related documents
[COLOR_SYSTEM.md](COLOR_SYSTEM.md), [COMPONENT_SPECIFICATION.md](COMPONENT_SPECIFICATION.md), [TESTING_STRATEGY.md](../testing/TESTING_STRATEGY.md).