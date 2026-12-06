from .celery_app import make_celery

celery = make_celery()


@celery.task(name="infrastructure.diagnostic")
def infrastructure_diagnostic():
    return {"status": "ok", "service": "YOUNGPRENEUR AI", "mode": "diagnostic"}
