"""Opt-in media-only list scans for OnlyFans timeline and chat messages (#1254).

When enabled, OnlyFans' media-only endpoints (``/users/{id}/posts/medias`` and
``/chats/{id}/media/``) skip text-only posts and messages. Disabled automatically
when text saving (``--text`` or ``--text-only``) is active, and callers must
skip deleted-post/message detection so previously saved text-only rows are never
flagged as deleted.
"""

import ofscraper.utils.of_env.of_env as of_env
import ofscraper.utils.settings as settings


def enabled() -> bool:
    """True when the user opted into media-only scans and no text is being saved."""
    if not of_env.getattr("MEDIA_ONLY_SCAN"):
        return False
    current = settings.get_settings()
    if getattr(current, "text", False) or getattr(current, "text_only", False):
        return False
    return True
