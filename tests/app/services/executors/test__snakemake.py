"""Tests for SnakemakeSubprocessExecutor."""

from app.config import SnakemakeConfig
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
