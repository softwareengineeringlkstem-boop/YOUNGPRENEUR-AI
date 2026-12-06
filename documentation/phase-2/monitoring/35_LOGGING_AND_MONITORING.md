# 35 Logging and Monitoring

`configure_logging(app)` applies `LOG_LEVEL` and simple timestamp/level/logger/message formatting. No passwords, API keys or database URLs are explicitly logged.

Sentry/OpenTelemetry remain optional because no provider credential or account exists. Production must add redacted structured logs, correlation IDs, request metrics and health alerting.