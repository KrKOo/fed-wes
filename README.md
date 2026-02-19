![code coverage](https://raw.githubusercontent.com/KrKOo/fed-wes/coverage-badge/coverage.svg?raw=true)

[![Docker](https://github.com/KrKOo/fed-wes/actions/workflows/docker.yml/badge.svg)](https://github.com/KrKOo/fed-wes/actions/workflows/docker.yml)
[![Format](https://github.com/KrKOo/fed-wes/actions/workflows/format.yml/badge.svg)](https://github.com/KrKOo/fed-wes/actions/workflows/format.yml)
[![Lint](https://github.com/KrKOo/fed-wes/actions/workflows/lint.yml/badge.svg)](https://github.com/KrKOo/fed-wes/actions/workflows/lint.yml)
[![Test](https://github.com/KrKOo/fed-wes/actions/workflows/test.yml/badge.svg)](https://github.com/KrKOo/fed-wes/actions/workflows/test.yml)

# Workflow Execution Service (WES)

A GA4GH Workflow Execution Service API implementation for federated computation with support for multiple workflow engines including Snakemake.

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Redis (for Celery message broker and result backend)
- Snakemake (optional, for running Snakemake workflows)

### Installation

```bash
# Install dependencies
uv sync
```

### DevContainer Setup

The project includes a DevContainer configuration with Redis pre-configured. When you open the project in VS Code with the Dev Containers extension, Redis will be automatically started and available at `redis://localhost:6379`.

To use the DevContainer:
1. Install the [Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers)
2. Open the project folder in VS Code
3. Press `F1` and select "Dev Containers: Reopen in Container"

The DevContainer includes:
- **Redis**: Running on port 6379 for Celery message broker and result backend
- **Python environment**: Pre-configured with all dependencies

### Running the Service

The WES service requires two components to run:

1. **Celery Worker** (executes workflows)
2. **FastAPI Application** (API server)

**Note**: Redis is already running in the DevContainer. If running locally, start Redis with `redis-server`.

#### Running the Services

```bash
# Terminal 1: Start Celery worker
celery -A app.celery_app worker --loglevel=info

# Terminal 2: Start FastAPI application
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000` with interactive docs at `http://localhost:8000/docs`.

## 📚 Development Workflow

### Installing Dependencies

```bash
# Install all dependencies (including dev dependencies)
uv sync

# Install without dev dependencies
uv sync --no-dev

# Add new dependencies
uv add requests pandas

# Add dev dependencies
uv add --dev pytest-mock
```

### Running Tasks

This project uses **nox** for task automation. All common development tasks are available as nox sessions:

```bash
# Format code with Ruff
uv run nox -s fmt

# Run linters (Ruff + ty)
uv run nox -s lint -- --ruff --ty

# Run only ty
uv run nox -s lint -- --ty

# Run only Ruff linter
uv run nox -s lint -- --ruff

# Run tests with coverage (75% minimum required)
uv run nox -s test

# Run tests with JUnit XML output (for CI)
uv run nox -s test -- --junitxml=results.xml
```

You can also run tools directly:

```bash
# Run pytest directly
uv run pytest

# Run specific test file
uv run pytest tests/app/services/test__executor.py

# Format with Ruff
uv run ruff format .

# Lint with Ruff
uv run ruff check . --fix

# Type check with ty
uv run ty check
```

### Pre-commit Hooks

Pre-commit hooks automatically run code quality checks before each commit:

```bash
# Install hooks
uv run pre-commit install

# Run manually on all files
uv run pre-commit run --all-files
```

Configured hooks:
- Ruff formatting and linting
- JSON, YAML, TOML validation
- Trailing whitespace removal
- End-of-file fixer
- Private key detection
- Dockerfile linting with hadolint

## 🔧 Configuration

Configuration is managed via environment variables in `.env.local` and `.env` files.

### Application Configuration

```bash
# Application settings
DEBUG=false
IS_LOCAL=false
```

### Celery Configuration

```bash
# Celery Configuration
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
CELERY_PROCESS_MONITOR_POLLING_INTERVAL=30
CELERY_PROCESS_MONITOR_LOG_DIR=/logs/wes_logs
```

### Snakemake Configuration

```bash
# Snakemake settings
SNAKEMAKE_JOBS=4
SNAKEMAKE_TES_URL=http://localhost:8000
SNAKEMAKE_TES_USER=your_username
SNAKEMAKE_TES_PASSWORD=your_password
SNAKEMAKE_DEFAULT_STORAGE_PROVIDER=s3
SNAKEMAKE_INPUT_STORAGE_PREFIX=s3://input
SNAKEMAKE_STORAGE_PREFIX=s3://output
SNAKEMAKE_S3_ENDPOINT_URL=http://localhost:9000
SNAKEMAKE_S3_ACCESS_KEY=your_access_key
SNAKEMAKE_S3_SECRET_KEY=your_secret_key
SNAKEMAKE_CONTAINER_IMAGE=cerit.io/krko_o/snakemake:2026-02-03
```

### Workflow Engine Configuration

```bash
# Workflow engine settings
ENABLED_WORKFLOW_ENGINES=["mock", "snakemake"]
DEFAULT_WORKFLOW_ENGINE=mock
```

## 🏗️ Architecture

The service uses a modular architecture with:

- **Workflow Engines**: Pluggable implementations for different workflow systems
- **Subprocess Executors**: Abstraction layer for running workflow engines as subprocesses
- **Celery Workers**: Asynchronous task execution for long-running workflows
- **Redis**: Message broker and result backend for Celery
- **Process Monitoring**: Log file-based monitoring of running workflows

### Core Components

1. **API Layer** (`app/api/v1/`):
   - FastAPI-based REST API implementing GA4GH WES specification
   - Endpoints for workflow submission, status, cancellation, and task listing

2. **Service Layer** (`app/services/`):
   - `WorkflowExecutorService`: Orchestrates workflow execution across engines
   - `engines/`: Workflow engine implementations (Mock, Snakemake)
   - `executors/`: Subprocess execution with log capture
   - `monitors/`: Log file parsing for state extraction

3. **Repository Layer** (`app/repositories/`):
   - `WorkflowRunRepository`: In-memory storage for workflow run state
   - `TaskRepository`: In-memory storage for task state

4. **Celery Tasks** (`app/services/celery_tasks.py`):
   - `execute_subprocess_task`: Executes workflow commands in Celery workers
   - Monitors workflow state via log file parsing

### Process Monitoring

The system includes log file based process monitoring:

#### Key Components

1. **ProcessMonitor Base Class** (`app/services/monitors/base.py`):
   - Abstract interface for monitoring implementations

2. **FileToRepositoryProcessMonitor** (`app/services/monitors/file_based.py`):
   - Reads log files generated by workflow execution
   - Parses log output to extract workflow state and TES task IDs
   - Updates repositories with state information
   - Called during workflow execution to track progress

#### How It Works

1. When a workflow is executed via Celery, logs are written to a file in real-time
2. The monitor parses log files during execution to extract state changes
3. Parsed state information is stored in repositories
4. API endpoints retrieve state from repositories

#### Configuration

Process monitoring is configured via Celery settings:

```bash
CELERY_PROCESS_MONITOR_POLLING_INTERVAL=30  # seconds
CELERY_PROCESS_MONITOR_LOG_DIR=/logs/wes_logs
```

### Workflow Engines

The service supports multiple workflow engines:

- **Mock**: A mock engine for testing
- **Snakemake**: Executes Snakemake workflows via Celery workers

To use the Snakemake engine:

```bash
# Ensure Snakemake is installed
uv add snakemake

# Submit workflow with engine parameter
curl -X POST http://localhost:8000/ga4gh/wes/v1/runs \
  -d "workflow_url=Snakefile" \
  -d "workflow_type=SMK" \
  -d "workflow_engine=snakemake"
```

### Adding New Workflow Engines

To add a new workflow engine:

1. Create a new executor class in `app/services/executors/` that extends `SubprocessExecutor`:
```python
from app.services.executors.base import SubprocessExecutor, WorkflowStatus

class MyWorkflowExecutor(SubprocessExecutor):
    def build_command(self, workflow_path, workflow_params, engine_parameters):
        # Build command line arguments
        return ["myengine", "--workflow", workflow_path]

    def get_status(self, logs: str) -> WorkflowStatus:
        # Parse logs to extract state
        return WorkflowStatus(
            workflow_state=State.COMPLETE,
            task_ids=[]
        )
```

2. Create a new engine class in `app/services/engines/` that extends `WorkflowEngine`:
```python
from app.services.engines.base import WorkflowEngine

class MyWorkflowEngine(WorkflowEngine):
    @property
    def name(self) -> str:
        return "myengine"

    async def execute_workflow(self, workflow_url, ...):
        # Implementation
        pass
```

3. Register the engine in `app/dependencies.py`:
```python
from app.services.engines.myengine import MyWorkflowEngine

my_engine = MyWorkflowEngine(config.myengine, config.celery)
workflow_executor.register_engine(my_engine)
```

## 📁 Project Structure

```
app/
├── api/
│   └── v1/
│       ├── __init__.py
│       └── wes.py              # API endpoints
├── repositories/
│   ├── base.py
│   ├── workflow_run_repository.py
│   └── task_repository.py
├── schemas/
│   └── wes.py                  # Pydantic models
├── services/
│   ├── celery_tasks.py         # Celery background tasks
│   ├── workflow_executor.py    # Main service
│   ├── engines/
│   │   ├── base.py
│   │   ├── mock.py
│   │   └── snakemake.py
│   ├── executors/
│   │   ├── base.py
│   │   └── snakemake.py
│   └── monitors/
│       ├── base.py
│       └── file_based.py
├── celery_app.py               # Celery configuration
├── config.py                   # Pydantic settings
├── dependencies.py             # FastAPI dependencies
├── logger.py                   # Custom logger
└── main.py                     # FastAPI app entry point
```

## 🧪 Testing

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=app --cov-report=html

# Run specific test
uv run pytest tests/app/services/test__executor.py::TestWorkflowExecutorService::test_register_engine_success
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
