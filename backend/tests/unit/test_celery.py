from app.automation.celery_app import make_celery


def test_diagnostic_task_in_memory():
    celery = make_celery()
    celery.conf.task_always_eager = True
    celery.conf.task_eager_propagates = True

    task = celery.tasks["infrastructure.diagnostic"]
    result = task.apply().get(timeout=2)
    assert result == {
        "status": "ok",
        "service": "YOUNGPRENEUR AI",
        "mode": "diagnostic",
    }
