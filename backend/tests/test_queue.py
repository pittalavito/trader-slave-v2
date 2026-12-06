"""The shared queue base, exercised on the `jobs` table (it has every add-on: progress and stop)."""

from datetime import timedelta

from pydantic import BaseModel

from app.core.clock import SimulatedClock
from app.core.container import Container
from app.core.queue import ListenerSetup, MessageContext, MessageHandler, MessageType, Progress, QueueListener, QueueStatus, RetryPolicy
from app.modules.jobs.repositories.models.tables import Job
from app.modules.jobs.services.job_service import JOBS_QUEUE, JobService


class Steps(BaseModel):
    steps: int


COUNT = MessageType("count", Steps)


def _listener(container: Container, clock: SimulatedClock, handler: MessageHandler[Steps]) -> QueueListener[Job]:
    return QueueListener(ListenerSetup(container.session_factory, container.settings.database_url, clock), JOBS_QUEUE, [handler])


async def _job(container: Container, job_id: int) -> Job:
    async with container.session_factory() as session:
        return await session.get_one(Job, job_id)


async def test_progress_is_saved_while_running(container: Container, clock: SimulatedClock) -> None:
    async def count(context: MessageContext, payload: Steps) -> None:
        for step in range(1, payload.steps + 1):
            await context.report_progress(Progress(step, payload.steps, f"step {step}", {"items": step * 10}))

    job = await JobService(container.session_factory, clock).submit(COUNT, Steps(steps=3))
    assert await _listener(container, clock, MessageHandler(COUNT, count)).process_pending() == 1

    saved = await _job(container, job.id)
    assert (saved.status, saved.progress_done, saved.progress_total, saved.progress_label) == (QueueStatus.DONE, 3, 3, "step 3")
    assert saved.progress_counts == {"items": 30}
    assert saved.started_at == clock.now()


async def test_failure_is_retried_later_then_marked_failed(container: Container, clock: SimulatedClock) -> None:
    async def broken(context: MessageContext, payload: Steps) -> None:
        raise ConnectionError(f"network down at attempt {context.attempt}")

    job = await JobService(container.session_factory, clock).submit(COUNT, Steps(steps=1))
    listener = _listener(container, clock, MessageHandler(COUNT, broken))

    assert await listener.process_pending() == 1
    saved = await _job(container, job.id)
    assert (saved.status, saved.attempts, saved.run_after) == (QueueStatus.PENDING, 1, clock.now() + timedelta(seconds=30))

    assert await listener.process_pending() == 0  # not before the wait is over
    clock.advance(timedelta(seconds=30))
    assert await listener.process_pending() == 1
    clock.advance(timedelta(seconds=60))  # the second wait is twice as long
    assert await listener.process_pending() == 1

    saved = await _job(container, job.id)
    assert (saved.status, saved.attempts, saved.error) == (QueueStatus.FAILED, 3, "network down at attempt 3")
    assert saved.finished_at == clock.now()


async def test_stop_request_stops_a_running_job_at_the_next_check(container: Container, clock: SimulatedClock) -> None:
    jobs = JobService(container.session_factory, clock)
    done_steps: list[int] = []

    async def count(context: MessageContext, payload: Steps) -> None:
        for step in range(1, payload.steps + 1):
            done_steps.append(step)
            if step == 2:  # someone presses Stop while step 2 runs
                await jobs.request_stop(COUNT, context.message_id)
            await context.check_stop()

    job = await jobs.submit(COUNT, Steps(steps=5))
    await _listener(container, clock, MessageHandler(COUNT, count)).process_pending()

    assert done_steps == [1, 2]
    assert (await _job(container, job.id)).status is QueueStatus.STOPPED


async def test_stop_request_on_a_waiting_job_stops_it_at_once(container: Container, clock: SimulatedClock) -> None:
    jobs = JobService(container.session_factory, clock)
    job = await jobs.submit(COUNT, Steps(steps=1))

    stopped = await jobs.request_stop(COUNT, job.id)

    assert (stopped.status, stopped.finished_at) == (QueueStatus.STOPPED, clock.now())
    assert await _listener(container, clock, MessageHandler(COUNT, _never)).process_pending() == 0


async def test_jobs_left_running_by_a_crash_are_resumed(container: Container, clock: SimulatedClock) -> None:
    job = await JobService(container.session_factory, clock).submit(COUNT, Steps(steps=1))
    async with container.session_factory.begin() as session:
        (await session.get_one(Job, job.id)).status = QueueStatus.RUNNING

    listener = _listener(container, clock, MessageHandler(COUNT, _noop))
    assert await listener.requeue_interrupted() == 1
    assert await listener.process_pending() == 1
    assert (await _job(container, job.id)).status is QueueStatus.DONE


async def test_unknown_kind_fails_without_retry_loops(container: Container, clock: SimulatedClock) -> None:
    job = await JobService(container.session_factory, clock).submit(MessageType("other", Steps), Steps(steps=1))
    listener = _listener(container, clock, MessageHandler(COUNT, _noop))

    for _ in range(JOBS_QUEUE.retry.max_attempts):
        await listener.process_pending()
        clock.advance(timedelta(minutes=5))

    saved = await _job(container, job.id)
    assert (saved.status, saved.error) == (QueueStatus.FAILED, "No handler for message type 'other'")


def test_retry_wait_doubles() -> None:
    policy = RetryPolicy(max_attempts=4, first_delay=timedelta(seconds=10))
    assert [policy.delay_before(attempt) for attempt in (2, 3, 4)] == [timedelta(seconds=s) for s in (10, 20, 40)]


async def _noop(context: MessageContext, payload: Steps) -> None:
    return None


async def _never(context: MessageContext, payload: Steps) -> None:
    raise AssertionError("a stopped job must not run")
