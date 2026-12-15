"""Metadata filters must not turn observed items into missing files."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

import ofscraper.commands.metadata.metadata as metadata
from ofscraper.main.close import exit_status


@pytest.mark.parametrize("targeted,partial,expected", [(False, False, 1), (True, False, 0), (False, True, 0)])
def test_marking_uses_observed_items_before_filters(monkeypatch, targeted, partial, expected):
    visible = SimpleNamespace(id=1, post_id=2)
    collection = SimpleNamespace(
        all_media=[visible], get_media_for_metadata=lambda: [], scanned_areas={"Timeline"},
    )
    args = SimpleNamespace(mark_stray=True, post_id=[2] if targeted else [], download_area=["Timeline"])
    monkeypatch.setattr(metadata.settings, "get_settings", lambda: args)
    monkeypatch.setattr(metadata.settings, "get_args", lambda: args)
    monkeypatch.setattr(exit_status, "code", lambda: exit_status.PARTIAL if partial else 0)
    monkeypatch.setattr(metadata.operations, "table_init_create", AsyncMock())
    monkeypatch.setattr(metadata, "metadata_process", AsyncMock())
    monkeypatch.setattr(metadata.manager, "Manager", Mock())
    monkeypatch.setattr(metadata.progress_updater.activity, "update_task", Mock())
    manager = metadata.MetadataCommandManager()
    mark = AsyncMock()
    monkeypatch.setattr(manager, "_metadata_stray_media", mark)
    asyncio.run(manager._execute_metadata_action_on_user(SimpleNamespace(name="a creator", id=3), collection))
    assert mark.await_count == expected
    if expected:
        assert mark.await_args.args[2] == [visible]
        assert mark.await_args.kwargs["areas"] == {"Timeline"}
