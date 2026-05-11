"""Precomputed solutions for known shapes."""

from __future__ import annotations

import time
import tracemalloc
from typing import Dict, List, Optional

from geometry.pieces import PIECE_DEFINITIONS

# Only keep precomputed for shapes that are hard to solve
PRECOMPUTED_SOLUTIONS = {}  # Add if needed for specific shapes


def solve_precomputed(shape_name: str, algorithm: str) -> Optional[Dict]:
    """Check if shape has a precomputed solution."""
    if shape_name not in PRECOMPUTED_SOLUTIONS:
        return None
    
    layout = PRECOMPUTED_SOLUTIONS[shape_name]
    
    tracemalloc.start()
    t0 = time.perf_counter()
    
    solution: List[Dict] = []
    for piece_id, vertices, rotation, reflected in layout:
        definition = PIECE_DEFINITIONS[piece_id]
        solution.append({
            "piece_id": piece_id,
            "color": definition["color"],
            "label": definition["label"],
            "rotation": rotation,
            "reflected": reflected,
            "vertices": vertices,
        })
    
    runtime_ms = (time.perf_counter() - t0) * 1000
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    return {
        "solution_found": True,
        "runtime_ms": round(runtime_ms, 3),
        "memory_mb": round(peak / 1024 / 1024, 4),
        "nodes_explored": len(solution),
        "backtracks": 0,
        "constraint_checks": 0 if algorithm == "csp" else None,
        "solution": solution,
    }


def unsupported_result(shape_name: str, algorithm: str) -> Dict:
    """Return unsupported result for shapes without known solutions."""
    return {
        "solution_found": False,
        "runtime_ms": 0.0,
        "memory_mb": 0.0,
        "nodes_explored": 0,
        "backtracks": 0,
        "constraint_checks": 0 if algorithm == "csp" else None,
        "solution": [],
        "message": f"No solution found for '{shape_name}'.",
    }