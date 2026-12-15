"""Filter media and post rows by the values in the filter sidebars.

``query_one`` is the app's widget lookup; each filter widget has a
``compare(value)`` method. Missing controls are optional. Invalid comparisons abort the pass.
"""

from textual.css.query import NoMatches

from ofscraper.classes.table.utils.names import get_col_names


class InvalidFilter(ValueError):
    """Keep the previous result when a filter cannot be evaluated."""


# media columns with no filter of their own
UNFILTERED_MEDIA_COLUMNS = frozenset({"number", "download_cart", "other_posts_with_media"})

# post filter widget id -> the row value it compares
POST_FILTERS = (
    ("post_text", lambda r: str(r.get("text", ""))),
    ("post_post_id", lambda r: str(r.get("post_id", ""))),
    ("post_price", lambda r: str(r.get("_sort_total_cost", 0))),
    ("post_post_date", lambda r: str(r.get("post_date", ""))),
    ("post_unlocked", lambda r: str(r.get("unlocked", ""))),
    ("post_responsetype", lambda r: str(r.get("responsetype", ""))),
    ("post_username", lambda r: str(r.get("username", ""))),
)

# every post filter widget, for Clear Filters
POST_FILTER_IDS = (
    "post_text",
    "post_post_id",
    "post_min_new_media",
    "post_price",
    "post_post_date",
    "post_unlocked",
    "post_mediatype",
    "post_responsetype",
    "post_username",
)


def _optional_widget(query_one, name):
    try:
        return query_one(f"#{name}")
    except (LookupError, NoMatches):
        return None


def _filter(rows, query_one, name, value):
    node = _optional_widget(query_one, name)
    if node is None:
        return rows
    try:
        return [row for row in rows if node.compare(value(row))]
    except Exception as exc:
        raise InvalidFilter(f"Check the {name.replace('_', ' ')} filter.") from exc


def filter_media_rows(rows: list, query_one) -> list:
    for name in get_col_names():
        if name not in UNFILTERED_MEDIA_COLUMNS:
            rows = _filter(rows, query_one, name, lambda row, key=name: str(row.get(key, "")))
    return rows


def filter_post_rows(rows: list, query_one) -> list:
    for widget_id, value in POST_FILTERS:
        rows = _filter(rows, query_one, widget_id, value)
    minimum = _optional_widget(query_one, "post_min_new_media_input")
    if minimum is not None and minimum.value:
        if not minimum.value.isdecimal():
            raise InvalidFilter("Enter a whole number for minimum new media.")
        count = int(minimum.value)
        rows = [r for r in rows if int(r.get("new_media", 0)) >= count]
    return _filter(rows, query_one, "post_mediatype", lambda r: r.get("_mediatypes", set()))
