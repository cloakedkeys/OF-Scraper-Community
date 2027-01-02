"""Run app code that starts its own event loop from a Textual screen."""

from __future__ import annotations

import asyncio
import contextvars
import threading
from collections.abc import Callable
from concurrent.futures import Future


def run_outside_event_loop(runner: Callable[[], None]) -> None:
    """Run ``runner`` on its own thread and wait for it.

    InquirerPy's prompts and the functions wrapped with ``run_async.run``
    start an event loop; that can't happen on the TUI's thread while Textual's
    loop is running: a prompt raises, and ``run`` hands back a coroutine
    instead of the result. Anything the runner raises is raised again here.
    """
    done: Future[None] = Future()
    # with the context, so that Esc leaves the prompts (see cancel_scope)
    context = contextvars.copy_context()

    def work() -> None:
        try:
            try:
                context.run(runner)
            finally:
                _close_loop()
        except BaseException as exc:  # noqa: BLE001 - raised again by the waiting thread
            done.set_exception(exc)
        else:
            done.set_result(None)

    # a daemon, so that a second Ctrl+C can quit while it still runs
    thread = threading.Thread(target=work, daemon=True, name="ofscraper-outside-loop")
    thread.start()
    while thread.is_alive():
        # in short waits: Windows doesn't deliver Ctrl+C during a long one
        thread.join(0.1)
    done.result()


def _close_loop() -> None:
    """Close the loop ``run_async.run`` made for this thread, if it made one."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        return
    loop.close()
