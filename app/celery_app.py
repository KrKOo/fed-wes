"""Celery Application Configuration.

This module creates and configures the Celery application for running
workflow tasks asynchronously in worker processes.
"""

from celery import Celery

from app.config import CeleryConfig

# Create a singleton Celery app instance
# This will be initialized with settings when the module is imported


def init_celery(config: CeleryConfig) -> Celery:
    """Initialize the Celery application with configuration.

    Args:
        config: Celery configuration settings.

    Returns:
        Celery: The configured Celery application.

    """
    celery_app = Celery("wes_worker")
    celery_app.conf.update(
        broker_url=config.broker_url,
        result_backend=config.result_backend,
        result_expires=3600,
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        timezone="UTC",
        enable_utc=True,
    )
    return celery_app


celery_app = init_celery(CeleryConfig())
# Auto-discover tasks from the services module
celery_app.autodiscover_tasks(["app.services"])
