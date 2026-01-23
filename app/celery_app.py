"""Celery Application Configuration.

This module creates and configures the Celery application for running
workflow tasks asynchronously in worker processes.
"""

from typing import TYPE_CHECKING

from celery import Celery

if TYPE_CHECKING:
    from app.config import Settings

# Create a singleton Celery app instance
# This will be initialized with settings when the module is imported
celery_app = Celery("wes_worker")


def init_celery(settings: Settings) -> Celery:
    """Initialize the Celery application with configuration.

    Args:
        settings: Application settings containing Celery configuration.

    Returns:
        Celery: The configured Celery application.

    """
    celery_app.conf.update(
        broker_url=settings.CELERY_BROKER_URL,
        result_backend=settings.CELERY_RESULT_BACKEND,
        task_track_started=settings.CELERY_TASK_TRACK_STARTED,
        task_time_limit=settings.CELERY_TASK_TIME_LIMIT,
        task_soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT,
        result_expires=3600,  # Results expire after 1 hour
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        timezone="UTC",
        enable_utc=True,
    )
    return celery_app


# Auto-discover tasks from the services module
celery_app.autodiscover_tasks(["app.services"])
