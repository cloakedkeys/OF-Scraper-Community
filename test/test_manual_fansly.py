"""``ofscraper manual`` with Fansly post and messages links.

No request is sent anywhere: a fake session answers ``post?ids=``,
``messaging/groups``, ``message``, ``account/media`` and ``account?ids=``
from the anonymised fixtures in
``test/fixtures/fansly`` or from small responses built here.
"""

import asyncio
import contextlib
import copy
import json
import pathlib
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import pytest

import ofscraper.commands.manual as manual
from ofscraper.sites.fansly import address, constants
from ofscraper.sites.fansly import manual as fansly_manual

FIXTURES = pathlib.Path(__file__).parent / "fixtures" / "fansly"

CREATOR_ID = 100000000000000002
CREATOR = "samplecreator1"
BUNDLE_POST = 100000000000000004
PLAIN_POST = 100000000000000001
BUNDLE_IDS = ["100000000000000003"] + [f"1000000000000000{n:02d}" for n in range(8, 19)]
NOT_EMBEDDED = BUNDLE_IDS[5:]


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def envelope(response):
    return {"success": True, "response": response}


class FakeResponse:
    def __init__(self, data):
        self._data = data
        self.status_code = 200

    async def json_(self):
        return copy.deepcopy(self._data)


class FakeSession:
    """Answers API paths from a routing function and records every call."""

    def __init__(self, route):
        self.route = route
        self.calls = []

    @contextlib.asynccontextmanager
    async def requests_async(self, url=None, **kwargs):
        parsed = urlparse(url)
        path = parsed.path[len(urlparse(constants.API_BASE).path):]
        query = {k: v[0] for k, v in parse_qs(parsed.query, keep_blank_values=True).items()}
        self.calls.append((path, query))
        yield FakeResponse(self.route(path, query))

    def asked(self, path):
        return [q for p, q in self.calls if p == path]


def fixture_route(path, query):
    """``post?ids=`` answered from the timeline capture (same shape)."""
    timeline = load("timeline.json")["response"]
    if path == "post":
        wanted = set(query["ids"].split(","))
        return envelope({**timeline, "posts": [p for p in timeline["posts"] if p["id"] in wanted]})
    if path == "account/media":
        wanted = query["ids"].split(",")
        media = load("timeline_missing_media.json")["response"]
        return envelope([m for m in media if m["id"] in wanted])
    if path == "account":
        wanted = set(query["ids"].split(","))
        return envelope([a for a in timeline["accounts"] if a["id"] in wanted])
    raise AssertionError(f"unexpected Fansly call {path}")


@pytest.fixture(autouse=True)
def links_usable(monkeypatch):
    async def usable(c, data):
        return True

    monkeypatch.setattr(address, "usable", usable)


# ------------------------------------------------------------------ links


@pytest.mark.parametrize(
    "url",
    [
        "https://fansly.com/post/123456789012345678",
        "http://fansly.com/post/123456789012345678",
        "https://www.fansly.com/post/123456789012345678",
        "fansly.com/post/123456789012345678",
        "www.fansly.com/post/123456789012345678",
        "https://fansly.com/post/123456789012345678/",
        "https://fansly.com/post/123456789012345678?ref=share",
        "https://fansly.com/post/123456789012345678/?ref=share#top",
        "HTTPS://Fansly.com/post/123456789012345678",
        "  https://fansly.com/post/123456789012345678  ",
        "123456789012345678",
    ],
)
def test_post_links_give_the_post_id(url):
    assert fansly_manual.post_id(url) == "123456789012345678"


@pytest.mark.parametrize(
    "url",
    [
        "https://fansly.com/creator1/posts",
        "https://fansly.com/messages/123456789012345678",
        "https://fansly.com/post/not-a-number",
        "https://fansly.com/post/123/extra",
        "https://notfansly.com/post/123456789012345678",
        "https://onlyfans.com/444555/creator1",
        "",
    ],
)
def test_other_links_give_no_post_id(url):
    assert fansly_manual.post_id(url) is None


@pytest.mark.parametrize(
    "url, expected",
    [
        ("https://fansly.com/post/1", True),
        ("fansly.com/messages/1", True),
        ("https://www.fansly.com", True),
        ("https://onlyfans.com/444555/creator1", False),
        ("https://notfansly.com/post/1", False),
        ("777888", False),
    ],
)
def test_is_fansly_url(url, expected):
    assert fansly_manual.is_fansly_url(url) is expected


# ------------------------------------------------------------------ fetching


def test_post_link_gives_the_creators_collection_with_every_media():
    c = FakeSession(fixture_route)
    found = asyncio.run(
        fansly_manual.collections(
            [f"https://fansly.com/post/{BUNDLE_POST}", f"fansly.com/post/{PLAIN_POST}/?x=1"], c
        )
    )
    assert c.asked("post") == [
        {"ids": f"{BUNDLE_POST},{PLAIN_POST}", "ngsw-bypass": "true"}
    ]
    # the bundle members the response left out came from account/media
    assert c.asked("account/media")[0]["ids"] == ",".join(NOT_EMBEDDED)
    assert c.asked("account") == [{"ids": str(CREATOR_ID), "ngsw-bypass": "true"}]

    assert list(found) == [CREATOR_ID]
    collection = found[CREATOR_ID]["collection"]
    assert (collection.model_id, collection.username) == (CREATOR_ID, CREATOR)
    by_id = {p.id: p for p in collection.posts}
    assert set(by_id) == {BUNDLE_POST, PLAIN_POST}
    bundle = by_id[BUNDLE_POST]
    assert bundle.responsetype == "Timeline"
    assert len(bundle.media) == 12
    assert {m.post_id for m in bundle.media} == {BUNDLE_POST}
    assert all(m.url and m.url.startswith("https://cdn3.fansly.com/") for m in bundle.media)


def _account_media(media_id, account_id):
    return {
        "id": str(media_id),
        "accountId": str(account_id),
        "access": True,
        "media": {
            "id": str(media_id + 1),
            "mimetype": "image/jpeg",
            "createdAt": 1793934243,
            "locations": [{"locationId": "1", "location": f"https://cdn3.fansly.com/{media_id}.jpg"}],
        },
    }


def _post(post_id, account_id, media_id):
    return {
        "id": str(post_id),
        "accountId": str(account_id),
        "content": "",
        "createdAt": 1793934243,
        "attachments": [{"contentType": 1, "contentId": str(media_id), "pos": 0}],
    }


def two_creators_route(path, query):
    if path == "post":
        return envelope(
            {
                "posts": [_post(11, 901, 501), _post(12, 902, 601), _post(13, 901, 701)],
                "accountMedia": [
                    _account_media(501, 901),
                    _account_media(601, 902),
                    _account_media(701, 901),
                ],
                "accountMediaBundles": [],
            }
        )
    if path == "account":
        names = {"901": "creator1", "902": "creator2"}
        return envelope(
            [{"id": i, "username": names[i]} for i in query["ids"].split(",")]
        )
    raise AssertionError(f"unexpected Fansly call {path}")


def test_posts_of_two_creators_go_to_two_collections_and_missing_posts_are_skipped():
    c = FakeSession(two_creators_route)
    found = asyncio.run(
        fansly_manual.collections(
            [
                "https://fansly.com/post/11",
                "https://fansly.com/post/12",
                "https://fansly.com/post/13",
                "https://fansly.com/post/11",  # given twice, asked once
                "https://fansly.com/post/99",  # not returned
                "https://onlyfans.com/444555/creator1",  # not a Fansly post
            ],
            c,
        )
    )
    assert c.asked("post")[0]["ids"] == "11,12,13,99"
    assert c.asked("account")[0]["ids"] == "901,902"
    assert {k: v["collection"].username for k, v in found.items()} == {
        901: "creator1",
        902: "creator2",
    }
    assert sorted(p.id for p in found[901]["collection"].posts) == [11, 13]
    assert [p.id for p in found[902]["collection"].posts] == [12]
    assert [m.url for m in found[902]["collection"].all_unique_media] == [
        "https://cdn3.fansly.com/601.jpg"
    ]


def test_many_links_are_asked_for_in_batches():
    asked = []

    def route(path, query):
        if path == "post":
            asked.append(query["ids"].split(","))
            return envelope({"posts": [], "accountMedia": [], "accountMediaBundles": []})
        raise AssertionError(f"unexpected Fansly call {path}")

    ids = [str(n) for n in range(1, 24)]
    assert asyncio.run(fansly_manual.collections(ids, FakeSession(route))) == {}
    assert [len(batch) for batch in asked] == [10, 10, 3]
    assert [i for batch in asked for i in batch] == ids


# ------------------------------------------------------------------ the command


@pytest.fixture
def command(monkeypatch):
    """manual_download with everything but the Fansly fetching faked."""
    record = SimpleNamespace(auth=0, downloads=[], tables=[], media_rows=[], final=0)
    session = FakeSession(fixture_route)

    @contextlib.asynccontextmanager
    async def aget_ofsession(**kwargs):
        yield session

    @contextlib.contextmanager
    def setup_live(*a, **k):
        yield

    models = SimpleNamespace(add_models=lambda *a, **k: None, mark_as_processed=lambda *a, **k: None)
    monkeypatch.setattr(
        manual.manager,
        "Manager",
        SimpleNamespace(
            session=SimpleNamespace(aget_ofsession=aget_ofsession),
            current_model_manager=models,
            stats_manager=SimpleNamespace(update_and_print_stats=lambda *a, **k: None),
        ),
    )
    monkeypatch.setattr(manual.progress_utils, "setup_live", setup_live)
    monkeypatch.setattr(
        manual.progress_updater,
        "activity",
        SimpleNamespace(update_task=lambda *a, **k: None),
    )
    monkeypatch.setattr(manual.network, "check_cdm", lambda: True)
    monkeypatch.setattr(manual, "allow_manual_dupes", lambda: None)
    monkeypatch.setattr(manual, "check_auth", lambda: setattr(record, "auth", record.auth + 1))
    monkeypatch.setattr(manual.settings, "get_args", lambda: {"url": [], "file": []})
    monkeypatch.setattr(
        manual.operations, "table_init_create", lambda **k: record.tables.append(k)
    )
    monkeypatch.setattr(
        manual,
        "make_changes_to_content_tables",
        lambda posts, **k: record.tables.append({"posts": [p.id for p in posts], **k}),
    )
    monkeypatch.setattr(
        manual,
        "batch_mediainsert",
        lambda media, **k: record.media_rows.append((len(media), k)),
    )
    monkeypatch.setattr(
        manual.download,
        "download_process",
        lambda username, model_id, media, posts: record.downloads.append(
            (username, model_id, media, posts)
        ),
    )
    monkeypatch.setattr(manual, "after_download_action_script", lambda *a, **k: None)
    monkeypatch.setattr(
        manual, "final_action", lambda: setattr(record, "final", record.final + 1)
    )
    record.session = session
    return record


def test_fansly_run_downloads_the_linked_post(command, monkeypatch):
    monkeypatch.setattr(manual.sites, "is_fansly", lambda: True)
    manual.manual_download([f"https://fansly.com/post/{BUNDLE_POST}"])

    assert command.auth == 1
    assert command.session.asked("post")[0]["ids"] == str(BUNDLE_POST)
    assert len(command.downloads) == 1
    username, model_id, media, posts = command.downloads[0]
    assert (username, model_id) == (CREATOR, CREATOR_ID)
    assert [p.id for p in posts] == [BUNDLE_POST]
    assert len(media) == 12
    assert {m.post_id for m in media} == {BUNDLE_POST}
    # recorded in the creator's database, as a Fansly timeline post
    assert {"model_id": CREATOR_ID, "username": CREATOR} in command.tables
    assert {"posts": [BUNDLE_POST], "model_id": CREATOR_ID, "username": CREATOR} in command.tables
    assert command.media_rows == [(12, {"username": CREATOR, "model_id": CREATOR_ID})]
    assert command.final == 1


def test_onlyfans_run_with_only_fansly_links_stops_before_the_auth_check(command, monkeypatch, caplog):
    monkeypatch.setattr(manual.sites, "is_fansly", lambda: False)
    manual.manual_download(["https://fansly.com/post/123"])
    assert command.auth == 0
    assert command.downloads == []
    assert command.session.calls == []
    assert "--site fansly" in caplog.text


def test_onlyfans_run_skips_fansly_links_and_keeps_the_onlyfans_ones(command, monkeypatch, caplog):
    monkeypatch.setattr(manual.sites, "is_fansly", lambda: False)
    fetched = []

    def timeline_post(post_id):
        fetched.append(post_id)
        return {"id": int(post_id), "media": [], "author": {"id": 10}}

    monkeypatch.setattr(manual, "get_individual_timeline_post", timeline_post)
    monkeypatch.setattr(
        manual.profile, "scrape_profile", lambda mid: {"id": 10, "username": "creator1"}
    )
    manual.manual_download(
        ["https://fansly.com/post/123", "https://onlyfans.com/444555/creator1"]
    )
    assert command.auth == 1
    assert fetched == ["444555"]
    assert command.session.calls == []
    assert "--site fansly" in caplog.text


# ------------------------------------------------------------------ messages

DM_CREATOR_ID = 100000000000000053
GROUP_ID = "100000000000000143"
FIRST_MESSAGE = "100000000000000142"
SECOND_MESSAGE = "100000000000000147"


@pytest.mark.parametrize(
    "url, expected",
    [
        ("https://fansly.com/messages/143", ("143", None)),
        ("fansly.com/messages/143/", ("143", None)),
        ("https://www.fansly.com/messages/143?tab=media", ("143", None)),
        ("https://fansly.com/messages/143/147", ("143", "147")),
        ("HTTPS://Fansly.com/messages/143/147/#x", ("143", "147")),
        ("https://fansly.com/messages", None),
        ("https://fansly.com/messages/abc", None),
        ("https://fansly.com/messages/143/147/9", None),
        ("https://fansly.com/post/143", None),
        ("https://onlyfans.com/my/chats/chat/12345/?id=67890", None),
    ],
)
def test_message_links(url, expected):
    assert fansly_manual.message_link(url) == expected


def messages_route(path, query):
    """The anonymised conversation capture: one page of two messages."""
    if path == "messaging/groups":
        return load("groups.json")
    if path == "message":
        assert query["groupId"] == GROUP_ID
        if query.get("before") in (None, *messages_route.first_before):
            return load("messages.json")
        return envelope({"messages": [], "accountMedia": [], "accountMediaBundles": []})
    if path == "account/media":
        wanted = query["ids"].split(",")
        media = load("messages_missing_media.json")["response"]
        return envelope([m for m in media if m["id"] in wanted])
    if path == "account":
        return envelope([{"id": i, "username": "creator2"} for i in query["ids"].split(",")])
    raise AssertionError(f"unexpected Fansly call {path}")


messages_route.first_before = ()


def test_conversation_link_gives_every_message_to_its_creator(monkeypatch):
    windows = []
    real = fansly_manual.api.messages_pages

    def messages_pages(c, group_id, after=None, before=None):
        windows.append((after, before))
        return real(c, group_id, after=after, before=before)

    monkeypatch.setattr(fansly_manual.api, "messages_pages", messages_pages)
    monkeypatch.setattr(fansly_manual.scrape, "_after", lambda: None)
    monkeypatch.setattr(fansly_manual.scrape, "start_before", lambda: None)
    c = FakeSession(messages_route)
    found = asyncio.run(
        fansly_manual.collections([f"https://fansly.com/messages/{GROUP_ID}"], c)
    )
    # the whole conversation, with the run's --after/--before window
    assert windows == [(None, None)]
    assert c.asked("account")[0]["ids"] == str(DM_CREATOR_ID)
    assert list(found) == [DM_CREATOR_ID]
    collection = found[DM_CREATOR_ID]["collection"]
    assert collection.username == "creator2"
    assert sorted(str(p.id) for p in collection.posts) == [FIRST_MESSAGE, SECOND_MESSAGE]
    assert {p.responsetype for p in collection.posts} == {"Messages"}
    # every file of the capture is locked: what is left to download after the
    # filters is the viewable previews
    media = found[DM_CREATOR_ID]["media"]
    assert media and all(m.canview and m.preview for m in media)
    assert len(media) < len(collection.all_unique_media)


def test_conversation_link_uses_the_after_and_before_options(monkeypatch):
    windows = []

    async def messages_pages(c, group_id, after=None, before=None):
        windows.append((group_id, after, before))
        return
        yield

    monkeypatch.setattr(fansly_manual.api, "messages_pages", messages_pages)
    monkeypatch.setattr(fansly_manual.scrape, "_after", lambda: 1700000000.0)
    monkeypatch.setattr(fansly_manual.scrape, "start_before", lambda: 1800000000.0)
    asyncio.run(
        fansly_manual.collections(
            [f"https://fansly.com/messages/{GROUP_ID}"], FakeSession(messages_route)
        )
    )
    assert windows == [(GROUP_ID, 1700000000.0, 1800000000.0)]


def test_message_link_gives_only_that_message(monkeypatch):
    before = fansly_manual.api.cursor_before(fansly_manual.id_seconds(SECOND_MESSAGE))
    monkeypatch.setattr(messages_route, "first_before", (before,))
    c = FakeSession(messages_route)
    found = asyncio.run(
        fansly_manual.collections(
            [f"https://fansly.com/messages/{GROUP_ID}/{SECOND_MESSAGE}"], c
        )
    )
    # paging starts at the time in the message's id
    assert c.asked("message")[0]["before"] == before
    assert len(c.asked("message")) == 1
    collection = found[DM_CREATOR_ID]["collection"]
    assert [str(p.id) for p in collection.posts] == [SECOND_MESSAGE]
    # linked one by one: every media, as for a post link
    assert "media" not in found[DM_CREATOR_ID]


def test_message_link_and_its_conversation_link_fetch_the_conversation_once(monkeypatch):
    monkeypatch.setattr(fansly_manual.scrape, "_after", lambda: None)
    monkeypatch.setattr(fansly_manual.scrape, "start_before", lambda: None)
    c = FakeSession(messages_route)
    found = asyncio.run(
        fansly_manual.collections(
            [
                f"https://fansly.com/messages/{GROUP_ID}/{FIRST_MESSAGE}",
                f"https://fansly.com/messages/{GROUP_ID}",
            ],
            c,
        )
    )
    # one conversation scan (its second page is empty); no lookup of the one message
    assert [q.get("before") for q in c.asked("message")] == [None, SECOND_MESSAGE]
    assert len(found[DM_CREATOR_ID]["collection"].posts) == 2


def test_unknown_conversation_and_missing_message_are_skipped(monkeypatch, caplog):
    c = FakeSession(messages_route)
    found = asyncio.run(
        fansly_manual.collections(
            [
                "https://fansly.com/messages/999",
                # Fansly has nothing at that time
                f"https://fansly.com/messages/{GROUP_ID}/100000000000000001",
            ],
            c,
        )
    )
    assert found == {}
    assert "conversation 999 isn't one of this account's" in caplog.text
    assert "no message 100000000000000001" in caplog.text
    assert c.asked("account") == []


def _message(message_id, sender, media_id):
    return {
        "id": str(message_id),
        "senderId": str(sender),
        "groupId": "700",
        "content": "",
        "createdAt": 1793934243,
        "attachments": [{"contentType": 1, "contentId": str(media_id), "pos": 0}],
    }


def own_messages_route(path, query):
    """A conversation with creator 902: one message from them, one from you (901)."""
    if path == "messaging/groups":
        return envelope(
            {"data": [{"groupId": "700", "partnerAccountId": "902"}], "aggregationData": {}}
        )
    if path == "message":
        if query.get("before"):
            return envelope({"messages": [], "accountMedia": [], "accountMediaBundles": []})
        return envelope(
            {
                "messages": [_message(21, 902, 801), _message(22, 901, 802)],
                "accountMedia": [_account_media(801, 902), _account_media(802, 901)],
                "accountMediaBundles": [],
            }
        )
    if path == "account":
        return envelope([{"id": "902", "username": "creator2"}])
    raise AssertionError(f"unexpected Fansly call {path}")


def test_conversation_run_downloads_filtered_media_and_records_every_row(command, monkeypatch):
    monkeypatch.setattr(manual.sites, "is_fansly", lambda: True)
    monkeypatch.setattr(fansly_manual.scrape, "_after", lambda: None)
    monkeypatch.setattr(fansly_manual.scrape, "start_before", lambda: None)
    command.session.route = own_messages_route
    manual.manual_download(["https://fansly.com/messages/700"])

    username, model_id, media, posts = command.downloads[0]
    assert (username, model_id) == ("creator2", 902)
    assert sorted(p.id for p in posts) == [21, 22]
    # the media of the message you sent is left out, as in a normal run
    assert [m.url for m in media] == ["https://cdn3.fansly.com/801.jpg"]
    # both files get their row, as a normal messages scan writes
    assert command.media_rows == [(2, {"username": "creator2", "model_id": 902})]
