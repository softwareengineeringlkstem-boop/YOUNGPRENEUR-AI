# Color System

**Purpose:** Define semantic tokens for dark/light/system themes. Colors below are owner-specified, pending contrast verification on actual components. Do not use low-contrast cyan text on white.

## Core palette
| Token | Hex | Intended use |
|---|---|---|
| Royal Midnight | `#100B24` | Dark main background |
| Deep Royal Purple | `#1B1238` | Sidebar, panels, inputs |
| Electric Royal Purple | `#7040D8` | Primary actions |
| AI Electric Cyan | `#00D9FF` | Dark theme focus/accent; use carefully on light surfaces |
| Innovation White | `#F6F3FF` | Dark text / light background |
| Soft Lavender | `#BEB5D8` | Dark secondary text |
| Midnight Panel | `#21183B` | Dark cards |
| Purple Hover | `#895FF0` | Primary hover |
| Deep Violet | `#36215E` | Elevated dark panels |
| Pale Lavender | `#EAE4F8` | Light elevated surface |
| Dark Ink | `#171323` | Light main text |
| Muted Grey | `#858096` | Muted text; verify contrast |
| Border Grey | `#DDD7EA` | Light borders |

## Functional and pillar accents
Success `#22C55E`; warning `#F59E0B`; danger `#EF4444`; information `#3B82F6`; neutral `#94A3B8`. Academy `#A78BFA`; Incubator `#00D9FF`; Operations `#22C55E`; AI Executives `#F59E0B`; Legacy/Intelligence `#60A5FA`. Accents must supplement text/icon labels, never be sole status cue.

## Theme surface mapping
Dark: background `#100B24`, sidebar/panels `#1B1238`, cards `#21183B`, elevated `#36215E`, text `#F6F3FF`, secondary `#BEB5D8`, muted `#858096`, primary `#7040D8`, focus `#00D9FF`. Light: background `#F6F3FF`, sidebar/cards/panels `#FFFFFF`, elevated `#EAE4F8`, text `#171323`, secondary `#625A73`, muted `#858096`, borders `#DDD7EA`.

## Acceptance and risks
Test text, icons, focus, disabled/hover states and charts for WCAG 2.2 AA contrast; themes default to dark, support light and system detection. Avoid color-only information. Related [ACCESSIBILITY.md](ACCESSIBILITY.md), [COMPONENT_SPECIFICATION.md](COMPONENT_SPECIFICATION.md).