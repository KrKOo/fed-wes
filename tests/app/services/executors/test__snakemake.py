"""Tests for SnakemakeSubprocessExecutor."""

from app.config import SnakemakeConfig
from app.schemas.wes import State
from app.services.executors.snakemake import SnakemakeSubprocessExecutor


class TestSnakemakeSubprocessExecutorBuildCommand:
    """Test class for SnakemakeSubprocessExecutor.build_command()."""

    def setup_method(self) -> None:
        """Set up a fresh SnakemakeSubprocessExecutor instance for each test."""
        self.snakemake_config = SnakemakeConfig(
            jobs=4,
            tes_url="http://localhost:8000",
            tes_user="testuser",
            tes_password="password",
            default_storage_provider="s3",
            input_storage_prefix="s3://input",
            storage_prefix="s3://output",
            s3_endpoint_url="http://localhost:9000",
            s3_access_key="testuser",
            s3_secret_key="password",
            container_image="snakemake/snakemake:latest",
        )
        self.executor = SnakemakeSubprocessExecutor(self.snakemake_config)

    def test_build_command_basic(self) -> None:
        """Test build_command with minimal parameters."""
        workflow_path = "/path/to/Snakefile"
        workflow_params = {}
        engine_parameters = None

        command = self.executor.build_command(
            workflow_path, workflow_params, engine_parameters
        )
        string_command = " ".join(command)

        assert command[0] == "snakemake"
        assert f"--snakefile {workflow_path}" in string_command
        assert "--executor tes" in string_command
        assert "--jobs 4" in string_command
        assert "--tes-url http://localhost:8000" in string_command
        assert "--tes-user testuser" in string_command
        assert "--tes-password password" in string_command
        assert "--default-storage-provider s3" in string_command
        assert "--default-storage-prefix s3://output" in string_command
        assert "--storage-s3-endpoint-url http://localhost:9000" in string_command
        assert "--storage-s3-access-key testuser" in string_command
        assert "--storage-s3-secret-key password" in string_command
        assert "--container-image snakemake/snakemake:latest" in string_command

    def test_build_command_with_workflow_params(self) -> None:
        """Test build_command with workflow parameters."""
        workflow_path = "/path/to/Snakefile"
        workflow_params = {"param1": "value1", "param2": "value2"}
        engine_parameters = None

        command = self.executor.build_command(
            workflow_path, workflow_params, engine_parameters
        )
        string_command = " ".join(command)

        assert "--config param1=value1 param2=value2" in string_command

    def test_build_command_with_dataset(self) -> None:
        """Test build_command with dataset parameter."""
        workflow_path = "/path/to/Snakefile"
        workflow_params = {"dataset": "my_dataset"}
        engine_parameters = None

        command = self.executor.build_command(
            workflow_path, workflow_params, engine_parameters
        )
        string_command = " ".join(command)
        assert (
            "--input-passthrough-mapping input=s3://input/my_dataset" in string_command
        )

    def test_build_command_with_empty_dataset(self) -> None:
        """Test build_command with empty dataset parameter."""
        workflow_path = "/path/to/Snakefile"
        workflow_params = {"dataset": ""}
        engine_parameters = None

        command = self.executor.build_command(
            workflow_path, workflow_params, engine_parameters
        )

        assert "--input-passthrough-mapping" not in command

    def test_build_command_returns_list(self) -> None:
        """Test that build_command returns a list of strings."""
        workflow_path = "/path/to/Snakefile"
        workflow_params = {}
        engine_parameters = None

        command = self.executor.build_command(
            workflow_path, workflow_params, engine_parameters
        )

        assert isinstance(command, list)
        assert all(isinstance(item, str) for item in command)

    def test_get_status_initializing(self) -> None:
        """Test get_status with initializing state."""
        logs = "Building DAG of jobs..."
        result = self.executor.get_status(logs)

        assert result.task_ids == []
        assert result.workflow_state == State.INITIALIZING

    def test_get_status_running(self) -> None:
        """Test get_status with running state."""
        logs = """Select jobs to execute...
[TES] Task submitted: abc123
[TES] Task submitted: def456"""
        result = self.executor.get_status(logs)

        assert result.task_ids == ["abc123", "def456"]
        assert result.workflow_state == State.RUNNING

    def test_get_status_complete_with_tes_tasks(self) -> None:
        """Test get_status with complete state and TES tasks."""
        logs = """Building DAG of jobs...
Select jobs to execute...
[TES] Task submitted: abc123
[TES] Task submitted: def456
Finished jobid: 1
Finished jobid: 2
2 of 2 steps (100%) done
Complete log(s):"""
        result = self.executor.get_status(logs)

        assert result.task_ids == ["abc123", "def456"]
        assert result.workflow_state == State.COMPLETE

    def test_get_status_error(self) -> None:
        """Test get_status with error state."""
        logs = """Building DAG of jobs...
Select jobs to execute...
[TES] Task submitted: abc123
Error in rule myrule:"""
        result = self.executor.get_status(logs)

        assert result.task_ids == ["abc123"]
        assert result.workflow_state == State.EXECUTOR_ERROR

    def test_get_status_nothing_to_do(self) -> None:
        """Test get_status with nothing to do state."""
        logs = "Nothing to be done."
        result = self.executor.get_status(logs)

        assert result.task_ids == []
        assert result.workflow_state == State.COMPLETE

    def test_get_status_empty_log(self) -> None:
        """Test get_status with empty log."""
        logs = ""
        result = self.executor.get_status(logs)

        assert result.task_ids == []
        assert result.workflow_state == State.UNKNOWN

    def test_get_status_no_tes_tasks(self) -> None:
        """Test get_status with no TES tasks."""
        logs = """Building DAG of jobs...
Select jobs to execute...
Finished jobid: 1
Complete log(s):"""
        result = self.executor.get_status(logs)

        assert result.task_ids == []
        assert result.workflow_state == State.COMPLETE
