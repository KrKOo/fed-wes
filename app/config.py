"""Application Settings.

This module contains the application settings using Pydantic Settings.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.local"),
        env_file_encoding="utf-8",
    )

    IS_LOCAL: bool = False
    DEBUG: bool = False

    # Workflow Executor Service Configuration
    ENABLED_WORKFLOW_ENGINES: list[str] = ["mock"]  # List of enabled engines
    DEFAULT_WORKFLOW_ENGINE: str = "mock"  # Default engine to use if none specified

    # Celery Configuration
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"
    CELERY_TASK_TRACK_STARTED: bool = True
    CELERY_TASK_TIME_LIMIT: int = 86400  # 24 hours
    CELERY_TASK_SOFT_TIME_LIMIT: int = 82800  # 23 hours

    # Process Monitoring Configuration
    PROCESS_MONITOR_ENABLED: bool = True
    PROCESS_MONITOR_POLLING_INTERVAL: int = 30  # seconds
    PROCESS_MONITOR_LOG_DIR: str = "/tmp/wes_logs"  # noqa: S108
    PROCESS_MONITOR_CELERY_BEAT_ENABLED: bool = True
    PROCESS_MONITOR_CELERY_BEAT_SCHEDULE: int = (
        30  # seconds between monitor_workflows tasks
    )
