"""FastAPI Application Entry Point.

This module creates and configures the FastAPI application for the WES API.
"""

from fastapi import FastAPI

from app.api.v1 import router

app = FastAPI(
    title="Workflow Execution Service",
    description="GA4GH WES API implementation for federated computation",
    version="1.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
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
