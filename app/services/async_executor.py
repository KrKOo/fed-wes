"""Async Executor with Persistent Event Loop.

This module provides a thread-safe executor that runs async coroutines
in a persistent background event loop, solving the "Future attached to a
different loop" error when using SQLAlchemy with Celery.
"""

import asyncio
import threading
import time
from typing import TYPE_CHECKING, Any, Self, TypeVar

if TYPE_CHECKING:
    from collections.abc import Coroutine

T = TypeVar("T")


class AsyncExecutor:
    """Executor that runs async coroutines in a persistent background event loop.

    This class solves the event loop mismatch issue when using SQLAlchemy
    async sessions with Celery. Instead of creating a new event loop with
    each asyncio.run() call (which breaks SQLAlchemy's connection pool
    bindings), this executor maintains a single persistent event loop
    running in a background thread.

    Example:
        executor = AsyncExecutor()

        async def my_async_function():
            return await some_async_operation()

        # Run in the persistent loop
        result = executor.run(my_async_function())

    """

    _instance: Self | None = None
    _lock: threading.Lock = threading.Lock()

    def __new__(cls) -> Self:
        """Singleton pattern to ensure only one executor exists."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False  # noqa: SLF001
        return cls._instance

    def __init__(self) -> None:
        """Initialize the executor if not already initialized."""
        if self._initialized:
            return

        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._shutdown: bool = False
        self._initialized: bool = True

    def _ensure_running(self) -> None:
        """Ensure the event loop is running in the background thread."""
        if self._shutdown:
            msg = "AsyncExecutor has been shut down"
            raise RuntimeError(msg)

        if self._loop is not None and self._loop.is_running():
            return

        # If loop exists but is closed, clean it up
        if self._loop is not None and self._loop.is_closed():
            self._loop = None
            self._thread = None

        # Create new loop and thread
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

        # Wait briefly for the loop to start
        while self._loop is not None and not self._loop.is_running():
            time.sleep(0.01)

    def _run_loop(self) -> None:
        """Run the event loop (executes in background thread)."""
        if self._loop is not None:
            asyncio.set_event_loop(self._loop)
            self._loop.run_forever()

    def run(self, coro: Coroutine[Any, Any, T]) -> T:
        """Run an async coroutine in the persistent event loop.

        Args:
            coro: The async coroutine to execute.

        Returns:
            The result of the coroutine.

        Raises:
            RuntimeError: If the executor has been shut down.
            Exception: Any exception raised by the coroutine.

        """
        self._ensure_running()

        if self._loop is None:
            msg = "Event loop is not available"
            raise RuntimeError(msg)

        # Submit the coroutine to the loop and wait for result
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return future.result()

    def shutdown(self) -> None:
        """Shut down the executor and clean up resources.

        This should be called on application shutdown to properly
        close the event loop and join the background thread.
        """
        self._shutdown = True

        if self._loop is not None and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._loop.stop)

        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=5.0)

        if self._loop is not None and not self._loop.is_closed():
            self._loop.close()

        self._loop = None
        self._thread = None
