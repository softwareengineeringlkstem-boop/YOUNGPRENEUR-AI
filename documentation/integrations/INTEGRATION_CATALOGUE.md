# Integration Catalogue

**Purpose:** Planned external integration inventory. No integrations are active. For every candidate, verify current availability, prices, terms, security, region, licensing and legal basis before selection. Credentials are environment-specific and stored server-side.

## Due diligence fields for every integration
Purpose; vendor/product/API/version; required credentials/scopes; pricing source/date; country availability; data exchanged/classification; consent/legal basis; DPA/subprocessors/region/retention; security and webhook model; failure/idempotency/reconciliation; monitoring; alternatives; owner; approval date and reassessment trigger.

## AI providers
OpenAI (initial priority 1), xAI/Grok (priority 2), future Gemini, Anthropic, local models. Need server API key, least-privilege project, rate/cost limit, DPA/retention/data-region review, safety/age terms and adapter contract. See [AI_PROVIDER_INTEGRATIONS.md](AI_PROVIDER_INTEGRATIONS.md).

## Voice and avatars
ElevenLabs, LiveKit, HeyGen, D-ID and other verified services; assess voice/face rights, biometric implications, age policy, region, recording and deletion. No provider assumed available in Kenya or free.

## Payments
Safaricom M-Pesa Daraja, Pesapal, Flutterwave, Stripe where supported, PayPal where supported. Verify merchant eligibility, country/currency, settlement, fees, sandbox, charge/refund/dispute and signed-webhook semantics. See [PAYMENT_INTEGRATIONS.md](PAYMENT_INTEGRATIONS.md).

## Communications
Resend, SendGrid, Amazon SES; Africa's Talking, Twilio; WhatsApp Business Platform. Verify consent, deliverability, sender registration, template policy, country pricing/coverage, opt-out and data processor terms.

## Storage/infrastructure
Cloudflare R2, S3-compatible storage, Cloudflare, Redis. Verify region, egress/request cost, encryption, durability claims, lifecycle/versioning, backup, access and data-transfer terms. See [STORAGE_AND_INFRASTRUCTURE.md](STORAGE_AND_INFRASTRUCTURE.md).

## Research/data/maps
KNBS, World Bank, official government sources, licensed web search providers, Google Maps Platform. Validate license, API quotas, provenance, update cadence, attribution and personal-data restrictions. Public availability does not imply unrestricted reuse.

## Monitoring/security
Sentry, OpenTelemetry, GitHub Dependabot, Semgrep, Bandit, Ruff, pip-audit, npm audit, Trivy, OWASP ZAP. Configure data scrubbing, token/PII exclusion, access, retention, versioning and triage ownership. A scanner result is not proof of security.

## Acceptance criteria and risks
No production integration until owner, due diligence, secret/webhook controls, fallback/reconciliation, cost and privacy approval are documented and tested. Risks include vendor lock-in, regional restrictions, changing fees and silent data transfers. Related [CROSS_BORDER_DATA_REQUIREMENTS.md](../privacy/CROSS_BORDER_DATA_REQUIREMENTS.md).