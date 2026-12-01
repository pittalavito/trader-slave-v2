"""Starting async entry points (API worker, engine, Alembic) the same way on every OS."""

import asyncio
import signal
import sys
from collections.abc import Coroutine
from typing import Any


def run_async[T](main: Coroutine[Any, Any, T]) -> T:
    """`asyncio.run`, with the event loop psycopg needs on Windows.

    The default Windows loop (Proactor) is not supported by psycopg in async mode,
    so on Windows we use the Selector loop instead.
    """
    if sys.platform == "win32":
        return asyncio.run(main, loop_factory=asyncio.SelectorEventLoop)
    return asyncio.run(main)


def stop_event_on_signals() -> asyncio.Event:
    """An event set on SIGTERM or SIGINT (Ctrl+C), so a long-running process can stop cleanly. Call it inside the loop."""
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stop.set)
        except NotImplementedError:
            # Windows has no add_signal_handler: fall back to a plain signal handler.
            signal.signal(sig, lambda *_: loop.call_soon_threadsafe(stop.set))
    return stop
