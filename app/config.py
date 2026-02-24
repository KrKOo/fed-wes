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
    process_monitor_polling_interval: int = 30
    process_monitor_log_dir: str = "/logs/wes_logs"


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


class DatabaseConfig(BaseSettings):
    """Database connection settings."""

    model_config = SettingsConfigDict(
        env_file=(".env.local", ".env"),
        env_file_encoding="utf-8",
        env_prefix="DB_",
        extra="ignore",
    )

    host: str = "database"
    port: int = 5432
    name: str = "postgres"
    user: str = "postgres"
    password: str = ""

    @property
    def url(self) -> str:
        """Construct database URL from components.

        Returns:
            str: PostgreSQL connection URL.

        """
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"

    @property
    def url_local(self) -> str:
        """Construct database URL for local development.

        Uses localhost with forwarded port for devcontainer development.

        Returns:
            str: PostgreSQL connection URL for local access.

        """
        return f"postgresql://{self.user}:{self.password}@localhost:15432/{self.name}"


class Settings(BaseSettings):
    """Main settings class that composes all service configurations."""

    model_config = SettingsConfigDict(
        env_file=(".env.local", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app: AppConfig = AppConfig()
    workflow_executor: WorkflowExecutorConfig = WorkflowExecutorConfig()
    celery: CeleryConfig = CeleryConfig()
    snakemake: SnakemakeConfig = SnakemakeConfig()
    database: DatabaseConfig = DatabaseConfig()
