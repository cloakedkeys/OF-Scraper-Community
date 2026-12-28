"""Regression test for stdlib HTML cleanup without bs4/lxml."""

import ofscraper.__main__  # noqa: F401
from ofscraper.classes.of.base import base


def test_db_cleanup_strips_tags_and_unescapes_html_entities():
    b = base()
    assert b.db_cleanup("<p>Hello &amp; <b>world</b> &#39;ok&#39;</p>") == "Hello & world 'ok'"
    assert b.db_cleanup(None) == ""
