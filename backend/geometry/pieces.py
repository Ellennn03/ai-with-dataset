# geometry/pieces.py
"""
Exact geometric Tangram piece definitions and domain generation.
NO anchor-grid approximation.
"""

from __future__ import annotations

import math
from typing import Dict, List, Set, Optional, Tuple

from shapely.affinity import rotate, scale as shp_scale, translate
from shapely.geometry import Polygon
from shapely.ops import unary_union

OVERLAP_EPSILON = 1e-8

_H = math.sqrt(2) / 2
_Q = math.sqrt(2) / 4

# Exact Tangram total area = 1
PIECE_DEFINITIONS: Dict[str, Dict] = {
    "big_triangle_1": {
        "vertices": [(0.0, 0.0), (_H, 0.0), (0.0, _H)],
        "color": "#FF6B6B",
        "label": "Big Triangle 1",
    },
    "big_triangle_2": {
        "vertices": [(0.0, 0.0), (_H, 0.0), (0.0, _H)],
        "color": "#4ECDC4",
        "label": "Big Triangle 2",
    },
    "medium_triangle": {
        "vertices": [(0.0, 0.0), (0.5, 0.0), (0.0, 0.5)],
        "color": "#45B7D1",
        "label": "Medium Triangle",
    },
    "small_triangle_1": {
        "vertices": [(0.0, 0.0), (_Q, 0.0), (0.0, _Q)],
        "color": "#96CEB4",
        "label": "Small Triangle 1",
    },
    "small_triangle_2": {
        "vertices": [(0.0, 0.0), (_Q, 0.0), (0.0, _Q)],
        "color": "#FFEAA7",
        "label": "Small Triangle 2",
    },
    "square": {
        "vertices": [(0.0, 0.0), (_Q, 0.0), (_Q, _Q), (0.0, _Q)],
        "color": "#DDA0DD",
        "label": "Square",
    },
    "parallelogram": {
        "vertices": [(0.0, 0.0), (_Q, 0.0), (_Q * 2, _Q), (_Q, _Q)],
        "color": "#FFB347",
        "label": "Parallelogram",
        "can_reflect": True,
    },
}

PIECE_ORDER = [
    "big_triangle_1",
    "big_triangle_2",
    "medium_triangle",
    "small_triangle_1",
    "small_triangle_2",
    "square",
    "parallelogram",
]

ROTATIONS = [0, 45, 90, 135, 180, 225, 270, 315]

POSITION_STEP = 0.025


def normalize_polygon(poly: Polygon) -> Polygon:
    minx, miny, _, _ = poly.bounds
    return translate(poly, -minx, -miny)


def polygon_equal(a: Polygon, b: Polygon) -> bool:
    return a.symmetric_difference(b).area <= OVERLAP_EPSILON


def build_piece_orientations() -> Dict[str, List[Dict]]:
    result: Dict[str, List[Dict]] = {}

    for pid, defn in PIECE_DEFINITIONS.items():
        base = Polygon(defn["vertices"])

        seen: List[Polygon] = []
        variants: List[Dict] = []

        can_reflect = defn.get("can_reflect", False)

        for reflected in ([False, True] if can_reflect else [False]):
            poly = base

            if reflected:
                c = poly.centroid
                poly = shp_scale(poly, xfact=-1, yfact=1, origin=(c.x, c.y))
                poly = normalize_polygon(poly)

            for angle in ROTATIONS:
                rotated = rotate(poly, angle, origin=(0, 0))
                rotated = normalize_polygon(rotated)

                duplicate = False
                for s in seen:
                    if polygon_equal(rotated, s):
                        duplicate = True
                        break

                if duplicate:
                    continue

                seen.append(rotated)

                variants.append({
                    "poly": rotated,
                    "vertices": list(rotated.exterior.coords)[:-1],
                    "rotation": angle,
                    "reflected": reflected,
                })

        result[pid] = variants

    return result


_ORIENTATION_CACHE: Optional[Dict[str, List[Dict]]] = None


def get_cached_orientations():
    global _ORIENTATION_CACHE

    if _ORIENTATION_CACHE is None:
        _ORIENTATION_CACHE = build_piece_orientations()

    return _ORIENTATION_CACHE


def build_domains(
    target_poly: Polygon,
    orientations: Dict[str, List[Dict]],
) -> Dict[str, List[Dict]]:

    domains: Dict[str, List[Dict]] = {}

    tx0, ty0, tx1, ty1 = target_poly.bounds

    for pid in PIECE_ORDER:
        valid = []

        for orient in orientations[pid]:
            poly = orient["poly"]

            minx, miny, maxx, maxy = poly.bounds

            pw = maxx - minx
            ph = maxy - miny

            x_steps = int((tx1 - tx0 - pw) / POSITION_STEP) + 2
            y_steps = int((ty1 - ty0 - ph) / POSITION_STEP) + 2

            for xi in range(x_steps):
                for yi in range(y_steps):

                    dx = tx0 + xi * POSITION_STEP
                    dy = ty0 + yi * POSITION_STEP

                    placed = translate(poly, dx, dy)

                    # Exact containment
                    outside = placed.difference(target_poly).area

                    if outside > OVERLAP_EPSILON:
                        continue

                    valid.append({
                        "piece_id": pid,
                        "poly": placed,
                        "vertices": list(placed.exterior.coords)[:-1],
                        "rotation": orient["rotation"],
                        "reflected": orient["reflected"],
                        "color": PIECE_DEFINITIONS[pid]["color"],
                        "label": PIECE_DEFINITIONS[pid]["label"],
                    })

        domains[pid] = valid

    return domains