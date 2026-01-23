from app.services import WorkflowExecutorService
from app.services.engines import MockWorkflowEngine

mock_workflow_engine = MockWorkflowEngine()
workflow_executor = WorkflowExecutorService()
workflow_executor.register_engine(mock_workflow_engine)


def get_workflow_executor() -> WorkflowExecutorService:
    """Get the WorkflowExecutorService instance.

    Returns:
        WorkflowExecutorService: The workflow executor service.

    """
    return workflow_executor
