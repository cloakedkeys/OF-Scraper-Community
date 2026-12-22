"""What a browser sends OnlyFans, and what it doesn't (#945).

The API's own headers go to the API only: a browser asks the file hosts
(cdn2.onlyfans.com) for a photo or video without them.

BROWSER_HEADERS (OFSC_BROWSER_HEADERS, off by default) adds the headers Chrome
and Edge send, taken from captures of Edge 156 to 159 on Windows. Left out on
purpose:
- priority: browsers send it over HTTP/2 and 3, and most requests here are HTTP/1.1
- accept-encoding: the client only names what it can unpack
- x-client-tick: seconds since the mouse or keyboard was used; there is none
- x-hash: what OnlyFans uses it for isn't known
"""

import logging
import re
from urllib.parse import urlsplit

import ofscraper.utils.of_env.of_env as of_env

log = logging.getLogger("shared")

API_HEADERS = frozenset({"app-token", "user-id", "x-bc", "sign", "time"})
REVISION = "x-of-rev"

_PHOTO = "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8"
_VIDEOS = (".mp4", ".m4v", ".mov", ".webm", ".mp3", ".m4a")
# what Chromium's GetGreasedUserAgentBrandVersion makes sec-ch-ua from
_GREASE = " (:-./);=?_"
_GREASE_VERSIONS = ("8", "99", "24")
_ORDERS = ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0))

# the site's version, as OnlyFans' last API reply gave it
_revision = None
_warned = set()


def is_file_host(url):
    """True for a host under onlyfans.com. The API is on onlyfans.com itself."""
    try:
        host = urlsplit(str(url)).hostname or ""
    except ValueError:
        return False
    return host.rstrip(".").endswith(".onlyfans.com")


def _is_api(url):
    try:
        parts = urlsplit(str(url))
        return parts.hostname == "onlyfans.com" and parts.path.startswith("/api2/")
    except ValueError:
        return False


def remember_revision(url, headers):
    """Keep the site version an API reply names, for the next requests."""
    global _revision
    value = headers.get(REVISION)
    if value and _is_api(url):
        _revision = value


def _brands(user_agent):
    """sec-ch-ua for a Chrome or Edge user agent, else None. Another
    Chromium browser that names itself (Opera) has a brand of its own."""
    found = re.search(r" Chrome/(\d+)[\d.]*( Mobile)? Safari/[\d.]+(?: Edg/(\d+)[\d.]*)?$", user_agent)
    if not found:
        return None
    seed = int(found[1])
    brand = ("Microsoft Edge", found[3]) if found[3] else ("Google Chrome", found[1])
    grease = f"Not{_GREASE[seed % 11]}A{_GREASE[(seed + 1) % 11]}Brand"
    placed = [None] * 3
    items = ((grease, _GREASE_VERSIONS[seed % 3]), ("Chromium", found[1]), brand)
    for place, item in zip(_ORDERS[seed % 6], items):
        placed[place] = item
    return ", ".join(f'"{name}";v="{version}"' for name, version in placed)


def _platform(user_agent):
    for text, name in (
        ("Windows NT", "Windows"), ("Android", "Android"), ("CrOS", "Chrome OS"),
        ("Macintosh", "macOS"), ("Linux", "Linux"),
    ):
        if text in user_agent:
            return name
    return None


def headers_for(url, user_agent, method="get"):
    """The headers a browser would add to this request, or {} when
    BROWSER_HEADERS is off or the user agent isn't Chrome's or Edge's."""
    if not of_env.getattr("BROWSER_HEADERS"):
        return {}
    api, files = _is_api(url), is_file_host(url)
    if not api and not files:
        return {}
    brands, platform = _brands(user_agent or ""), _platform(user_agent or "")
    if not brands or not platform:
        if "agent" not in _warned:
            _warned.add("agent")
            log.warning(
                "OFSC_BROWSER_HEADERS isn't used: it only knows the headers of Chrome and Edge,"
                " and the user agent in auth.json is another browser's"
            )
        return {}
    headers = {
        "accept-language": of_env.getattr("BROWSER_LANGUAGE"),
        "sec-ch-ua": brands,
        "sec-ch-ua-mobile": "?1" if " Mobile " in user_agent else "?0",
        "sec-ch-ua-platform": f'"{platform}"',
        "referer": "https://onlyfans.com/",
    }
    path = urlsplit(str(url)).path.lower()
    if api:
        fetch = ("same-origin", "cors", "empty")
        if _revision:
            headers[REVISION] = _revision
        if method.lower() not in ("get", "head"):
            headers["origin"] = "https://onlyfans.com"
    elif "/dash/" in path or path.endswith((".mpd", ".m3u8")):
        # the player's own requests for a protected video
        fetch = ("same-site", "cors", "empty")
        headers.update({"accept": "*/*", "origin": "https://onlyfans.com"})
    elif path.endswith(_VIDEOS):
        fetch = ("same-site", "no-cors", "video")
        headers["accept"] = "*/*"
    else:
        fetch = ("same-site", "no-cors", "image")
        headers["accept"] = _PHOTO
    headers.update(zip(("sec-fetch-site", "sec-fetch-mode", "sec-fetch-dest"), fetch))
    return headers


def outdated(user_agent, today):
    """"Chrome 120" when the user agent's Chrome or Firefox is more than a
    year old, else None. Both have had a new version at least every four
    weeks since these; a year is long enough for Firefox's slower ESR."""
    from datetime import date

    for name, pattern, version, day in (
        ("Chrome", r"\bChrome/(\d+)", 120, date(2023, 12, 5)),
        ("Firefox", r"\bFirefox/(\d+)", 121, date(2023, 12, 19)),
    ):
        found = re.search(pattern, user_agent or "")
        if found:
            newest = version + (today - day).days // 28
            return f"{name} {found[1]}" if int(found[1]) < newest - 14 else None
    return None
