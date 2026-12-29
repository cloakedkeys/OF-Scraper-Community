"""curl_cffi browser TLS + HTTP/2 transport tests (#945)."""

import asyncio
import json
import logging
import socket
from types import SimpleNamespace

import pytest
from aiohttp import web

import ofscraper.commands.scraper.actions.utils.globals as common_globals
import ofscraper.managers.sessionmanager.curl_transport as curl_transport
import ofscraper.managers.sessionmanager.refusing as refusing
import ofscraper.managers.sessionmanager.sessionmanager as sm
import ofscraper.utils.of_env.of_env as of_env


@pytest.mark.parametrize(
    "ua, expected",
    [
        (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36",
            "chrome154",
        ),
        (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36 Edg/157.0.0.0",
            "chrome154",
        ),
        (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/101.0.0.0 Safari/537.36 Edg/101.0.0.0",
            "edge101",
        ),
        (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/152.0.0.0 Safari/537.36",
            "chrome152_macos",
        ),
        (
            "Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Mobile Safari/537.36",
            "chrome131_android",
        ),
        (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:162.0) Gecko/20100101 Firefox/162.0",
            "firefox160",
        ),
        (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0",
            "firefox135",
        ),
        (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Safari/605.1.15",
            "safari260",
        ),
        (
            "Mozilla/5.0 (iPhone; CPU iPhone OS 18_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.4 Mobile/15E148 Safari/604.1",
            "safari184_ios",
        ),
        ("", curl_transport.DEFAULT_IMPERSONATE),
        (None, curl_transport.DEFAULT_IMPERSONATE),
    ],
)
def test_impersonate_target_matches_user_agent(ua, expected):
    assert curl_transport.impersonate_target(ua) == expected


def test_resolve_overrides_filters_refused_addresses(monkeypatch):
    refusing.reset()
    try:
        monkeypatch.setattr(
            curl_transport,
            "_getaddrinfo",
            lambda host, port, type=0: [
                (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("198.51.100.1", port)),
                (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("198.51.100.2", port)),
            ],
        )
        assert curl_transport.resolve_overrides("https://cdn2.onlyfans.com/a.jpg") == []
        refusing._refusing["cdn2.onlyfans.com"] = {"198.51.100.1"}
        assert curl_transport.resolve_overrides("https://cdn2.onlyfans.com/a.jpg") == [
            "cdn2.onlyfans.com:443:198.51.100.2"
        ]
        # When every address refused, refusing.without resets and returns all
        refusing._refusing["cdn2.onlyfans.com"] = {"198.51.100.1", "198.51.100.2"}
        assert curl_transport.resolve_overrides("https://cdn2.onlyfans.com/a.jpg") == []
    finally:
        refusing.reset()


@pytest.fixture
def curl_env(monkeypatch, patch_settings):
    patch_settings(download_limit=0, ssl_verify="false", cached_disabled=True, anon=False, site="onlyfans")
    real = of_env.getattr
    monkeypatch.setattr(
        of_env,
        "getattr",
        lambda key, default=None: True if key == "BROWSER_TRANSPORT" else real(key, default),
    )
    monkeypatch.setattr(common_globals, "log", logging.getLogger("test"), raising=False)
    monkeypatch.setattr(
        sm.auth_requests.auth_file,
        "read_auth",
        lambda *a, **k: {
            "sess": "made-up-sess",
            "auth_id": "1",
            "auth_uid": "",
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36",
            "x-bc": "made-up-xbc",
        },
    )
    monkeypatch.setattr(
        sm.auth_requests,
        "create_sign",
        lambda url, headers: headers.update(sign="sig", time="12345"),
    )


def test_session_manager_async_and_sync_over_curl_transport(curl_env):
    seen = []
    evil_port = [0]

    async def handle_json(request):
        seen.append(("json", dict(request.headers)))
        return web.Response(text=json.dumps({"hello": "curl"}), content_type="application/json")

    async def handle_stream(request):
        seen.append(("stream", dict(request.headers)))
        return web.Response(body=b"0123456789abcdef" * 4)

    async def handle_redirect(request):
        raise web.HTTPFound(location=f"http://127.0.0.1:{evil_port[0]}/landed")

    async def handle_landed(request):
        seen.append(("landed", {k.lower(): v for k, v in request.headers.items()}))
        return web.Response(text="ok")

    async def run_all():
        app1 = web.Application()
        app1.router.add_get("/json", handle_json)
        app1.router.add_get("/stream", handle_stream)
        app1.router.add_get("/redir", handle_redirect)
        runner1 = web.AppRunner(app1)
        await runner1.setup()
        site1 = web.TCPSite(runner1, "localhost", 0)
        await site1.start()
        p1 = site1._server.sockets[0].getsockname()[1]

        app2 = web.Application()
        app2.router.add_get("/landed", handle_landed)
        runner2 = web.AppRunner(app2)
        await runner2.setup()
        site2 = web.TCPSite(runner2, "127.0.0.1", 0)
        await site2.start()
        evil_port[0] = site2._server.sockets[0].getsockname()[1]

        try:
            async with sm.sessionManager(retries=1, wait_min=0, wait_max=0) as c:
                assert c._is_curl is True
                async with c.requests_async(url=f"http://localhost:{p1}/json") as r:
                    assert r.status == 200 and r.ok
                    assert r.came_from in ("127.0.0.1", "::1")
                    assert await r.json_() == {"hello": "curl"}

                async with c.requests_async(url=f"http://localhost:{p1}/stream") as r:
                    chunks = [chunk async for chunk in r.iter_chunked(16)]
                    assert b"".join(chunks) == b"0123456789abcdef" * 4
                    assert r.eof() is True

                # Redirect from localhost -> 127.0.0.1 (different host, outside allowlist)
                # must drop login headers (sign, x-bc, app-token) and Cookie!
                async with c.requests_async(
                    url=f"http://localhost:{p1}/redir",
                    actions=[sm.SIGN, sm.COOKIES, sm.HEADERS],
                ) as r:
                    assert r.status == 200
                    assert await r.text_() == "ok"

            # Sync path too (run in thread so the event loop stays free to serve)
            def sync_fetch():
                with sm.sessionManager(retries=1, wait_min=0, wait_max=0) as c:
                    assert c._is_curl is True
                    with c.requests(url=f"http://localhost:{p1}/json") as r:
                        assert r.status == 200 and r.ok
                        return r.json_()

            assert await asyncio.to_thread(sync_fetch) == {"hello": "curl"}
        finally:
            await runner1.cleanup()
            await runner2.cleanup()

    asyncio.run(run_all())
    landed = [hdrs for kind, hdrs in seen if kind == "landed"][0]
    assert "sign" not in landed
    assert "x-bc" not in landed
    assert "cookie" not in landed


def test_signed_cdn_403_not_retried_under_curl_transport():
    resp = SimpleNamespace(status_code=403, url="https://cdn2.onlyfans.com/a.mp4?Policy=p&Signature=s&Key-Pair-Id=k")
    err = curl_transport.CurlHTTPError("403")
    err.response = resp
    err.request = SimpleNamespace(url=resp.url, headers={})
    assert sm.is_provided_exception_number(err, 403) is True
    assert sm.is_signed_cdn_forbidden(err) is True
