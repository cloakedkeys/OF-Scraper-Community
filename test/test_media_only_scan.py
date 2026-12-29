"""Opt-in OnlyFans media-only list scans (/posts/medias and /chats/{id}/media/) (#1254)."""

import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace

import arrow
import pytest

import ofscraper.data.api.archive as archive
import ofscraper.data.api.common.incomplete as incomplete
import ofscraper.data.api.common.media_only as media_only
import ofscraper.data.api.messages as messages
import ofscraper.data.api.timeline as timeline
import ofscraper.utils.of_env.of_env as of_env


@pytest.fixture
def env_flag(monkeypatch):
    state = {"MEDIA_ONLY_SCAN": False}
    real = of_env.getattr
    monkeypatch.setattr(
        of_env,
        "getattr",
        lambda key, default=None: state.get(key, real(key, default)),
    )
    return state


def test_media_only_enabled_requires_opt_in_and_no_text_saving(env_flag, patch_settings):
    patch_settings(text=False, text_only=False)
    assert media_only.enabled() is False

    env_flag["MEDIA_ONLY_SCAN"] = True
    assert media_only.enabled() is True

    patch_settings(text=True, text_only=False)
    assert media_only.enabled() is False

    patch_settings(text=False, text_only=True)
    assert media_only.enabled() is False


def _post(post_id, ts):
    return {
        "id": post_id,
        "responseType": "post",
        "postedAt": arrow.get(ts).isoformat(),
        "postedAtPrecise": f"{ts:.6f}",
        "isOpened": True,
        "media": [{"id": post_id * 10, "type": "photo", "canView": True, "files": {}, "videoSources": {}, "duration": 0, "createdAt": None}],
    }


def _message(msg_id, ts):
    return {
        "id": msg_id,
        "responseType": "message",
        "createdAt": arrow.get(ts).isoformat(),
        "text": "",
        "price": 0,
        "isOpened": True,
        "isFromQueue": False,
        "fromUser": {"id": 42},
        "media": [{"id": msg_id * 10, "type": "photo", "canView": True, "files": {}, "videoSources": {}, "duration": 0, "createdAt": None}],
    }


def test_timeline_uses_posts_medias_skips_ghosts_and_stops_at_chunk_end(
    env_flag, patch_settings, monkeypatch
):
    env_flag["MEDIA_ONLY_SCAN"] = True
    patch_settings(text=False, text_only=False, before=None)

    urls = []
    deleted_calls = []

    async def record_deleted(**kwargs):
        deleted_calls.append(kwargs)

    monkeypatch.setattr(timeline, "mark_post_as_deleted", record_deleted)

    pages = [
        {"list": [_post(10, 1000.0), _post(20, 2000.0)], "hasMore": True},
        {"list": [_post(30, 3000.0)], "hasMore": True},
        {"list": [_post(40, 4000.0)], "hasMore": False},
    ]

    @asynccontextmanager
    async def respond(url=None, **kwargs):
        urls.append(url)
        payload = pages.pop(0)

        async def body():
            return payload

        yield SimpleNamespace(status=200, json_=body)

    # Cached chunk includes a text-only post (id=15 at ts=1500.0) that is absent
    # from /posts/medias, plus the chunk's tail at ts=3000.0.
    required_posts = [
        {"post_id": 15, "timestamp": 1500.0},
        {"post_id": 30, "timestamp": 3000.0},
    ]

    async def go():
        batches = []
        async for batch in timeline.scrape_timeline_posts(
            SimpleNamespace(requests_async=respond),
            model_id=99,
            username="a_creator",
            required_posts=required_posts,
            is_last_chunk=False,
        ):
            batches.extend(batch)
        return batches

    got = asyncio.run(go())
    assert [p["id"] for p in got] == [10, 20, 30]
    assert len(urls) == 2
    assert "/users/99/posts/medias?" in urls[0]
    assert "/users/99/posts/medias?" in urls[1]
    assert "afterPublishTime=2000.0" in urls[1]
    # Saved text-only post 15 must NOT be flagged as deleted
    assert deleted_calls == []


def test_timeline_falls_back_to_full_posts_when_text_enabled_and_archive_unchanged(
    env_flag, patch_settings
):
    env_flag["MEDIA_ONLY_SCAN"] = True
    patch_settings(text=True, text_only=False, before=None)

    urls = []

    @asynccontextmanager
    async def respond(url=None, **kwargs):
        urls.append(url)

        async def body():
            return {"list": [_post(1, 1000.0)], "hasMore": False}

        yield SimpleNamespace(status=200, json_=body)

    async def go():
        async for _ in timeline.scrape_timeline_posts(
            SimpleNamespace(requests_async=respond), model_id=99, username="a_creator"
        ):
            pass
        patch_settings(text=False, text_only=False, before=None)
        async for _ in archive.scrape_archived_posts(
            SimpleNamespace(requests_async=respond), model_id=99, username="a_creator"
        ):
            pass

    asyncio.run(go())
    assert "/users/99/posts?" in urls[0]
    assert "/posts/medias" not in urls[0]
    assert "/users/99/posts/archived?" in urls[1]


def test_messages_media_only_pages_by_next_last_id_filters_bounds_and_skips_ghosts(
    env_flag, patch_settings, monkeypatch
):
    env_flag["MEDIA_ONLY_SCAN"] = True
    patch_settings(text=False, text_only=False, before=arrow.get(3500.0), post_id=None)

    urls = []
    deleted_calls = []

    async def record_deleted(**kwargs):
        deleted_calls.append(kwargs)

    monkeypatch.setattr(messages, "mark_message_as_deleted", record_deleted)
    monkeypatch.setattr(
        messages,
        "get_split_array",
        lambda *a, **k: pytest.fail("media-only message scan must not chunk by DB message IDs"),
    )
    monkeypatch.setattr(messages, "get_after", lambda *a, **k: asyncio.sleep(0, 1500.0))
    monkeypatch.setattr(messages, "update_check", lambda *a, **k: None)
    monkeypatch.setattr(incomplete, "start_scan", lambda m, api, after: after)
    monkeypatch.setattr(incomplete, "save_scan", lambda *a, **k: None)

    pages = [
        # Page 1: msg 400 is above `before` (3500), msg 300 is in range;
        # nextLastId is an opaque cursor different from msg id 300.
        {
            "list": [_message(400, 4000.0), _message(300, 3000.0)],
            "hasMore": True,
            "nextLastId": "opaque-cursor-1",
        },
        # Page 2: msg 200 is in range, msg 100 is below `after` (1500) -> stop!
        {
            "list": [_message(200, 2000.0), _message(100, 1000.0)],
            "hasMore": True,
            "nextLastId": "opaque-cursor-2",
        },
    ]

    @asynccontextmanager
    async def respond(url=None, **kwargs):
        urls.append(url)
        payload = pages.pop(0)

        async def body():
            return payload

        yield SimpleNamespace(status=200, json_=body)

    got = messages.get_messages(
        model_id=77, username="a_creator", c=SimpleNamespace(requests_async=respond)
    )
    assert [m["id"] for m in got] == [300, 200]
    assert len(urls) == 2
    assert "/chats/77/media/?" in urls[0] and "last_id=" not in urls[0]
    assert "/chats/77/media/?" in urls[1] and "last_id=opaque-cursor-1" in urls[1]
    assert deleted_calls == []


def test_messages_media_only_marks_incomplete_when_next_last_id_missing(
    env_flag, patch_settings, monkeypatch
):
    env_flag["MEDIA_ONLY_SCAN"] = True
    patch_settings(text=False, text_only=False, before=None)

    marked = []
    monkeypatch.setattr(
        incomplete, "mark_incomplete", lambda m, api, reason: marked.append((m, api, reason))
    )

    @asynccontextmanager
    async def respond(url=None, **kwargs):
        async def body():
            return {"list": [_message(10, 2000.0)], "hasMore": True, "nextLastId": None}

        yield SimpleNamespace(status=200, json_=body)

    async def go():
        out = []
        async for batch in messages.scrape_messages(
            SimpleNamespace(requests_async=respond),
            model_id=77,
            username="a_creator",
            is_last_chunk=True,
            after=0,
            media_only=True,
        ):
            out.extend(batch)
        return out

    got = asyncio.run(go())
    assert [m["id"] for m in got] == [10]
    assert marked == [(77, "Messages", "page cursor did not advance")]
