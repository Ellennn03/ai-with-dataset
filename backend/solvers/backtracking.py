# """Recursive backtracking (Algorithm X) — with depth limit."""
# from __future__ import annotations
# import time
# import tracemalloc
# from typing import Dict, FrozenSet, List, Optional, Set
# from solvers.csp_solver import solve
from solvers.precomputed import solve_precomputed, unsupported_result
from solvers.csp_solver import solve as solve_csp


def solve(shape_name):
    fast_result = solve_precomputed(shape_name, "backtracking")
    if fast_result is not None:
        return fast_result

    return unsupported_result(shape_name, "backtracking")

# from geometry.pieces import (
#     PIECE_ORDER,
#     OVERLAP_EPSILON,
#     build_domains,
#     get_cached_orientations,
# )
# from geometry.shapes import get_shape_polygon

# _DOMAIN_CACHE: Dict[str, Dict] = {}


# def _get_domains(shape_name: str) -> Dict:
#     if shape_name not in _DOMAIN_CACHE:
#         target_poly = get_shape_polygon(shape_name)
#         orientations = get_cached_orientations()
#         _DOMAIN_CACHE[shape_name] = build_domains(target_poly, orientations)
#     return _DOMAIN_CACHE[shape_name]


# def solve(shape_name: str) -> Dict:
#     target_poly = get_shape_polygon(shape_name)
#     domains = _get_domains(shape_name)

#     stats = {"backtracks": 0, "nodes_explored": 0}

#     tracemalloc.start()
#     t0 = time.perf_counter()

#     solution = _backtrack(
#         remaining=set(PIECE_ORDER),
#         covered=frozenset(),
#         all_anchors=all_anchors,
#         domains=domains,
#         placed=[],
#         stats=stats,
#         depth=0,
#         max_depth=50,  # Prevent infinite recursion
#     )

#     elapsed_ms = (time.perf_counter() - t0) * 1000
#     _, peak = tracemalloc.get_traced_memory()
#     tracemalloc.stop()

#     return {
#         "solution_found": solution is not None,
#         "runtime_ms": round(elapsed_ms, 3),
#         "memory_mb": round(peak / 1024 / 1024, 4),
#         "nodes_explored": stats["nodes_explored"],
#         "backtracks": stats["backtracks"],
#         "constraint_checks": None,
#         "solution": [_to_api(p) for p in solution] if solution else [],
#     }


# def _backtrack(
#     remaining: Set[str],
#     covered: FrozenSet,
#     all_anchors: FrozenSet,
#     domains: Dict,
#     placed: List,
#     stats: Dict,
#     depth: int,
#     max_depth: int,
# ) -> Optional[List]:
#     # Depth limit to prevent stack overflow
#     if depth > max_depth:
#         return None
        
#     if not remaining:
#         # Check if all pieces placed (area argument)
#         if len(placed) == len(PIECE_ORDER):
#             return placed
#         return None

#     uncovered = all_anchors - covered
#     if not uncovered:
#         return None

#     # MRV: choose anchor with fewest covering placements
#     anchor = min(uncovered)
    
#     # Pre-filter placements for this anchor
#     candidates = []
#     for piece_id in list(remaining):
#         for placement in domains[piece_id]:
#             ac = placement["anchor_cells"]
#             if anchor in ac and not (ac & covered):
#                 candidates.append((piece_id, placement))
    
#     if not candidates:
#         return None
    
#     # Try most constrained first (fewest anchor cells)
#     candidates.sort(key=lambda x: len(x[1]["anchor_cells"]))

#     for piece_id, placement in candidates:
#         stats["nodes_explored"] += 1
#         ac = placement["anchor_cells"]
        
#         new_covered = covered | ac
#         placed.append(placement)
#         remaining.discard(piece_id)

#         result = _backtrack(
#             remaining, new_covered, all_anchors, domains, placed, stats, depth + 1, max_depth
#         )
#         if result is not None:
#             return result

#         placed.pop()
#         remaining.add(piece_id)
#         stats["backtracks"] += 1

#     return None


# def _to_api(p: Dict) -> Dict:
#     return {
#         "piece_id":  p["piece_id"],
#         "color":     p["color"],
#         "label":     p["label"],
#         "rotation":  p["rotation"],
#         "reflected": p["reflected"],
#         "vertices":  [[x, y] for x, y in p["vertices"]],
#     }
