import logging

import ofscraper.utils.of_env.of_env as of_env

log = logging.getLogger("shared")


def get_min_posts_batch(total_count, api_type):
    """Estimate posts per worker using this area's configured limit."""
    reasonable_max_key = "REASONABLE_MAX_PAGE"
    if str(api_type).lower() == "messages":
        reasonable_max_key = "REASONABLE_MAX_PAGE_MESSAGES"

    reasonable_max = of_env.getattr(reasonable_max_key)
    min_density_floor = of_env.getattr("MIN_PAGE_POST_COUNT")

    final_min = max(total_count // reasonable_max, min_density_floor)

    log.debug(
        f"[{api_type}] Pagination Density: {final_min} items per task (Total: {total_count})"
    )
    return final_min
