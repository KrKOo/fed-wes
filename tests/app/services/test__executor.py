"""Tests for WorkflowExecutorService."""

import pytest

from app.schemas.wes import RunId, State
from app.services.engines.mock import MockWorkflowEngine
from app.services.workflow_executor import WorkflowExecutorService


class MockWorkflowEngine2(MockWorkflowEngine):
    """Second mock engine for testing multiple engines."""

    @property
    def name(self) -> str:
        """Return the name of this workflow engine."""
        return "mock2"


class TestWorkflowExecutorService:
    """Test class for WorkflowExecutorService."""

    def setup_method(self) -> None:
        """Set up a fresh WorkflowExecutorService instance for each test."""
        self.service = WorkflowExecutorService()
        self.mock_engine = MockWorkflowEngine()

    # Engine Registration Tests
    def test_register_engine_success(self) -> None:
        """Test register a new engine."""
        self.service.register_engine(self.mock_engine)
        assert "mock" in self.service._engines
        assert self.service._engines["mock"] is self.mock_engine

    def test_register_engine_duplicate(self) -> None:
        """Test that ValueError is raised when registering duplicate engine."""
        self.service.register_engine(self.mock_engine)
        with pytest.raises(
            ValueError, match="Workflow engine 'mock' is already registered"
        ):
            self.service.register_engine(self.mock_engine)

    def test_register_multiple_engines(self) -> None:
        """Test register multiple engines."""
        engine1 = MockWorkflowEngine()
        engine2 = MockWorkflowEngine2()
        self.service.register_engine(engine1)
        self.service.register_engine(engine2)
        assert len(self.service._engines) == 2

    def test_get_engine_success(self) -> None:
        """Test get registered engine by name."""
        self.service.register_engine(self.mock_engine)
        engine = self.service.get_engine("mock")
        assert engine is self.mock_engine

    def test_get_engine_not_found(self) -> None:
        """Test that ValueError is raised for non-existent engine."""
        with pytest.raises(ValueError, match="Workflow engine 'nonexistent' not found"):
            self.service.get_engine("nonexistent")

    # List Engines Tests
    def test_list_engines_empty(self) -> None:
        """Test list engines when none registered."""
        engines = self.service.list_engines()
        assert engines == {}

    def test_list_engines_with_engines(self) -> None:
        """Test list engines with registered engines."""
        self.service.register_engine(self.mock_engine)
        engines = self.service.list_engines()
        assert "mock" in engines
        assert engines["mock"] == ["1.0.0"]

    # Service Info Tests
    @pytest.mark.asyncio
    async def test_get_service_info_empty(self) -> None:
        """Test get service info with no engines."""
        service_info = await self.service.get_service_info()
        assert service_info.workflow_engine_versions == {}

    @pytest.mark.asyncio
    async def test_get_service_info_with_engines(self) -> None:
        """Test get service info with registered engines."""
        self.service.register_engine(self.mock_engine)
        service_info = await self.service.get_service_info()
        assert "mock" in service_info.workflow_engine_versions
        assert service_info.workflow_engine_versions[
            "mock"
        ].workflow_engine_version == ["1.0.0"]

    @pytest.mark.asyncio
    async def test_list_runs_empty(self) -> None:
        """Test list runs when no runs exist."""
        self.service.register_engine(self.mock_engine)
        response = await self.service.list_runs()
        assert response.runs == []
        assert response.next_page_token is None

    @pytest.mark.asyncio
    async def test_list_runs_with_runs(self) -> None:
        """Test list runs from all engines."""
        self.service.register_engine(self.mock_engine)
        await self.mock_engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        response = await self.service.list_runs()
        assert response.runs is not None
        assert len(response.runs) == 1
        assert response.runs[0].run_id == "mock_run_1"
        assert response.next_page_token is None

    @pytest.mark.asyncio
    async def test_list_runs_with_page_size(self) -> None:
        """Test pagination with page_size."""
        self.service.register_engine(self.mock_engine)
        await self.mock_engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        await self.mock_engine.execute_workflow(
            workflow_url="workflow2.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        response = await self.service.list_runs(page_size=1)
        assert response.runs is not None
        assert len(response.runs) == 1
        assert response.runs[0].run_id == "mock_run_1"
        assert response.next_page_token == "1"

    @pytest.mark.asyncio
    async def test_list_runs_multiple_engines(self) -> None:
        """Test that runs from multiple engines are aggregated."""
        engine1 = MockWorkflowEngine()
        engine2 = MockWorkflowEngine2()
        self.service.register_engine(engine1)
        self.service.register_engine(engine2)
        await engine1.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        await engine2.execute_workflow(
            workflow_url="workflow2.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        response = await self.service.list_runs()
        assert response.runs is not None
        assert len(response.runs) == 2

    @pytest.mark.asyncio
    async def test_run_workflow_with_engine(self) -> None:
        """Test run workflow with specified engine."""
        self.service.register_engine(self.mock_engine)
        result = await self.service.run_workflow(
            workflow_url="workflow.smk",
            workflow_params={"input": "value"},
            workflow_type="SMK",
            workflow_type_version="v1.0",
            workflow_engine="mock",
        )
        assert result.run_id == "mock_run_1"

    @pytest.mark.asyncio
    async def test_run_workflow_no_engines(self) -> None:
        """Test that ValueError is raised when no engines available."""
        with pytest.raises(ValueError, match="No workflow engines available"):
            await self.service.run_workflow(
                workflow_url="workflow.smk",
                workflow_params={},
                workflow_type="SMK",
                workflow_type_version="v1.0",
            )

    @pytest.mark.asyncio
    async def test_run_workflow_engine_not_found(self) -> None:
        """Test that ValueError is raised for non-existent engine."""
        self.service.register_engine(self.mock_engine)
        with pytest.raises(ValueError, match="Workflow engine 'nonexistent' not found"):
            await self.service.run_workflow(
                workflow_url="workflow.smk",
                workflow_params={},
                workflow_type="SMK",
                workflow_type_version="v1.0",
                workflow_engine="nonexistent",
            )

    @pytest.mark.asyncio
    async def test_run_workflow_with_all_parameters(self) -> None:
        """Test run workflow with all optional parameters."""
        self.service.register_engine(self.mock_engine)
        result = await self.service.run_workflow(
            workflow_url="workflow.smk",
            workflow_params={"input": "value"},
            workflow_type="SMK",
            workflow_type_version="v1.0",
            tags={"env": "test"},
            workflow_engine="mock",
            workflow_engine_version="1.0.0",
            workflow_engine_parameters={"docker": "true"},
            workflow_attachments=["file1.txt"],
        )
        assert result.run_id == "mock_run_1"

    @pytest.mark.asyncio
    async def test_get_run_log_not_found(self) -> None:
        """Test that ValueError is raised for non-existent run_id."""
        self.service.register_engine(self.mock_engine)
        with pytest.raises(ValueError, match="Workflow run 'nonexistent' not found"):
            await self.service.get_run_log("nonexistent")

    @pytest.mark.asyncio
    async def test_get_run_status_not_found(self) -> None:
        """Test that ValueError is raised for non-existent run_id."""
        self.service.register_engine(self.mock_engine)
        with pytest.raises(ValueError, match="Workflow run 'nonexistent' not found"):
            await self.service.get_run_status("nonexistent")

    # List Tasks Tests
    @pytest.mark.asyncio
    async def test_list_tasks_success(self) -> None:
        """Test list tasks for existing run."""
        self.service.register_engine(self.mock_engine)
        run_id = await self.mock_engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        response = await self.service.list_tasks(run_id)
        assert response.task_logs is not None
        assert len(response.task_logs) == 2
        assert response.task_logs[0].id == "task_1"
        assert response.next_page_token is None

    @pytest.mark.asyncio
    async def test_list_tasks_not_found(self) -> None:
        """Test that ValueError is raised for non-existent run_id."""
        self.service.register_engine(self.mock_engine)
        with pytest.raises(ValueError, match="Workflow run 'nonexistent' not found"):
            await self.service.list_tasks("nonexistent")

    @pytest.mark.asyncio
    async def test_list_tasks_with_page_size(self) -> None:
        """Test pagination with page_size."""
        self.service.register_engine(self.mock_engine)
        run_id = await self.mock_engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        response = await self.service.list_tasks(run_id, page_size=1)
        assert response.task_logs is not None
        assert len(response.task_logs) == 1
        assert response.task_logs[0].id == "task_1"
        assert response.next_page_token == "1"

    @pytest.mark.asyncio
    async def test_list_tasks_multiple_engines(self) -> None:
        """Test finding run across multiple engines."""
        engine1 = MockWorkflowEngine()
        engine2 = MockWorkflowEngine2()
        self.service.register_engine(engine1)
        self.service.register_engine(engine2)
        run_id = await engine1.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        response = await self.service.list_tasks(run_id)
        assert response.task_logs is not None
        assert len(response.task_logs) == 2

    @pytest.mark.asyncio
    async def test_get_task_success(self) -> None:
        """Test get specific task for existing run."""
        self.service.register_engine(self.mock_engine)
        run_id = await self.mock_engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        task = await self.service.get_task(run_id, "task_1")
        assert task.id == "task_1"
        assert task.name == "mock_task_1"

    @pytest.mark.asyncio
    async def test_get_task_not_found_run(self) -> None:
        """Test that ValueError is raised for non-existent run_id."""
        self.service.register_engine(self.mock_engine)
        with pytest.raises(
            ValueError, match="Task 'task_1' not found in workflow run 'nonexistent'"
        ):
            await self.service.get_task("nonexistent", "task_1")

    @pytest.mark.asyncio
    async def test_get_task_not_found_task(self) -> None:
        """Test that ValueError is raised for non-existent task_id."""
        self.service.register_engine(self.mock_engine)
        run_id = await self.mock_engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        with pytest.raises(ValueError, match="Task 'nonexistent' not found"):
            await self.service.get_task(run_id, "nonexistent")

    @pytest.mark.asyncio
    async def test_get_task_multiple_engines(self) -> None:
        """Test finding run across multiple engines."""
        engine1 = MockWorkflowEngine()
        engine2 = MockWorkflowEngine2()
        self.service.register_engine(engine1)
        self.service.register_engine(engine2)
        run_id = await engine2.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        task = await self.service.get_task(run_id, "task_1")
        assert task.id == "task_1"

    @pytest.mark.asyncio
    async def test_cancel_run_success(self) -> None:
        """Test cancel a run and verify RunId is returned."""
        self.service.register_engine(self.mock_engine)
        run_id = await self.mock_engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        result = await self.service.cancel_run(run_id)
        assert isinstance(result, RunId)
        assert result.run_id == run_id
        status = await self.service.get_run_status(run_id)
        assert status.state == State.CANCELED

    @pytest.mark.asyncio
    async def test_cancel_run_not_found(self) -> None:
        """Test that ValueError is raised for non-existent run_id."""
        self.service.register_engine(self.mock_engine)
        with pytest.raises(ValueError, match="Workflow run 'nonexistent' not found"):
            await self.service.cancel_run("nonexistent")

    @pytest.mark.asyncio
    async def test_cancel_run_multiple_engines(self) -> None:
        """Test finding run across multiple engines."""
        engine1 = MockWorkflowEngine()
        engine2 = MockWorkflowEngine2()
        self.service.register_engine(engine1)
        self.service.register_engine(engine2)
        run_id = await engine1.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        result = await self.service.cancel_run(run_id)
        assert result.run_id == run_id
        status = await self.service.get_run_status(run_id)
        assert status.state == State.CANCELED
