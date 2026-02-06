"""Celery Application Configuration.

This module creates and configures the Celery application for running
workflow tasks asynchronously in worker processes.
"""

from celery import Celery
from celery.schedules import schedule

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
    # Build beat schedule based on settings
    beat_schedule = {}
    if config.process_monitor_celery_beat_enabled:
        beat_schedule = {
            "monitor-workflows-periodic": {
                "task": "app.services.celery_tasks.monitor_workflows",
                "schedule": schedule(
                    run_every=config.process_monitor_celery_beat_schedule
                ),
                "options": {"expires": 60},  # Task expires after 60s if not picked up
            }
        }

    celery_app.conf.update(
        broker_url=config.broker_url,
        result_backend=config.result_backend,
        task_track_started=config.task_track_started,
        task_time_limit=config.task_time_limit,
        task_soft_time_limit=config.task_soft_time_limit,
        result_expires=3600,  # Results expire after 1 hour
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        timezone="UTC",
        enable_utc=True,
        beat_schedule=beat_schedule,
    )
    return celery_app


celery_app = init_celery(CeleryConfig())
# Auto-discover tasks from the services module
celery_app.autodiscover_tasks(["app.services"])
