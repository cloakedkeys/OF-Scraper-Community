"""A resubscribed creator shows as active, not expired (#955).

The subscription list is built from OnlyFans' active list, then its expired
list, then the user lists in `userlist`, and kept by username: the last copy
of a creator won. A creator OnlyFans also returned in the expired list (or a
user list) kept that copy's old expiry date, so a run showed them as
"🔴 Expired" and treated them as expired.
"""

import asyncio
from types import SimpleNamespace
from unittest.mock import MagicMock

import arrow
import pytest

import ofscraper.data.models.utils.retriver as retriver
from ofscraper.managers.model import ModelManager

NOW = arrow.now()


def creator(days_left, creator_id=111, username="a_creator"):
    """A creator as OnlyFans lists them, expiring in days_left (past if negative)."""
    expires = NOW.shift(days=days_left).isoformat()
    return {
        "id": creator_id,
        "username": username,
        "subscribedByExpireDate": expires,
        "subscribedByData": {
            "status": None,
            "expiredAt": expires,
            "renewedAt": None,
            "subscribes": [],
        },
    }


RESUBSCRIBED = creator(30)
LAPSED_COPY = creator(-20)


@pytest.fixture
def lists(monkeypatch):
    """What each list returns; set the keys a test needs."""
    found = {"active": [], "expired": [], "user lists": []}

    async def subscriptions(count, account="active"):
        return found[account]

    async def user_lists():
        return found["user lists"]

    async def no_blacklist():
        return []

    monkeypatch.setattr(retriver.subscriptions, "get_subscriptions", subscriptions)
    monkeypatch.setattr(retriver.subscriptions, "get_all_subscriptions", subscriptions)
    monkeypatch.setattr(retriver.lists, "get_otherlist", user_lists)
    monkeypatch.setattr(retriver.lists, "get_blacklist", no_blacklist)
    monkeypatch.setattr(retriver.console, "get_shared_console", MagicMock)
    monkeypatch.setattr(
        retriver.settings, "get_settings", lambda: SimpleNamespace(usernames=None)
    )
    return found


def kept(models):
    """The creators a run keeps, by username, as ModelManager stores them."""
    manager = ModelManager.__new__(ModelManager)
    manager._all_subs_dict = {}
    manager._update_all_subs(models)
    return manager._all_subs_dict


@pytest.mark.parametrize("also_in", ["expired", "user lists"])
def test_a_resubscribed_creator_keeps_the_active_subscription(lists, also_in):
    lists["active"] = [RESUBSCRIBED]
    lists[also_in] = [LAPSED_COPY]

    models = asyncio.run(retriver.get_via_list([1, 1]))

    assert [m.id for m in models] == [111]
    assert kept(models)["a_creator"].active


def test_the_full_list_keeps_the_active_subscription_too(lists):
    # get_via_main_list: the full active and expired lists
    lists["active"] = [RESUBSCRIBED]
    lists["expired"] = [LAPSED_COPY]

    models = asyncio.run(retriver.get_via_main_list([1, 1]))

    assert [m.id for m in models] == [111]
    assert kept(models)["a_creator"].active


def test_creators_in_only_one_list_are_all_kept(lists):
    lists["active"] = [creator(30, 1, "one")]
    lists["expired"] = [creator(-20, 2, "two")]
    lists["user lists"] = [creator(-20, 3, "three")]

    models = asyncio.run(retriver.get_via_list([1, 1]))

    assert {m.name: m.active for m in models} == {
        "one": True,
        "two": False,
        "three": False,
    }
