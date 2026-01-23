"""Tests for MockWorkflowEngine."""

import pytest

from app.services.engines.mock import MockWorkflowEngine


class TestMockWorkflowEngine:
    """Test class for MockWorkflowEngine."""

    def setup_method(self) -> None:
        """Set up a fresh MockWorkflowEngine instance for each test."""
        self.engine = MockWorkflowEngine()

    def test_name_property(self) -> None:
        """Test that name property returns 'mock'."""
        assert self.engine.name == "mock"

    @pytest.mark.asyncio
    async def test_execute_workflow_basic(self) -> None:
        """Test execute workflow and verify run_id is returned."""
        run_id = await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={"input": "value"},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        assert run_id == "mock_run_1"

    @pytest.mark.asyncio
    async def test_execute_workflow_multiple_runs(self) -> None:
        """Test that counter increments for multiple runs."""
        run_id_1 = await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        run_id_2 = await self.engine.execute_workflow(
            workflow_url="workflow2.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        assert run_id_1 == "mock_run_1"
        assert run_id_2 == "mock_run_2"

    @pytest.mark.asyncio
    async def test_get_run_status_success(self) -> None:
        """Test get status for existing run."""
        run_id = await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        status = await self.engine.get_run_status(run_id)
        assert status == "QUEUED"

    @pytest.mark.asyncio
    async def test_get_run_status_not_found(self) -> None:
        """Test that ValueError is raised for non-existent run_id."""
        with pytest.raises(ValueError, match="Workflow run 'nonexistent' not found"):
            await self.engine.get_run_status("nonexistent")

    @pytest.mark.asyncio
    async def test_get_run_log_not_found(self) -> None:
        """Test that ValueError is raised for non-existent run_id."""
        with pytest.raises(ValueError, match="Workflow run 'nonexistent' not found"):
            await self.engine.get_run_log("nonexistent")

    @pytest.mark.asyncio
    async def test_cancel_run_success(self) -> None:
        """Test cancel a run and verify state changes to CANCELED."""
        run_id = await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        await self.engine.cancel_run(run_id)
        status = await self.engine.get_run_status(run_id)
        assert status == "CANCELED"

    @pytest.mark.asyncio
    async def test_cancel_run_not_found(self) -> None:
        """Test that ValueError is raised for non-existent run_id."""
        with pytest.raises(ValueError, match="Workflow run 'nonexistent' not found"):
            await self.engine.cancel_run("nonexistent")

    @pytest.mark.asyncio
    async def test_list_tasks_success(self) -> None:
        """Test list tasks for existing run."""
        run_id = await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        tasks, next_token = await self.engine.list_tasks(run_id)
        assert len(tasks) == 2
        assert tasks[0]["id"] == "task_1"
        assert tasks[1]["id"] == "task_2"
        assert next_token is None

    @pytest.mark.asyncio
    async def test_list_tasks_with_page_size(self) -> None:
        """Test pagination with page_size."""
        run_id = await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        tasks, next_token = await self.engine.list_tasks(run_id, page_size=1)
        assert len(tasks) == 1
        assert tasks[0]["id"] == "task_1"
        assert next_token == "1"

    @pytest.mark.asyncio
    async def test_list_tasks_page_size_exceeds_total(self) -> None:
        """Test page_size larger than available tasks."""
        run_id = await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        tasks, next_token = await self.engine.list_tasks(run_id, page_size=10)
        assert len(tasks) == 2
        assert next_token is None

    @pytest.mark.asyncio
    async def test_list_tasks_not_found(self) -> None:
        """Test that ValueError is raised for non-existent run_id."""
        with pytest.raises(ValueError, match="Workflow run 'nonexistent' not found"):
            await self.engine.list_tasks("nonexistent")

    @pytest.mark.asyncio
    async def test_list_tasks_multi_page(self) -> None:
        """Test pagination across multiple pages."""
        run_id = await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )

        # First page
        tasks, next_token = await self.engine.list_tasks(run_id, page_size=1)
        assert len(tasks) == 1
        assert tasks[0]["id"] == "task_1"
        assert next_token == "1"

        # Second page
        tasks, next_token = await self.engine.list_tasks(
            run_id, page_size=1, page_token="1"
        )
        assert len(tasks) == 1
        assert tasks[0]["id"] == "task_2"
        assert next_token is None

    @pytest.mark.asyncio
    async def test_list_tasks_invalid_page_token(self) -> None:
        """Test that ValueError is raised for invalid page_token."""
        run_id = await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        with pytest.raises(
            ValueError, match=r"Invalid page_token 'invalid'. Must be an integer."
        ):
            await self.engine.list_tasks(run_id, page_token="invalid")

    @pytest.mark.asyncio
    async def test_list_tasks_page_token_out_of_range(self) -> None:
        """Test that ValueError is raised for out-of-range page_token."""
        run_id = await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        with pytest.raises(
            ValueError, match=r"Invalid page_token '10'. Offset out of range."
        ):
            await self.engine.list_tasks(run_id, page_token="10")

    @pytest.mark.asyncio
    async def test_get_task_not_found_run(self) -> None:
        """Test that ValueError is raised for non-existent run_id."""
        with pytest.raises(ValueError, match="Workflow run 'nonexistent' not found"):
            await self.engine.get_task("nonexistent", "task_1")

    @pytest.mark.asyncio
    async def test_get_task_not_found_task(self) -> None:
        """Test that ValueError is raised for non-existent task_id."""
        run_id = await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        with pytest.raises(ValueError, match="Task 'nonexistent' not found"):
            await self.engine.get_task(run_id, "nonexistent")

    @pytest.mark.asyncio
    async def test_list_runs_empty(self) -> None:
        """Test list runs when no runs exist."""
        runs, next_token = await self.engine.list_runs()
        assert runs == []
        assert next_token is None

    @pytest.mark.asyncio
    async def test_list_runs_with_runs(self) -> None:
        """Test list runs with existing runs."""
        await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        await self.engine.execute_workflow(
            workflow_url="workflow2.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        runs, _next_token = await self.engine.list_runs()
        assert len(runs) == 2

    @pytest.mark.asyncio
    async def test_list_runs_with_page_size(self) -> None:
        """Test pagination with page_size."""
        await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        await self.engine.execute_workflow(
            workflow_url="workflow2.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        runs, next_token = await self.engine.list_runs(page_size=1)
        assert len(runs) == 1
        assert runs[0]["run_id"] == "mock_run_1"
        assert next_token == "1"

    @pytest.mark.asyncio
    async def test_list_runs_page_size_exceeds_total(self) -> None:
        """Test page_size larger than available runs."""
        await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        runs, next_token = await self.engine.list_runs(page_size=10)
        assert len(runs) == 1
        assert next_token is None

    @pytest.mark.asyncio
    async def test_list_runs_multi_page(self) -> None:
        """Test pagination across multiple pages."""
        await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        await self.engine.execute_workflow(
            workflow_url="workflow2.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )

        runs, next_token = await self.engine.list_runs(page_size=1)
        assert len(runs) == 1
        assert runs[0]["run_id"] == "mock_run_1"
        assert next_token == "1"

        runs, next_token = await self.engine.list_runs(page_size=1, page_token="1")
        assert len(runs) == 1
        assert runs[0]["run_id"] == "mock_run_2"
        assert next_token is None

    @pytest.mark.asyncio
    async def test_list_runs_invalid_page_token(self) -> None:
        """Test that ValueError is raised for invalid page_token."""
        with pytest.raises(
            ValueError, match=r"Invalid page_token 'invalid'. Must be an integer."
        ):
            await self.engine.list_runs(page_token="invalid")

    @pytest.mark.asyncio
    async def test_list_runs_page_token_out_of_range(self) -> None:
        """Test that ValueError is raised for out-of-range page_token."""
        await self.engine.execute_workflow(
            workflow_url="workflow.smk",
            workflow_params={},
            workflow_type="SMK",
            workflow_type_version="v1.0",
        )
        with pytest.raises(
            ValueError, match=r"Invalid page_token '10'. Offset out of range."
        ):
            await self.engine.list_runs(page_token="10")
