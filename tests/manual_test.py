"""Test script to run a Snakemake workflow with specific parameters."""

import asyncio

from app.config import CeleryConfig, SnakemakeConfig
from app.database import AsyncSessionLocal, close_db, init_db
from app.repositories import (
    get_task_repo,
    get_workflow_run_repo,
)
from app.services.engines import SnakemakeWorkflowEngine


async def main() -> None:
    """Run the Snakemake workflow with the specified parameters."""
    await init_db()
    # Create custom Snakemake config with exact parameters
    snakemake_config = SnakemakeConfig()

    # Create Celery config (using defaults)
    celery_config = CeleryConfig()

    async with AsyncSessionLocal() as _db:
        # Create the Snakemake workflow engine
        engine = SnakemakeWorkflowEngine(
            snakemake_config=snakemake_config,
            celery_config=celery_config,
            workflow_run_repo_factory=get_workflow_run_repo,
            task_repo_factory=get_task_repo,
        )

        workflow_url = "Snakefile"  # Replace with your actual workflow path
        workflow_params = {
            "dataset": "input"
        }  # This will create --input-passthrough-mapping "input=s3://fed-wes-test/input"
        workflow_type = "SMK"
        workflow_type_version = "1.0"
        workflow_engine_version = "8.x"

        run_id = await engine.execute_workflow(
            workflow_url=workflow_url,
            workflow_params=workflow_params,
            workflow_type=workflow_type,
            workflow_type_version=workflow_type_version,
            workflow_engine_version=workflow_engine_version,
        )

    print(f"Workflow submitted with run_id: {run_id}")  # noqa: T201
    await close_db()


if __name__ == "__main__":
    asyncio.run(main())
