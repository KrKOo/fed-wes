from app.celery_app import init_celery
from app.config import Settings
from app.services import WorkflowExecutorService
from app.services.engines import MockWorkflowEngine, SnakemakeWorkflowEngine

# Initialize Celery with settings
settings = Settings()
init_celery(settings.celery)

# Create and register workflow engines
mock_workflow_engine = MockWorkflowEngine()
snakemake_workflow_engine = SnakemakeWorkflowEngine(settings.snakemake, settings.celery)

workflow_executor = WorkflowExecutorService()
workflow_executor.register_engine(mock_workflow_engine)
workflow_executor.register_engine(snakemake_workflow_engine)


def get_workflow_executor() -> WorkflowExecutorService:
    """Get the WorkflowExecutorService instance.

    Returns:
        WorkflowExecutorService: The workflow executor service.

    """
    return workflow_executor
