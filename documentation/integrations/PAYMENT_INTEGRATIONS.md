# Payment Integration Plan

**Purpose:** Compare payment integration candidates without selecting a provider or asserting availability/prices. No payment processing is implemented.

## Candidates
- **Safaricom M-Pesa Daraja:** Kenya-first candidate; verify merchant eligibility, API products, transaction/settlement behavior, sandbox, fees, credentials, callback signatures/security and current terms.
- **Pesapal:** Verify supported countries/currencies, merchant onboarding, pricing, settlement, refunds and webhook authenticity.
- **Flutterwave:** Verify country/product availability, KES support, merchant requirements, fees, disputes and webhook semantics.
- **Stripe:** Use only where product/business and customer country are supported; verify eligibility, currency, settlement and fees.
- **PayPal:** Use only where relevant accounts/settlement are supported; verify country and currency constraints.

## Architecture and controls
Use hosted/tokenized checkout where possible; do not store card numbers/CVV. Keep provider credentials backend-only. Persist order/payment intent state and provider reference; verify signed webhooks and timestamp/replay; use idempotency key; reconcile provider settlement; separate initiate, authorize, capture, refund and payout permissions. AI may prepare or recommend but cannot autonomously transfer funds. Support refunds/disputes with human review and audit.

## Required due diligence
Country availability and merchant eligibility; current fees, FX and settlement; tax/receipt requirements; PCI scope; data residency/retention/DPA; API uptime/support; sandbox; webhook signature/version/retries; refund/dispute and chargeback; alternative routing; contract exit.

## Acceptance criteria and risks
A duplicate webhook cannot double-count; forged webhook denied; timeout is reconciled before retry; financial ledger and provider settlement reconcile; no secrets/card data leak. Risks: provider failure, FX fees, fraud, settlement delay and changing country access. Related [WEBHOOK_ARCHITECTURE.md](../api/WEBHOOK_ARCHITECTURE.md), [THREAT_MODEL.md](../security/THREAT_MODEL.md).