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

#### Option 1: Worker and Beat in Same Process (Recommended for Development)

```bash
# Start Celery worker with Beat scheduler enabled
celery -A app.celery_app worker --beat --loglevel=info

# Start FastAPI application in another terminal
uvicorn app.main:app --reload
```

This single command starts both the Celery worker and the Celery Beat scheduler in one process. The Beat scheduler will automatically trigger the `monitor_workflows` task at the configured interval.

#### Option 2: Separate Processes (Recommended for Production)

```bash
# Terminal 1: Start Celery worker
celery -A app.celery_app worker --loglevel=info

# Terminal 2: Start Celery Beat scheduler
celery -A app.celery_app beat --loglevel=info

# Terminal 3: Start FastAPI application
uvicorn app.main:app --reload
```

#### Option 3: Disable Celery Beat (Manual Monitoring Only)

If you want to disable automatic periodic monitoring, set `PROCESS_MONITOR_CELERY_BEAT_ENABLED=false` in your `.env.local` file:

```bash
# .env.local
PROCESS_MONITOR_CELERY_BEAT_ENABLED=false
```

Then start just the worker:

```bash
celery -A app.celery_app worker --loglevel=info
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
uv run pytest tests/tools/test__logger.py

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

### Celery Configuration

Celery settings can be configured via environment variables in `.env.local`:

```bash
# Celery Configuration
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
CELERY_TASK_TRACK_STARTED=true
CELERY_TASK_TIME_LIMIT=86400  # 24 hours
CELERY_TASK_SOFT_TIME_LIMIT=82800  # 23 hours
```

### Workflow Engines

The service supports multiple workflow engines:

- **Mock**: A mock engine for testing (default)
- **Snakemake**: Executes Snakemake workflows via Celery workers

To enable the Snakemake engine, ensure Snakemake is installed:

```bash
uv add snakemake
```

## 🏗️ Architecture

The service uses a modular architecture with:

- **Workflow Engines**: Pluggable implementations for different workflow systems
- **Subprocess Executors**: Abstraction layer for running workflow engines as subprocesses
- **Celery Workers**: Asynchronous task execution for long-running workflows
- **Redis**: Message broker and result backend for Celery
- **Process Monitoring**: Real-time monitoring of running workflows via log file polling

### Process Monitoring

The system includes a comprehensive process monitoring system that tracks running workflows in real-time:

#### Key Components

1. **ProcessMonitor Base Class** (`app/services/monitors/base.py`):
   - Abstract interface for monitoring implementations
   - Defines methods for monitoring workflows, getting state, and managing monitoring lifecycle

2. **FileBasedProcessMonitor** (`app/services/monitors/file_based.py`):
   - Polls log files at configurable intervals (default: 30 seconds)
   - Parses log output to extract workflow state, task information, and outputs
   - Updates repositories with real-time state information

3. **Repository Layer** (`app/repositories/`):
   - `WorkflowRunRepository`: Stores workflow run state and metadata
   - `TaskRepository`: Stores task state and execution details
   - In-memory storage with potential for Redis/database backends

4. **Celery Periodic Tasks** (`app/services/celery_tasks.py`):
   - `monitor_workflows`: Polls all monitored workflows periodically
   - `start_monitoring`: Starts monitoring a specific workflow run
   - `stop_monitoring`: Stops monitoring a workflow run

#### How It Works

1. When a workflow is executed, logs are written to a file in real-time
2. The process monitor periodically reads the log file and parses it for state changes
3. Parsed state and task information are stored in repositories
4. API endpoints retrieve state from repositories instead of waiting for workflow completion
5. Monitoring continues until the workflow reaches a terminal state

#### Configuration

Process monitoring can be configured via environment variables:

```bash
# Process Monitoring Configuration
PROCESS_MONITOR_ENABLED=true
PROCESS_MONITOR_POLLING_INTERVAL=30  # seconds - how often monitor polls log files
PROCESS_MONITOR_LOG_DIR=/tmp/wes_logs
PROCESS_MONITOR_CELERY_BEAT_ENABLED=true  # enable/disable periodic monitoring
PROCESS_MONITOR_CELERY_BEAT_SCHEDULE=30  # seconds - how often Beat triggers monitor_workflows
```

**Configuration Settings Explained:**

- **`PROCESS_MONITOR_POLLING_INTERVAL`**: Controls how frequently the `FileBasedProcessMonitor` polls log files when actively monitoring workflows. This is used when the monitor reads log files to extract workflow state and task information.

- **`PROCESS_MONITOR_CELERY_BEAT_ENABLED`**: Enables or disables the Celery Beat scheduler. When enabled, Celery Beat will automatically trigger the `monitor_workflows` task at the configured interval. When disabled, monitoring must be triggered manually.

- **`PROCESS_MONITOR_CELERY_BEAT_SCHEDULE`**: Controls how often Celery Beat triggers the `monitor_workflows` task. This task polls all monitored workflows and updates their state in the repositories.

**How Celery Beat Works:**

1. Celery Beat runs as a scheduler that periodically sends the `monitor_workflows` task to the message broker (Redis)
2. The Celery worker picks up the task from the broker and executes it
3. The `monitor_workflows` task calls `FileBasedProcessMonitor.poll_all_monitored()`
4. The monitor reads log files and updates the repositories with workflow state

When running with `--beat`, both the scheduler and worker can run in the same process, sharing the same Celery instance.

### Adding New Workflow Engines

To add a new workflow engine:

1. Create a new executor class in `app/services/executors/` that extends `SubprocessExecutor`
2. Implement `build_command()` and `parse_log_line()` methods
3. Create a new engine class in `app/services/engines/` that extends `WorkflowEngine`
4. Register the engine in `app/dependencies.py`

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
