from django.core.cache import cache
import logging

logger = logging.getLogger(__name__)

# Cache timeout constants — one place to change them all
PRODUCT_LIST_TIMEOUT = 60 * 15    # 15 minutes
PRODUCT_DETAIL_TIMEOUT = 60 * 30  # 30 minutes
CATEGORY_LIST_TIMEOUT = 60 * 60   # 1 hour


def make_product_list_key(query_params):
    """
    Build a unique cache key from query parameters.
    ?category=electronics&min_price=100 gets its own cache entry
    separate from ?category=clothing
    """
    params = sorted(query_params.items())
    param_string = "&".join(f"{k}={v}" for k, v in params)
    return f"product_list:{param_string}"


def make_product_detail_key(slug):
    return f"product_detail:{slug}"


def make_category_list_key():
    return "category_list"


def invalidate_product_cache(slug=None):
    if slug:
        key = make_product_detail_key(slug)
        cache.delete(key)
        logger.debug(f"Invalidated product detail cache: {slug}")

    # Use delete_pattern if available (django-redis)
    # Fall back to cache.clear() for test environment
    try:
        cache.delete_pattern("storeback:product_list:*")
    except AttributeError:
        # Built-in Redis backend doesn't support delete_pattern
        # In tests this is fine — conftest clears cache anyway
        cache.clear()

    logger.debug("Invalidated product list caches")


def invalidate_category_cache():
    cache.delete(make_category_list_key())
    logger.debug("Invalidated category list cache")