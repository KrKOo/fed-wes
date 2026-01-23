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
