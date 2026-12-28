"""Regression tests for lifecycle cleanup, use-after-close, and handle leaks."""

import asyncio
import contextlib
import gc
import logging
import threading
import weakref
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import diskcache
import pytest

import ofscraper.__main__  # noqa: F401
import ofscraper.commands.metadata.metadata as meta_cmd
import ofscraper.commands.scraper.actions.download.utils.keyhelpers as keyhelpers
import ofscraper.commands.scraper.actions.download.utils.refresh as refresh_mod
import ofscraper.commands.scraper.actions.utils.globals as common_globals
import ofscraper.main.close.exit as exit_mod
import ofscraper.managers.sessionmanager.sessionmanager as sm_mod
import ofscraper.utils.cache.cache as cache_mod
import ofscraper.utils.logs.classes.handlers.text as text_mod
import ofscraper.utils.logs.stdout as stdout_logs


def test_metadata_process_dicts_cancels_siblings_before_closing_session(monkeypatch):
    events = []

    class FakeSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            events.append("session_closed")

    class FakeLive:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(
        meta_cmd.progress_utils, "setup_live", lambda *_a, **_k: FakeLive()
    )
    monkeypatch.setattr(
        meta_cmd.progress_updater.metadata, "add_overall_task", lambda *_a, **_k: 1
    )
    monkeypatch.setattr(
        meta_cmd.progress_updater.metadata,
        "remove_overall_task",
        lambda *_a, **_k: None,
    )
    monkeypatch.setattr(meta_cmd, "get_max_workers", lambda: 2)
    monkeypatch.setattr(meta_cmd, "setDirectoriesDate", lambda: None)
    monkeypatch.setattr(meta_cmd.cache, "close", lambda: None)
    monkeypatch.setattr(
        meta_cmd.manager,
        "Manager",
        SimpleNamespace(
            session=SimpleNamespace(get_metadata_session=lambda: FakeSession())
        ),
    )

    def fake_init():
        common_globals.thread = ThreadPoolExecutor(max_workers=1)

    monkeypatch.setattr(common_globals, "mainProcessVariableInit", fake_init)

    started = 0

    async def fake_consumer(aws, task1, medialist, lock):
        nonlocal started
        started += 1
        idx = started
        if idx == 1:
            await asyncio.sleep(0.01)
            raise RuntimeError("boom")
        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            events.append("sibling_cancelled")
            raise

    monkeypatch.setattr(meta_cmd, "consumer", fake_consumer)

    async def invoke():
        await meta_cmd.process_dicts("creator", 1, [SimpleNamespace(id=1)])

    with pytest.raises(RuntimeError, match="boom"):
        asyncio.run(invoke())

    assert events == ["sibling_cancelled", "session_closed"]


def test_session_manager_can_be_reentered_after_exit(monkeypatch):
    monkeypatch.setattr(
        sm_mod.settings,
        "get_settings",
        lambda: SimpleNamespace(ssl_verify="default", proxy=None, download_limit=0),
    )
    monkeypatch.setattr(sm_mod.time, "sleep", lambda _s: None)

    async def go():
        sm = sm_mod.sessionManager()
        async with sm:
            first = sm._session
            assert first is not None and not first.closed
        assert sm._session is None
        assert first.closed
        async with sm:
            second = sm._session
            assert second is not None and not second.closed and second is not first
        assert sm._session is None
        assert second.closed

    asyncio.run(go())

    sm_sync = sm_mod.sessionManager()
    with sm_sync:
        first_sync = sm_sync._session
        assert first_sync is not None and not first_sync.is_closed
    assert sm_sync._session is None
    assert first_sync.is_closed
    with sm_sync:
        second_sync = sm_sync._session
        assert second_sync is not None and not second_sync.is_closed
        assert second_sync is not first_sync
    assert sm_sync._session is None
    assert second_sync.is_closed


def test_key_helper_manual_closes_cdm_session_on_error(tmp_path, monkeypatch):
    closed_sessions = []

    class FakeCdm:
        def open(self):
            return b"sid"

        def get_license_challenge(self, sid, pssh):
            return b"challenge"

        def close(self, sid):
            closed_sessions.append(sid)

    class FailingSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        @contextlib.asynccontextmanager
        async def requests_async(self, **_k):
            raise RuntimeError("network failed")
            yield  # pragma: no cover

    monkeypatch.setattr(
        keyhelpers.settings,
        "get_settings",
        lambda: SimpleNamespace(
            private_key=str(tmp_path / "pk.pem"),
            client_id=str(tmp_path / "cid.bin"),
            command="main",
        ),
    )
    monkeypatch.setattr(keyhelpers, "PSSH", lambda p: p)
    monkeypatch.setattr(keyhelpers, "load_device", lambda *_a, **_k: SimpleNamespace())
    monkeypatch.setattr(keyhelpers.Cdm, "from_device", lambda _d: FakeCdm())
    monkeypatch.setattr(
        keyhelpers.manager,
        "Manager",
        SimpleNamespace(
            session=SimpleNamespace(get_cdm_session_manual=lambda: FailingSession())
        ),
    )
    fake_log = SimpleNamespace(
        debug=lambda *_a, **_k: None,
        traceback_=lambda *_a, **_k: None,
    )
    monkeypatch.setattr(keyhelpers, "log", fake_log, raising=False)
    monkeypatch.setattr(common_globals, "log", fake_log, raising=False)

    with pytest.raises(RuntimeError, match="network failed"):
        asyncio.run(keyhelpers.key_helper_manual(None, "pssh", "https://lic", 1))
    assert closed_sessions == [b"sid"]


def test_cache_touch_on_worker_thread_closes_its_connection(tmp_path, monkeypatch):
    monkeypatch.setattr(
        cache_mod.settings,
        "get_settings",
        lambda: SimpleNamespace(cached_disabled=False),
    )
    monkeypatch.setattr(cache_mod.common_paths, "getcachepath", lambda: str(tmp_path))
    monkeypatch.setattr(cache_mod.data, "get_cache_mode", lambda: diskcache.Disk)
    monkeypatch.setattr(cache_mod, "cache", None)
    monkeypatch.setattr(cache_mod, "_cache_settings", None)
    cache_mod.set("k", "v", expire=60)
    left_open = []

    def worker():
        cache_mod.touch("k", expire=120)
        left_open.append(getattr(cache_mod.cache._local, "con", None))

    t = threading.Thread(target=worker)
    t.start()
    t.join()
    assert left_open == [None]
    cache_mod.invalidate()


def test_story_locks_use_weak_key_dictionary():
    assert isinstance(refresh_mod._story_locks, weakref.WeakKeyDictionary)
    loop = asyncio.new_event_loop()
    refresh_mod._story_locks[loop] = {("1", "stories"): asyncio.Lock()}
    assert loop in refresh_mod._story_locks
    loop.close()
    del loop
    gc.collect()
    assert len(refresh_mod._story_locks) == 0


def test_add_stdout_handler_closes_replaced_handlers(monkeypatch):
    closed = []

    class TrackingHandler(logging.Handler):
        def emit(self, record):
            pass

        def close(self):
            closed.append(self)
            super().close()

    monkeypatch.setattr(
        stdout_logs.settings,
        "get_settings",
        lambda: SimpleNamespace(output_level="INFO"),
    )
    log = logging.getLogger("test_stdout_handler_close")
    h1 = TrackingHandler()
    log.addHandler(h1)
    stdout_logs.add_stdout_handler(log, clear=True)
    assert h1 in closed
    for h in list(log.handlers):
        h.close()
    log.handlers.clear()


def test_forced_shutdown_flushes_logs(monkeypatch):
    called = []
    monkeypatch.setattr(exit_mod, "restoreConsole", lambda: called.append("console"))
    monkeypatch.setattr(exit_mod.time, "sleep", lambda _s: None)
    monkeypatch.setattr(
        exit_mod.close_log, "gracefulClose", lambda: called.append("logs")
    )
    monkeypatch.setattr(
        exit_mod, "closeThreadExecutor", lambda: called.append("thread")
    )
    monkeypatch.setattr(exit_mod, "closeCache", lambda: called.append("cache"))
    exit_mod.forcedShutDown()
    assert called == ["console", "logs", "thread", "cache"]


def test_text_handler_marshals_writes_from_worker_thread():
    dispatched = []
    widget = SimpleNamespace(
        is_attached=True,
        write=lambda msg: dispatched.append(("write", msg)),
        app=SimpleNamespace(
            is_running=True,
            _thread_id=threading.get_ident(),
            call_from_thread=lambda fn, *args: (
                dispatched.append(("marshaled", True)),
                fn(*args),
            ),
        ),
    )
    handler = text_mod.TextHandler()
    handler.widget = widget

    def worker():
        handler.emit(
            logging.LogRecord("shared", logging.INFO, __file__, 1, "hello", None, None)
        )

    t = threading.Thread(target=worker)
    t.start()
    t.join()
    assert dispatched == [("marshaled", True), ("write", "hello")]
