# Phase 6 Implementation Plan

## Stage 1
Create audit and provider-independent models; preserve existing auth/context APIs.

## Stage 2
Implement mock/OpenAI/xAI configuration adapters and normalized errors. Do not make a paid live request during tests.

## Stage 3
Implement AI conversation/message/usage/preference/feedback/knowledge schemas and migrations.

## Stage 4
Implement orchestrator, prompt profiles, learning modes, context authorization, input/output guards and usage limits.

## Stage 5
Implement Mentor conversation APIs and a safe frontend chat page. Streaming is prepared behind a provider capability flag and tested with mock output when providers are unavailable.

## Stage 6
Test ownership isolation, provider normalization, fallback policy, prompt injection, markdown safety and existing Phase 1–5 regressions.

## Acceptance
PASS requires executed tests/build evidence. Live provider, PostgreSQL and real streaming status remain BLOCKED until credentials and infrastructure are available.