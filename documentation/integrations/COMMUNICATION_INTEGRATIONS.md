# Communication Integration Plan

**Purpose:** Plan email, SMS and WhatsApp service options. No communication provider is connected.

## Candidates and checks
- **Resend / SendGrid / Amazon SES:** transactional and permitted marketing email; compare region, sender verification, deliverability, pricing, suppression lists, DPA, webhook signatures and bounce handling.
- **Africa's Talking / Twilio:** SMS and possible voice; verify country coverage, sender registration, per-country pricing, delivery receipts, opt-out, sensitive data policy and support.
- **WhatsApp Business Platform:** approved business messaging; verify eligibility, template approval, opt-in, country availability, current conversation pricing, number ownership and policy.

## Common controls
Separate transactional and marketing purposes; store minimal consent/source/time; honor unsubscribe and suppression; apply frequency caps and quiet hours by jurisdiction; protect contact lists; use approved templates and sender identity; rate/cost limit; verify callback/webhook signatures; retry idempotently; keep delivery status. Do not message children or use targeted marketing without qualified review and appropriate consent.

## Acceptance criteria and risks
Provider selected only after current pricing, legal, country, DPA, retention and security review. Tests cover duplicate delivery event, opt-out, bounce/failure and tenant isolation. Risks: spam complaints, regulatory restrictions, vendor blocking and cost variability. Related [CHILD_SAFEGUARDING_REQUIREMENTS.md](../privacy/CHILD_SAFEGUARDING_REQUIREMENTS.md), [INTEGRATION_CATALOGUE.md](INTEGRATION_CATALOGUE.md).