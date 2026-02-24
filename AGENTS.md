# PROJECT KNOWLEDGE BASE

**Generated:** 2026-02-24
**Commit:** fcf2474
**Branch:** features/celery-snakemake-execution

## OVERVIEW
GA4GH Workflow Execution Service (WES) API implementation using FastAPI, Celery, SQLAlchemy 2.0 (asyncpg), and Pydantic. Supports Snakemake workflow engine with TES (Task Execution Service) backend.

## STRUCTURE
```
.
├── app/                    # Main application code
│   ├── api/v1/            # FastAPI WES API endpoints
│   ├── services/          # Business logic (executors, monitors, engines)
│   ├── repositories/      # Data access layer (CRUD patterns)
│   ├── models/            # SQLAlchemy ORM models
│   ├── schemas/           # Pydantic models
│   ├── database/          # DB session and engine config
│   ├── celery_app.py      # Celery worker configuration
│   ├── config.py          # Pydantic settings
│   └── main.py            # FastAPI entry point
├── tests/                 # pytest test suite
├── .github/workflows/     # CI/CD (format, lint, test, docker)
└── pyproject.toml         # uv-based dependency management
```

## WHERE TO LOOK
| Task | Location | Notes |
|------|----------|-------|
| Add workflow engine | `app/services/engines/` | Extend `WorkflowEngine` base class |
| Add subprocess executor | `app/services/executors/` | Extend `SubprocessExecutor` |
| Add monitor | `app/services/monitors/` | Extend `ProcessMonitor` |
| Add API endpoint | `app/api/v1/wes.py` | Follow existing patterns |
| Add repository | `app/repositories/` | Use `CRUDRepository` base |
| Add model | `app/models/` | SQLAlchemy 2.0 style, no string refs |
| Celery tasks | `app/services/celery_tasks.py` | Use `AsyncExecutor`, not `asyncio.run()` |
| Async DB operations | `app/services/async_executor.py` | Persistent event loop for Celery |

## CODE MAP

| Symbol | Type | Location | Role |
|--------|------|----------|------|
| `WorkflowExecutorService` | class | `app/services/workflow_executor.py` | Orchestrates workflow execution |
| `SubprocessExecutor` | class | `app/services/executors/base.py` | Base for subprocess-based engines |
| `SnakemakeSubprocessExecutor` | class | `app/services/executors/snakemake.py` | Snakemake execution |
| `FileToRepositoryProcessMonitor` | class | `app/services/monitors/file_based.py` | Log file monitoring |
| `CRUDRepository` | class | `app/repositories/crud_factory.py` | Generic CRUD operations |
| `AsyncExecutor` | class | `app/services/async_executor.py` | Persistent event loop executor |
| `execute_subprocess_task` | func | `app/services/celery_tasks.py` | Celery task entry |
| `Settings` | class | `app/config.py` | Pydantic configuration |

## CONVENTIONS

### Naming
- **Files**: Double underscore prefix for private modules (`test__*.py`, `*_repo.py`)
- **Repositories**: `*Repository` (WorkflowRunRepository) and `*Repo` shorthand alias
- **Abstract bases**: `Base*` (Base, CRUDRepository)
- **Private attrs**: Leading underscore (`_session`, `_lock`)

### Type Annotations
- **Strict**: Use explicit types; avoid `Any` unless necessary (ruff flag)
- **Async**: Explicit `async def` with `Awaitable[T]` return types
- **TYPE_CHECKING**: Import heavy types under `if TYPE_CHECKING:` guard

### Error Handling
- **Repository layer**: Raise custom exceptions (`NotFoundError`, `DuplicateError`)
- **Service layer**: Catch and transform to HTTP exceptions
- **Celery tasks**: Let exceptions propagate for retry logic

### Async Patterns
- **Database**: SQLAlchemy 2.0 async with `async_sessionmaker`
- **Celery sync→async**: Use `AsyncExecutor.run()` NOT `asyncio.run()`
- **File I/O**: Use `asyncio.to_thread()` for blocking operations

### Database
- **Engine**: Module-level singleton in `session.py`
- **Sessions**: Factory pattern (`AsyncSessionLocal`), never global sessions
- **Repositories**: Receive session via constructor, use context managers

## ANTI-PATTERNS (FORBIDDEN)

- **NEVER** use `asyncio.run()` in Celery tasks (breaks SQLAlchemy pool)
- **NEVER** commit `.env` files with secrets
- **NEVER** use `print()` for logging (use `structlog` via `app.logger`)
- **NEVER** create DB engine per request (use singleton)
- **NEVER** store sessions in global/module variables
- **AVOID** `Any` type (ruff will flag)

## UNIQUE STYLES

### Async Executor Pattern
For Celery tasks using async code:
```python
# app/services/celery_tasks.py
_ASYNC_EXECUTOR = AsyncExecutor()

@celery_app.task
def my_task():
    _ASYNC_EXECUTOR.run(async_function())  # Correct
    # asyncio.run(async_function())        # WRONG - breaks SQLAlchemy
```

### Repository Pattern
```python
# Repository with session factory injection
class WorkflowRunRepository(CRUDRepository):
    def __init__(self, session: AsyncSession):
        super().__init__(session, WorkflowRun)

# Usage in async context
async with AsyncSessionLocal() as session:
    repo = WorkflowRunRepository(session)
    await repo.get(run_id)
```

### Monitor Pattern
```python
async with AsyncSessionLocal() as session:
    monitor = _get_monitor_for_run(executor, session)
```

## COMMANDS

```bash
# Development
uv sync                    # Install deps
uv run nox -s fmt          # Format with ruff
uv run nox -s lint         # Lint (ruff + ty)
uv run nox -s test         # Run tests with coverage

# Running
uvicorn app.main:app --reload                    # API server
celery -A app.celery_app worker --loglevel=info  # Celery worker

# Pre-commit
uv run pre-commit install
uv run pre-commit run --all-files
```

## NOTES

- **Python 3.13+** required (specified in `.python-version`)
- **uv** for dependency management (not pip/poetry)
- **Redis** required for Celery broker (configured in DevContainer)
- **DevContainer** has Redis pre-configured at `redis://localhost:6379`
- **Coverage**: 75% minimum required
- **Snakemake**: Custom fork with passthrough input mapping support
