"""FastAPI Application Entry Point.

This module creates and configures the FastAPI application for the WES API.
"""

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from fastapi import FastAPI

from app.api.v1 import router
from app.database import close_db
from app.dependencies import init_database, init_workflow_engines

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
    """Application lifespan handler.

    Handles startup and shutdown events for the application.

    Args:
        app: The FastAPI application instance.

    Yields:
        None

    """
    # Startup: Initialize database and workflow engines
    await init_database()
    await init_workflow_engines()
    yield
    # Shutdown: Add any cleanup code
    await close_db()


app = FastAPI(
    title="Workflow Execution Service",
    description="GA4GH WES API implementation for federated computation",
    version="1.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.include_router(router, prefix="/ga4gh/wes/v1")


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint.

    Returns:
        dict[str, str]: A welcome message.

    """
    return {
        "message": "Welcome to the Workflow Execution Service API",
        "version": "1.1.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health() -> dict[str, str]:
    """Health check endpoint.

    Returns:
        dict[str, str]: Health status.

    """
    return {"status": "healthy"}
