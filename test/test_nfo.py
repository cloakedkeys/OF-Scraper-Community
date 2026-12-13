"""--nfo writes an .nfo file next to each downloaded video, from the
creator's database, so Jellyfin, Kodi and Emby show the post's caption, date
and creator (#962).

Each test builds a real SQLite database with the app's own create and
migration code.
"""

import asyncio
import contextlib
import sqlite3
import xml.etree.ElementTree as ET

import pytest

import ofscraper.__main__  # noqa: F401  (import order: avoids a circular import)
import ofscraper.commands.scraper.actions.download.utils.nfo as nfo
import ofscraper.db.operations as operations
import ofscraper.utils.dry_run as dry_run
import ofscraper.utils.settings as settings
from ofscraper.db.transition import modify_tables

ONE = 111
DATE = "2024-01-03T03:04:05+00:00"


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "user_data.db"

    async def make():
        await operations.create_tables(db_path=path)
        await modify_tables(db_path=path, new_db=True)

    asyncio.run(make())
    return path


def add_post(db, post_id, text, table="posts", date=DATE):
    with contextlib.closing(sqlite3.connect(db)) as conn:
        conn.execute(
            f"INSERT INTO {table} (post_id, text, created_at, model_id) VALUES (?, ?, ?, ?)",
            (post_id, text, date, ONE),
        )
        conn.commit()


def add_media(db, media_id, post_id, file, media_type="Videos", downloaded=True):
    with contextlib.closing(sqlite3.connect(db)) as conn:
        conn.execute(
            "INSERT INTO medias (media_id, post_id, model_id, directory, filename,"
            " media_type, downloaded, api_type, posted_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, 'Timeline', ?)",
            (
                media_id,
                post_id,
                ONE,
                str(file.parent),
                file.name,
                media_type,
                downloaded,
                DATE,
            ),
        )
        conn.commit()


def saved(tmp_path, name):
    path = tmp_path / "a_creator" / name
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(b"x")
    return path


def read(path):
    root = ET.parse(path.with_suffix(".nfo")).getroot()
    return root.tag, {child.tag: child.text for child in root}


def write(db):
    return nfo.write_nfo("a_creator", ONE, db_path=db)


def test_a_downloaded_video_gets_its_caption_date_and_creator(db, tmp_path):
    video = saved(tmp_path, "clip.mp4")
    add_post(db, 10, "Q&amp;A: <b>what?</b><br>Tom &amp; Jerry &lt;3")
    add_media(db, 1, 10, video)

    assert write(db) == 1
    assert read(video) == (
        "movie",
        {
            "title": "Q&A: what? Tom & Jerry <3",
            "plot": "Q&A: what?\nTom & Jerry <3",
            "premiered": "2024-01-03",
            "studio": "a_creator",
            "tag": "a_creator",
        },
    )


def test_a_message_video_gets_the_message_text(db, tmp_path):
    video = saved(tmp_path, "msg.mp4")
    add_post(db, 20, "from a message", table="messages")
    add_media(db, 2, 20, video)

    write(db)
    assert read(video)[1]["plot"] == "from a message"


def test_a_long_caption_is_cut_for_the_title_only(db, tmp_path):
    video = saved(tmp_path, "long.mp4")
    add_post(db, 10, "word " * 40)
    add_media(db, 1, 10, video)

    write(db)
    fields = read(video)[1]
    assert len(fields["title"]) <= nfo.MAX_TITLE
    assert fields["plot"] == ("word " * 40).strip()


def test_a_video_without_a_caption_is_titled_by_its_file_name(db, tmp_path):
    video = saved(tmp_path, "2024-01-03 clip.mp4")
    add_post(db, 10, "")
    add_media(db, 1, 10, video)

    write(db)
    fields = read(video)[1]
    assert fields["title"] == "2024-01-03 clip"
    assert "plot" not in fields


def test_only_downloaded_videos_still_on_disk_get_one(db, tmp_path):
    add_post(db, 10, "caption")
    photo = saved(tmp_path, "photo.jpg")
    add_media(db, 1, 10, photo, media_type="Images")
    pending = saved(tmp_path, "pending.mp4")
    add_media(db, 2, 10, pending, downloaded=False)
    add_media(db, 3, 10, tmp_path / "a_creator" / "deleted.mp4")

    assert write(db) == 0
    assert list((tmp_path / "a_creator").glob("*.nfo")) == []


def test_an_nfo_already_there_is_kept(db, tmp_path):
    video = saved(tmp_path, "clip.mp4")
    video.with_suffix(".nfo").write_text("edited in my media app", encoding="utf-8")
    add_post(db, 10, "caption")
    add_media(db, 1, 10, video)

    assert write(db) == 0
    assert (
        video.with_suffix(".nfo").read_text(encoding="utf-8")
        == "edited in my media app"
    )


def test_a_dry_run_writes_nothing(db, tmp_path, monkeypatch):
    monkeypatch.setattr(dry_run, "active", lambda: True)
    video = saved(tmp_path, "clip.mp4")
    add_post(db, 10, "caption")
    add_media(db, 1, 10, video)

    assert write(db) == 0
    assert not video.with_suffix(".nfo").exists()


def test_a_database_that_cant_be_read_does_not_stop_the_run(tmp_path):
    assert (
        nfo.write_nfo("a_creator", ONE, db_path=tmp_path / "missing" / "user_data.db")
        == 0
    )


@pytest.mark.parametrize("argv, expected", [([], False), (["--nfo"], True)])
def test_the_nfo_option_sets_the_setting(argv, expected, monkeypatch):
    import ofscraper.utils.args.parse.arguments.post_content as post_content
    import cloup as click

    @click.command()
    @post_content.nfo_option
    def command(nfo):
        return nfo

    assert command.main(argv, standalone_mode=False) is expected
    args = settings.get_args(copy=True)
    args.nfo = expected
    monkeypatch.setattr(settings, "get_args", lambda copy=False: args)
    monkeypatch.setattr(settings.read_args, "retriveArgs", lambda: args)
    assert settings.merged_settings().nfo is expected


# ---------------------------------------------------------------- after a creator's downloads


@pytest.fixture
def after_downloads(monkeypatch):
    """download_process with nothing to download; returns the write_nfo calls"""
    import ofscraper.commands.scraper.actions.download.download as download
    from ofscraper.commands.scraper.actions.download import stop

    calls = []
    monkeypatch.setattr(nfo, "write_nfo", lambda *a, **k: calls.append(a))
    monkeypatch.setattr(download, "remove_downloads_with_hashes", lambda *a: [])
    monkeypatch.setattr(dry_run, "active", lambda: False)
    monkeypatch.setattr(stop.requested, "is_set", lambda: False)

    async def nothing_to_download(username, model_id, medialist, posts):
        return (0, 0, 0, 0, 0)

    monkeypatch.setattr(download, "process_dicts", nothing_to_download)

    def run(on):
        merged = settings.merged_settings()
        merged.nfo = on
        monkeypatch.setattr(settings, "get_settings", lambda: merged)

        async def go():
            return await download.download_process("a_creator", ONE, [], [])

        asyncio.run(go())
        return calls

    return run


def test_with_nfo_a_creators_downloads_end_with_the_nfo_files(after_downloads):
    assert after_downloads(True) == [("a_creator", ONE)]


def test_without_nfo_none_are_written(after_downloads):
    assert after_downloads(False) == []
