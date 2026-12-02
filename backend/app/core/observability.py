"""Logs, traces and the `@observed` decorator.

Three tools work together here:

- **structlog** writes the logs. Every log line is one JSON object, so it can be
  searched and filtered (e.g. "all errors of the Kraken client today").
- **OpenTelemetry** records *spans*: a span is "this function started at T and
  took N ms". Spans nest, so one engine cycle becomes a tree of steps
  (signal -> risk -> sizing -> execution) with the time spent in each.
  For now spans are only printed to the console when `OTEL_CONSOLE=true`;
  later they can be sent to a viewer (Grafana, Jaeger...) without code changes.
- **correlation id**: one id per API request or engine cycle, attached to every
  log line written inside it, so all the lines of one cycle can be found together.

How to use it:

- call `configure_observability()` once, when the API or the engine starts;
- put `@observed` on important methods (services, engine layers, clients);
  `level="info"` for the ones whose success must always be visible (jobs, imports, admin actions);
- inside an observed function, `add_result(candles=...)` adds results to its final log line;
- wrap a request or an engine cycle in `with correlation_scope():`.
"""

from __future__ import annotations

import functools
import inspect
import logging
import sys
import time
import uuid
from collections.abc import Awaitable, Callable, Generator, MutableMapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, Literal, cast, overload

import structlog
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor
from opentelemetry.trace import Status, StatusCode

from app.core.errors import AppError

_TRACER_NAME = "trader_slave"

Logger = structlog.stdlib.BoundLogger
# Level of the "operation.ok" line; failures are always WARNING (expected errors) or ERROR.
SuccessLevel = Literal["debug", "info"]

_is_console_exporter_added = False


# --- Setup -----------------------------------------------------------------------------------------


def configure_observability(*, level: str = "INFO", json_logs: bool = True, otel_console: bool = False) -> None:
    """Configures structlog and OpenTelemetry. Safe to call more than once.

    Args:
        level: Minimum log level, e.g. "INFO" or "warning".
        json_logs: One JSON object per line (server) instead of colored text (local terminal).
        otel_console: Also print the OpenTelemetry spans to the console.
    """
    _configure_logging(level.upper(), json_logs)
    _configure_tracing(otel_console)


def get_logger(name: str | None = None) -> Logger:
    return cast(Logger, structlog.get_logger(name))


def _configure_logging(level: str, json_logs: bool) -> None:
    logging.basicConfig(format="%(message)s", stream=sys.stdout, level=level, force=True)
    renderer = structlog.processors.JSONRenderer() if json_logs else structlog.dev.ConsoleRenderer()
    structlog.configure(
        # Each log line goes through these steps, in order, before being printed.
        processors=[
            structlog.contextvars.merge_contextvars,  # adds correlation_id and other bound fields
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _add_trace_ids,  # links the log line to the current span
            structlog.processors.format_exc_info,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelName(level)),
        cache_logger_on_first_use=False,
    )


def _configure_tracing(otel_console: bool) -> None:
    # OpenTelemetry accepts the global provider only once: it is created on the first call and reused afterwards.
    global _is_console_exporter_added
    provider = trace.get_tracer_provider()
    if not isinstance(provider, TracerProvider):
        provider = TracerProvider()
        trace.set_tracer_provider(provider)
    if otel_console and not _is_console_exporter_added:
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
        _is_console_exporter_added = True


def _add_trace_ids(_: Any, __: str, event: MutableMapping[str, Any]) -> MutableMapping[str, Any]:
    """structlog step: adds the ids of the current span, if there is one."""
    span_context = trace.get_current_span().get_span_context()
    if span_context.is_valid:
        event["trace_id"] = format(span_context.trace_id, "032x")
        event["span_id"] = format(span_context.span_id, "016x")
    return event


# --- Correlation id --------------------------------------------------------------------------------


@contextmanager
def correlation_scope(correlation_id: str | None = None, **extra: Any) -> Generator[str, None, None]:
    """Attaches an id (and any extra fields) to every log line written inside the block."""
    scope_id = correlation_id or uuid.uuid4().hex
    with structlog.contextvars.bound_contextvars(correlation_id=scope_id, **extra):
        yield scope_id


# --- @observed -------------------------------------------------------------------------------------


@overload
def observed[**P, R](func: Callable[P, R], /) -> Callable[P, R]: ...
@overload
def observed[**P, R](
    *, name: str | None = None, fields: Sequence[str] = (), level: SuccessLevel = "debug"
) -> Callable[[Callable[P, R]], Callable[P, R]]: ...


def observed[**P, R](
    func: Callable[P, R] | None = None, /, *, name: str | None = None, fields: Sequence[str] = (), level: SuccessLevel = "debug"
) -> Callable[P, R] | Callable[[Callable[P, R]], Callable[P, R]]:
    """Makes a function or method observable, sync or async.

    Each call opens a span and writes one log line with duration and outcome.
    Usage: `@observed`, `@observed(name="kraken.fetch_candles")` or `@observed(fields=["symbol", "timeframe"])`.

    Args:
        func: The decorated function, when used as a bare `@observed`.
        name: Operation name in logs and spans; the function's qualified name by default.
        fields: Arguments to add to the log line and the span. Only the ones listed are written,
            so keys and passwords never end up in the logs by mistake.
        level: Level of the success line: "info" for operations that must always be visible, "debug" otherwise.

    Raises:
        TypeError: A name in `fields` is not a parameter of the function.
    """

    def decorate(fn: Callable[P, R]) -> Callable[P, R]:
        operation = name or fn.__qualname__
        pick_fields = _field_picker(fn, operation, fields)
        call_log = _CallLog(get_logger(fn.__module__), level)
        if inspect.iscoroutinefunction(fn):
            return cast(Callable[P, R], _wrap_async(fn, operation, call_log, pick_fields))
        return _wrap_sync(fn, operation, call_log, pick_fields)

    return decorate(func) if func is not None else decorate


def add_result(**values: Any) -> None:
    """Adds results (e.g. candles written) to the success line of the observed call running now.

    Outside an observed call it does nothing.
    """
    results = _current_results.get()
    if results is not None:
        results.update(values)


_FieldPicker = Callable[[tuple[Any, ...], dict[str, Any]], dict[str, Any]]
# Results of the innermost observed call; each call sets its own dict and restores the previous one at the end.
_current_results: ContextVar[dict[str, Any] | None] = ContextVar("observed_results", default=None)


@dataclass(frozen=True, slots=True)
class _CallLog:
    """Where an observed function logs and at which level it logs a success."""

    log: Logger
    level: SuccessLevel


@dataclass(frozen=True, slots=True)
class _Call:
    """One observed call: what runs and when it started."""

    operation: str
    started_at: float

    @property
    def elapsed_ms(self) -> float:
        return round((time.perf_counter() - self.started_at) * 1000, 3)


def _field_picker(fn: Callable[..., Any], operation: str, fields: Sequence[str]) -> _FieldPicker:
    """Returns a function that extracts the listed arguments of one call, by parameter name."""
    signature = inspect.signature(fn)
    unknown_fields = set(fields) - set(signature.parameters)
    if unknown_fields:
        raise TypeError(f"@observed on {operation}: unknown fields {sorted(unknown_fields)}")

    def pick(args: tuple[Any, ...], kwargs: dict[str, Any]) -> dict[str, Any]:
        if not fields:
            return {}
        bound = signature.bind(*args, **kwargs)
        bound.apply_defaults()
        return {field_name: bound.arguments[field_name] for field_name in fields}

    return pick


def _wrap_async[**P](
    fn: Callable[P, Awaitable[Any]], operation: str, call_log: _CallLog, pick_fields: _FieldPicker
) -> Callable[P, Awaitable[Any]]:
    @functools.wraps(fn)
    async def async_wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
        with _observe(operation, call_log, pick_fields(args, kwargs)):
            return await fn(*args, **kwargs)

    return async_wrapper


def _wrap_sync[**P, R](fn: Callable[P, R], operation: str, call_log: _CallLog, pick_fields: _FieldPicker) -> Callable[P, R]:
    @functools.wraps(fn)
    def sync_wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        with _observe(operation, call_log, pick_fields(args, kwargs)):
            return fn(*args, **kwargs)

    return sync_wrapper


@contextmanager
def _observe(operation: str, call_log: _CallLog, extra: dict[str, Any]) -> Generator[None, None, None]:
    """The shared part of `@observed`: span, timing and the final log line."""
    with trace.get_tracer(_TRACER_NAME).start_as_current_span(operation) as span:
        for key, value in extra.items():
            span.set_attribute(f"arg.{key}", str(value))
        log = call_log.log.bind(**{key: str(value) for key, value in extra.items()})
        call = _Call(operation, time.perf_counter())
        results: dict[str, Any] = {}
        token = _current_results.set(results)
        try:
            yield
        except Exception as exc:  # logged and re-raised: @observed never swallows an error
            _log_failure(log, span, call, exc)
            raise
        finally:
            _current_results.reset(token)
        log_success = log.info if call_log.level == "info" else log.debug
        log_success("operation.ok", operation=operation, duration_ms=call.elapsed_ms, outcome="ok", **results)


def _log_failure(log: Logger, span: trace.Span, call: _Call, exc: Exception) -> None:
    span.record_exception(exc)
    span.set_status(Status(StatusCode.ERROR, str(exc)))
    log_fields: dict[str, Any] = {
        "operation": call.operation,
        "duration_ms": call.elapsed_ms,
        "outcome": "error",
        "error_type": type(exc).__name__,
    }
    if isinstance(exc, AppError):
        # Expected errors (AppError) are warnings; unexpected ones are errors with a stack trace.
        span.set_attribute("error.code", exc.code)
        log.warning("operation.failed", **log_fields, error_code=exc.code, error=exc.message)
    else:
        log.error("operation.failed", **log_fields, exc_info=exc)
