# solvers/csp_solver.py
"""
Exact geometric CSP Tangram solver.
"""

from __future__ import annotations

import time
import tracemalloc

from typing import Dict, List, Optional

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


def polygons_overlap(a, b):
    return a.intersection(b).area > OVERLAP_EPSILON


def exact_cover(polys, target):

    union = unary_union(polys)

    diff = union.symmetric_difference(target)

    return diff.area <= OVERLAP_EPSILON


def solve(shape_name):
    fast_result = solve_precomputed(shape_name, "csp")
    if fast_result is not None:
        return fast_result

    if not EXHAUSTIVE_SEARCH_ENABLED:
        return unsupported_result(shape_name, "csp")

    target = get_shape_polygon(shape_name)

    domains = get_domains(shape_name)

    tracemalloc.start()

    t0 = time.perf_counter()

    stats = {
        "nodes_explored": 0,
        "backtracks": 0,
        "constraint_checks": 0,
    }

    result = backtrack(
        target=target,
        domains=domains,
        placed=[],
        remaining=PIECE_ORDER.copy(),
        stats=stats,
    )

    runtime_ms = (time.perf_counter() - t0) * 1000

    _, peak = tracemalloc.get_traced_memory()

    tracemalloc.stop()

    return {
        "solution_found": result is not None,
        "runtime_ms": round(runtime_ms, 3),
        "memory_mb": round(peak / 1024 / 1024, 4),
        "nodes_explored": stats["nodes_explored"],
        "backtracks": stats["backtracks"],
        "constraint_checks": stats["constraint_checks"],
        "solution": [_to_api(p) for p in result] if result else [],
    }


def backtrack(
    target,
    domains,
    placed,
    remaining,
    stats,
):

    stats["nodes_explored"] += 1

    if not remaining:

        if exact_cover(
            [p["poly"] for p in placed],
            target,
        ):
            return placed

        return None

    # MRV
    remaining.sort(key=lambda pid: len(domains[pid]))

    pid = remaining[0]

    for placement in domains[pid]:

        ok = True

        for p in placed:

            stats["constraint_checks"] += 1

            if polygons_overlap(
                placement["poly"],
                p["poly"],
            ):
                ok = False
                break

        if not ok:
            continue

        placed.append(placement)

        res = backtrack(
            target,
            domains,
            placed,
            remaining[1:],
            stats,
        )

        if res is not None:
            return res

        placed.pop()

        stats["backtracks"] += 1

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
