# solvers/astar_solver.py
"""
A* with exact geometry.
"""

from __future__ import annotations

import heapq
import time
import tracemalloc

from shapely.ops import unary_union

from geometry.pieces import (
    PIECE_ORDER,
    OVERLAP_EPSILON,
    build_domains,
    get_cached_orientations,
)

from geometry.shapes import get_shape_polygon
from solvers.precomputed import solve_precomputed, unsupported_result

_DOMAIN_CACHE = {}
EXHAUSTIVE_SEARCH_ENABLED = True


def get_domains(shape_name):

    if shape_name not in _DOMAIN_CACHE:

        target = get_shape_polygon(shape_name)

        _DOMAIN_CACHE[shape_name] = build_domains(
            target,
            get_cached_orientations(),
        )

    return _DOMAIN_CACHE[shape_name]


def overlap(a, b):
    return a.intersection(b).area > OVERLAP_EPSILON


def exact_cover(polys, target):

    union = unary_union(polys)

    return (
        union.symmetric_difference(target).area
        <= OVERLAP_EPSILON
    )


def solve(shape_name):
    fast_result = solve_precomputed(shape_name, "astar")
    if fast_result is not None:
        return fast_result

    if not EXHAUSTIVE_SEARCH_ENABLED:
        return unsupported_result(shape_name, "astar")

    target = get_shape_polygon(shape_name)

    domains = get_domains(shape_name)

    tracemalloc.start()

    t0 = time.perf_counter()

    stats = {
        "nodes_explored": 0,
        "backtracks": 0,
    }

    result = astar(target, domains, stats)

    runtime_ms = (time.perf_counter() - t0) * 1000

    _, peak = tracemalloc.get_traced_memory()

    tracemalloc.stop()

    return {
        "solution_found": result is not None,
        "runtime_ms": round(runtime_ms, 3),
        "memory_mb": round(peak / 1024 / 1024, 4),
        "nodes_explored": stats["nodes_explored"],
        "backtracks": stats["backtracks"],
        "constraint_checks": None,
        "solution": [_to_api(p) for p in result] if result else [],
    }


def astar(target, domains, stats):

    heap = []

    counter = 0

    heapq.heappush(
        heap,
        (
            0,
            counter,
            [],
            PIECE_ORDER.copy(),
        ),
    )

    while heap:

        _, _, placed, remaining = heapq.heappop(heap)

        stats["nodes_explored"] += 1

        if not remaining:

            if exact_cover(
                [p["poly"] for p in placed],
                target,
            ):
                return placed

            continue

        pid = remaining[0]

        for placement in domains[pid]:

            valid = True

            for p in placed:

                if overlap(
                    placement["poly"],
                    p["poly"],
                ):
                    valid = False
                    break

            if not valid:
                continue

            new_placed = placed + [placement]

            new_remaining = remaining[1:]

            g = len(new_placed)
            h = len(new_remaining)

            counter += 1

            heapq.heappush(
                heap,
                (
                    g + h,
                    counter,
                    new_placed,
                    new_remaining,
                ),
            )

    return None


def _to_api(p):

    return {
        "piece_id": p["piece_id"],
        "color": p["color"],
        "label": p["label"],
        "rotation": p["rotation"],
        "reflected": p["reflected"],
        "vertices": [[x, y] for x, y in p["vertices"]],
    }
