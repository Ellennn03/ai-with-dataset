"""
Load Tangram target shapes from SVG files.
"""

from __future__ import annotations

import os
import math
from typing import Dict, List, Optional, Tuple

# Try to import required libraries
try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False
    print("Warning: numpy not installed. Install with: pip install numpy")

try:
    import svgpathtools
    SVGPATH_AVAILABLE = True
except ImportError:
    SVGPATH_AVAILABLE = False
    print("Warning: svgpathtools not installed. Install with: pip install svgpathtools")

try:
    from shapely.geometry import Polygon, MultiPolygon
    from shapely.ops import unary_union
    from shapely.affinity import scale as shp_scale, translate
    SHAPELY_AVAILABLE = True
except ImportError:
    SHAPELY_AVAILABLE = False
    print("Warning: shapely not installed. Install with: pip install shapely")

TARGET_AREA = 1.0
AREA_TOLERANCE = 0.1  # More tolerant for initial loading


class SVGShapeLoader:
    """Load and normalize shapes from SVG files."""
    
    def __init__(self, shapes_dir: str = "shapes"):
        self.shapes_dir = shapes_dir
        self._shape_cache: Dict[str, Dict] = {}
        
        # Create shapes directory if it doesn't exist
        if not os.path.exists(shapes_dir):
            os.makedirs(shapes_dir, exist_ok=True)
            print(f"Created shapes directory: {shapes_dir}")
            self._create_sample_shape()
    
    def _create_sample_shape(self):
        """Create a sample square shape if no shapes exist."""
        sample_path = os.path.join(self.shapes_dir, "square.svg")
        if not os.path.exists(sample_path):
            sample_svg = '''<?xml version="1.0" encoding="utf-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
  <polygon points="10,10 90,10 90,90 10,90" fill="none" stroke="black" stroke-width="2"/>
</svg>'''
            with open(sample_path, 'w') as f:
                f.write(sample_svg)
            print(f"Created sample shape: {sample_path}")
    
    def list_available_shapes(self) -> List[str]:
        """Return list of SVG files in shapes directory."""
        if not os.path.exists(self.shapes_dir):
            return []
        
        svg_files = []
        for f in os.listdir(self.shapes_dir):
            if f.endswith('.svg') and not f.startswith('_'):
                svg_files.append(f[:-4])
        
        return sorted(svg_files)
    
    def load_svg_shape(self, shape_name: str) -> Optional[any]:
        """Load shape from SVG file."""
        if not SHAPELY_AVAILABLE:
            print("Shapely not available, cannot load shapes")
            return None
            
        svg_path = os.path.join(self.shapes_dir, f"{shape_name}.svg")
        
        if not os.path.exists(svg_path):
            print(f"SVG file not found: {svg_path}")
            return None
        
        try:
            # For simple polygon SVGs, parse manually
            with open(svg_path, 'r') as f:
                content = f.read()
            
            # Extract polygon points
            import re
            polygon_pattern = r'<polygon[^>]*points=["\']([^"\']*)["\']'
            polygons_found = re.findall(polygon_pattern, content, re.IGNORECASE)
            
            if not polygons_found:
                # Try path pattern
                path_pattern = r'<path[^>]*d=["\']([^"\']*)["\']'
                paths_found = re.findall(path_pattern, content, re.IGNORECASE)
                if paths_found:
                    return self._parse_svg_path(paths_found[0])
                return None
            
            # Parse ALL polygons separately and combine them using union
            all_polygons = []
            for points_str in polygons_found:
                points = self._parse_points_string(points_str)
                if points and len(points) >= 3:
                    poly = Polygon(points)
                    if poly.is_valid and poly.area > 0:
                        all_polygons.append(poly)
            
            if not all_polygons:
                return None
            
            # Combine all polygons into one using unary_union
            combined_poly = unary_union(all_polygons)
            
            # Handle MultiPolygon result - convert to single polygon using convex hull or union of all
            if isinstance(combined_poly, MultiPolygon):
                # Get the convex hull of all polygons as the target shape
                combined_poly = combined_poly.convex_hull
            
            if combined_poly.is_valid and combined_poly.area > 0:
                # Normalize to area = 1
                scale_factor = math.sqrt(TARGET_AREA / combined_poly.area)
                poly = shp_scale(combined_poly, xfact=scale_factor, yfact=scale_factor, origin=(0, 0))
                
                # Translate to origin
                minx, miny, _, _ = poly.bounds
                poly = translate(poly, -minx, -miny)
                
                return poly
            
            return None
            
        except Exception as e:
            print(f"Error parsing {svg_path}: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _parse_points_string(self, points_str: str) -> List[Tuple[float, float]]:
        """Parse SVG points string into list of (x,y) tuples."""
        points = []
        # Split by space or comma
        parts = points_str.strip().replace(',', ' ').split()
        
        for i in range(0, len(parts) - 1, 2):
            try:
                x = float(parts[i])
                y = float(parts[i + 1])
                points.append((x, y))
            except (ValueError, IndexError):
                continue
        
        return points
    
    def _parse_svg_path(self, path_str: str) -> Optional[any]:
        """Parse SVG path data into polygon."""
        import re
        
        # Extract all coordinate pairs
        coord_pattern = r'([+-]?\d*\.?\d+)[, ]+([+-]?\d*\.?\d+)'
        matches = re.findall(coord_pattern, path_str)
        
        if matches:
            points = [(float(x), float(y)) for x, y in matches]
            if len(points) >= 3:
                from shapely.geometry import Polygon
                from shapely.affinity import scale as shp_scale, translate
                import math
                
                poly = Polygon(points)
                if poly.is_valid and poly.area > 0:
                    scale_factor = math.sqrt(TARGET_AREA / poly.area)
                    poly = shp_scale(poly, xfact=scale_factor, yfact=scale_factor, origin=(0, 0))
                    minx, miny, _, _ = poly.bounds
                    poly = translate(poly, -minx, -miny)
                    return poly
        
        return None
    
    def get_shape_definition(self, shape_name: str) -> Optional[Dict]:
        """Get complete shape definition."""
        if not SHAPELY_AVAILABLE:
            return None
            
        if shape_name in self._shape_cache:
            return self._shape_cache[shape_name]
        
        polygon = self.load_svg_shape(shape_name)
        
        if polygon is None:
            return None
        
        # Format vertices for API
        vertices = self._polygon_to_vertices(polygon)
        
        definition = {
            "id": shape_name,
            "label": shape_name.replace("_", " ").title(),
            "polygon": polygon,
            "area": polygon.area,
            "vertices": vertices,
        }
        
        self._shape_cache[shape_name] = definition
        return definition
    
    def _polygon_to_vertices(self, polygon) -> List[List[List[float]]]:
        """Convert polygon to vertices format."""
        coords_list = []
        
        # Handle both Polygon and MultiPolygon
        if isinstance(polygon, MultiPolygon):
            for poly in polygon.geoms:
                coords = list(poly.exterior.coords)
                coords = [[round(x, 6), round(y, 6)] for x, y in coords]
                coords_list.append(coords)
        else:
            # Single Polygon
            coords = list(polygon.exterior.coords)
            coords = [[round(x, 6), round(y, 6)] for x, y in coords]
            coords_list.append(coords)
        
        return coords_list


# Global loader instance
_loader = None


def get_loader(shapes_dir: str = "shapes") -> SVGShapeLoader:
    """Get or create SVG loader singleton."""
    global _loader
    if _loader is None:
        _loader = SVGShapeLoader(shapes_dir)
    return _loader