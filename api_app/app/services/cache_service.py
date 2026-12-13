import hashlib
import json

from threading import RLock
from uuid import uuid4

from flask import current_app

from ..extensions import cache
from .leave_service import list_leaves


CACHE_GENERATION_KEY = "leaves:generation"

cache_lock = RLock()


def get_cache_generation():
    with cache_lock:
        generation = cache.get(CACHE_GENERATION_KEY)

        if generation is None:
            generation = uuid4().hex

            cache.set(
                CACHE_GENERATION_KEY,
                generation,
                timeout=0
            )

        return generation


def build_leave_cache_key(employee, filters, generation):
    normalized_filters = {
        key: (
            value.isoformat()
            if hasattr(value, "isoformat")
            else value
        )
        for key, value in filters.items()
    }

    serialized_filters = json.dumps(
        normalized_filters,
        sort_keys=True,
        separators=(",", ":")
    )

    filter_hash = hashlib.sha256(
        serialized_filters.encode("utf-8")
    ).hexdigest()

    return (
        f"leaves:list:{generation}:"
        f"{employee.role}:{employee.id}:{filter_hash}"
    )


def get_cached_leaves(employee, filters):
    generation = get_cache_generation()

    cache_key = build_leave_cache_key(
        employee,
        filters,
        generation
    )

    cached_data = cache.get(cache_key)

    if cached_data is not None:
        current_app.logger.info(
            "event=cache_hit resource=leave_list "
            "actor_id=%s role=%s",
            employee.id,
            employee.role
        )

        return cached_data, "HIT"

    leaves = list_leaves(employee, filters)

    data = [
        leave.to_dict()
        for leave in leaves
    ]

    with cache_lock:
        if get_cache_generation() == generation:
            cache.set(
                cache_key,
                data,
                timeout=current_app.config[
                    "CACHE_DEFAULT_TIMEOUT"
                ]
            )

    current_app.logger.info(
        "event=cache_miss resource=leave_list "
        "actor_id=%s role=%s",
        employee.id,
        employee.role
    )

    return data, "MISS"


def invalidate_leave_cache():
    with cache_lock:
        cache.set(
            CACHE_GENERATION_KEY,
            uuid4().hex,
            timeout=0
        )

    current_app.logger.info(
        "event=cache_invalidated resource=leave_list"
    )