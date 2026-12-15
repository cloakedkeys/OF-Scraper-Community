"""File digests shared by downloads and offline library tools."""

import io


def file_hash(path, block_size=io.DEFAULT_BUFFER_SIZE * 128):
    """Hash the current contents, even if another file used this path earlier."""
    import xxhash

    digest = xxhash.xxh128()
    with open(path, "rb") as source:
        for block in iter(lambda: source.read(block_size), b""):
            digest.update(block)
    return digest.hexdigest()
