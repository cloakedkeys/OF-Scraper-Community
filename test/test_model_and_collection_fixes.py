"""Regression tests for Model.active (Fansly), manual action hook, and PostCollection indexing."""

import inspect

import ofscraper.__main__  # noqa: F401
import ofscraper.classes.of.posts as posts_mod
import ofscraper.commands.manual as manual_mod
import ofscraper.managers.postcollection as postcollection_mod
import ofscraper.sites.fansly.normalize as fansly_normalize
from ofscraper.classes.of.models import Model


def test_fansly_model_active_respects_subscribed_and_following():
    followed = Model(
        fansly_normalize.model(
            {"id": "10", "username": "creator", "subscribed": False, "following": True}
        )
    )
    subscribed = Model(
        fansly_normalize.model(
            {"id": "11", "username": "creator2", "subscribed": True, "following": False}
        )
    )
    neither = Model(
        fansly_normalize.model(
            {"id": "12", "username": "creator3", "subscribed": False, "following": False}
        )
    )
    assert followed.active is True
    assert subscribed.active is True
    assert neither.active is False


def test_manual_command_passes_posts_to_after_download_action_script():
    src = inspect.getsource(manual_mod._manual_download)
    assert "after_download_action_script(username, media, posts)" in src


def test_post_all_media_cached_and_collection_indexed():
    post = posts_mod.Post(
        {
            "id": 100,
            "media": [{"id": 1, "type": "photo", "canView": True}],
        },
        model_id=1,
        username="creator",
    )
    first = post.all_media
    second = post.all_media
    assert first[0] is second[0]
    assert first is not second

    col = postcollection_mod.PostCollection(model_id=1, username="creator")
    col.add_post(post)
    assert col.posts_with_media_id(1) == [100]
    assert col.find_media_item(1, post_id=100) is first[0]
    assert col._media_by_id is not None

    post2 = posts_mod.Post(
        {
            "id": 101,
            "media": [{"id": 1, "type": "photo", "canView": True}],
        },
        model_id=1,
        username="creator",
    )
    col.add_post(post2)
    assert set(col.posts_with_media_id(1)) == {100, 101}
    assert col.times_media_id_found(1) == 2
