"""Keep repeat scans and the download queue using the same media identity."""


def download_key(media_id, post_id, *, per_post):
    return (media_id, post_id) if per_post else media_id
