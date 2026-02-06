"""Application Settings.

This module contains the application settings using Pydantic Settings.
Configuration is organized into separate classes for each service area.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class AppConfig(BaseSettings):
    """General application settings."""

    model_config = SettingsConfigDict(
        env_file=(".env.local", ".env"),
        env_file_encoding="utf-8",
        env_prefix="",
        extra="ignore",
    )

    is_local: bool = False
    debug: bool = False


class WorkflowExecutorConfig(BaseSettings):
    """Workflow executor service configuration."""

    model_config = SettingsConfigDict(
        env_file=(".env.local", ".env"),
        env_file_encoding="utf-8",
        env_prefix="",
        extra="ignore",
    )

    enabled_workflow_engines: list[str] = ["mock"]  # List of enabled engines
    default_workflow_engine: str = "mock"  # Default engine to use if none specified


class CeleryConfig(BaseSettings):
    """Celery broker and task settings."""

    model_config = SettingsConfigDict(
        env_file=(".env.local", ".env"),
        env_file_encoding="utf-8",
        env_prefix="CELERY_",
        extra="ignore",
    )

    broker_url: str = "redis://localhost:6379/0"
    result_backend: str = "redis://localhost:6379/0"
    task_track_started: bool = True
    task_time_limit: int = 86400  # 24 hours
    task_soft_time_limit: int = 82800  # 23 hours
    # Process monitoring settings (used by Celery beat)
    process_monitor_enabled: bool = True
    process_monitor_polling_interval: int = 30  # seconds
    process_monitor_log_dir: str = "/tmp/wes_logs"  # noqa: S108
    process_monitor_celery_beat_enabled: bool = True
    process_monitor_celery_beat_schedule: int = (
        30  # seconds between monitor_workflows tasks
    )


class SnakemakeConfig(BaseSettings):
    """Snakemake-specific settings."""

    model_config = SettingsConfigDict(
        env_file=(".env.local", ".env"),
        env_file_encoding="utf-8",
        env_prefix="SNAKEMAKE_",
        extra="ignore",
    )

    jobs: int = 4
    tes_url: str = "http://localhost:8000"
    tes_user: str = ""
    tes_password: str = ""
    default_storage_provider: str = "s3"
    input_storage_prefix: str = ""
    storage_prefix: str = ""
    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = ""
    s3_secret_key: str = ""
    container_image: str = "snakemake/snakemake:latest"


class Settings(BaseSettings):
    """Main settings class that composes all service configurations."""

    model_config = SettingsConfigDict(
        env_file=(".env.local", ".env"),
        env_file_encoding="utf-8",
    )

    app: AppConfig = AppConfig()
    workflow_executor: WorkflowExecutorConfig = WorkflowExecutorConfig()
    celery: CeleryConfig = CeleryConfig()
    snakemake: SnakemakeConfig = SnakemakeConfig()
