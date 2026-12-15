import threading

from diskcache import Cache

import ofscraper.utils.config.data as data
import ofscraper.utils.paths.common as common_paths
import ofscraper.utils.settings as settings

cache = None
lock = threading.Lock()
_cache_settings = None


def invalidate():
    """Release the current directory before a profile moves or is deleted."""
    global cache, _cache_settings
    with lock:
        if cache is not None:
            cache.close()
            cache = None
        _cache_settings = None


def _check_profile():
    """Discard a stale cache on settings changes, under lock."""
    global cache, _cache_settings
    current = settings.get_settings()
    if current is not _cache_settings:
        if cache is not None and cache.directory != str(common_paths.getcachepath()):
            cache.close()
            cache = None
        _cache_settings = current


def get(*args, **kwargs):
    global lock
    lock.acquire()
    try:
        if settings.get_settings().cached_disabled:
            return kwargs.get("default")
        global cache
        _check_profile()
        if cache is None:
            cache = Cache(common_paths.getcachepath(), disk=data.get_cache_mode())
        value = cache.get(*args, **kwargs)
        # diskcache keeps one sqlite connection per thread; worker threads
        # never closed theirs (set() already closes after writing)
        if threading.current_thread() is not threading.main_thread():
            cache.close()
        return value
    except Exception as E:
        raise E
    finally:
        lock.release()


def set(*args, auto_close=True, **kwargs):
    global lock
    lock.acquire()
    try:
        if settings.get_settings().cached_disabled:
            return
        global cache
        _check_profile()
        if cache is None:
            cache = Cache(common_paths.getcachepath(), disk=data.get_cache_mode())
        cache.set(*args, **kwargs)
    except Exception as E:
        raise E
    finally:
        lock.release()
    if auto_close:
        close()


def close(*args, **kwargs):
    global lock
    lock.acquire()
    try:
        if settings.get_settings().cached_disabled:
            return None
        global cache
        if cache is None:
            # nothing open to close; opening the cache here would make a dry
            # run copy it again after its copies were removed
            return None
        cache.close(*args, **kwargs)
    except Exception as E:
        raise E
    finally:
        lock.release()


def touch(*args, **kwargs):
    global lock
    lock.acquire()
    try:
        if settings.get_settings().cached_disabled:
            return None
        global cache
        _check_profile()
        if cache is None:
            cache = Cache(common_paths.getcachepath(), disk=data.get_cache_mode())
        cache.touch(*args, **kwargs)

    except Exception as E:
        raise E
    finally:
        lock.release()
