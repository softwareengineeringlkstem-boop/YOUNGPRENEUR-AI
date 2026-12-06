"""Celery foundation; Redis execution remains optional until a broker is configured."""

from celery import Celery


def make_celery(app_name: str = "youngpreneur_ai", broker: str = "memory://", backend: str = "cache+memory://"):
    celery = Celery(app_name, broker=broker, backend=backend)
    celery.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone="UTC",
        enable_utc=True,
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        task_track_started=True,
        task_time_limit=300,
        task_soft_time_limit=240,
        task_default_retry_delay=30,
        task_max_retries=3,
    )

    @celery.task(name="infrastructure.diagnostic")
    def infrastructure_diagnostic():
        return {"status": "ok", "service": "YOUNGPRENEUR AI", "mode": "diagnostic"}

    return celery
