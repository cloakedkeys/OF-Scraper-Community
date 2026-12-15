"""The file digest recorded with remove_hash_match.

Imports only xxhash, so offline verification can use it without loading the
scraper's settings.
"""

import io

import xxhash

DEFAULT_BLOCK_SIZE = io.DEFAULT_BUFFER_SIZE * 128


def file_digest(path, block_size=None):
    """Return the xxh128 hex digest of the file at `path`, read in blocks."""
    size = block_size or DEFAULT_BLOCK_SIZE
    hasher = xxhash.xxh128()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(size), b""):
            hasher.update(block)
    return hasher.hexdigest()
