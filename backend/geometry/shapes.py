"""
Tangram target shapes loaded from SVG files.
"""

from __future__ import annotations

import os
import math
from typing import Dict, List, Optional

# Try to import shapely, handle if not installed
try:
    from shapely.geometry import Polygon
    from shapely.affinity import scale as shp_scale, translate
    SHAPELY_AVAILABLE = True
except ImportError:
    SHAPELY_AVAILABLE = False
    print("Warning: shapely not installed. Install with: pip install shapely")

# Import SVG loader
from geometry.svg_loader import get_loader

# Get shapes directory
SHAPES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "shapes", "tangrams-svg")
_loader = get_loader(SHAPES_DIR)

# Cache for shape definitions
SHAPE_DEFINITIONS: Dict[str, Dict] = {}


def load_available_shapes() -> Dict[str, Dict]:
    """Load all SVG shapes from the shapes directory."""
    global SHAPE_DEFINITIONS
    
    shape_names = _loader.list_available_shapes()
    
    if not shape_names:
        print(f"No SVG files found in {SHAPES_DIR}")
        print(f"Please add SVG files to: {SHAPES_DIR}")
        return {}
    
    print(f"Found {len(shape_names)} shape files: {shape_names}")
    
    for name in shape_names:
        definition = _loader.get_shape_definition(name)
        if definition is not None:
            SHAPE_DEFINITIONS[name] = definition
            print(f"  ✓ Loaded '{name}' (area: {definition['area']:.4f})")
        else:
            print(f"  ✗ Failed to load '{name}'")
    
    return SHAPE_DEFINITIONS


def get_shape_polygon(shape_name: str):
    """Get polygon for a shape by name."""
    if not SHAPELY_AVAILABLE:
        return None
        
    if shape_name not in SHAPE_DEFINITIONS:
        definition = _loader.get_shape_definition(shape_name)
        if definition:
            SHAPE_DEFINITIONS[shape_name] = definition
        else:
            return None
    
    return SHAPE_DEFINITIONS[shape_name]["polygon"]


def list_shapes() -> List[Dict]:
    """List all available shapes with metadata."""
    if not SHAPE_DEFINITIONS:
        load_available_shapes()
    
    result = []
    for name, definition in SHAPE_DEFINITIONS.items():
        result.append({
            "id": name,
            "label": definition["label"],
            "area": round(definition["area"], 6),
            "vertices": definition.get("vertices", []),
        })
    
    # Add debug info
    print(f"list_shapes returning {len(result)} shapes")
    
    return result


# Load shapes on module import
load_available_shapes()