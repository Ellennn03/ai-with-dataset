"""Convert raw SVG files to clean Tangram shapes."""

import os
import sys
import math
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from geometry.svg_loader import SVGShapeLoader


def convert_raw_svg_to_shape(input_path: str, output_path: str, visualize: bool = False):
    """
    Convert a raw SVG (with multiple polygons) to a clean shape file.
    
    Args:
        input_path: Path to raw SVG file
        output_path: Path to save cleaned SVG
        visualize: Print shape details
    """
    loader = SVGShapeLoader(os.path.dirname(input_path))
    
    # Load and process shape
    shape_name = Path(input_path).stem
    polygon = loader.load_svg_shape(shape_name)
    
    if polygon is None:
        print(f"Failed to process {input_path}")
        return False
    
    # Create clean SVG
    coords = list(polygon.exterior.coords)
    
    # Normalize to positive coordinates
    min_x = min(p[0] for p in coords)
    min_y = min(p[1] for p in coords)
    coords = [(p[0] - min_x, p[1] - min_y) for p in coords]
    
    # Create SVG path
    path_data = f"M {coords[0][0]},{coords[0][1]}"
    for x, y in coords[1:]:
        path_data += f" L {x},{y}"
    path_data += " Z"
    
    # Get bounds for viewBox
    max_x = max(p[0] for p in coords)
    max_y = max(p[1] for p in coords)
    
    svg_content = f'''<?xml version="1.0" encoding="utf-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {max_x + 10} {max_y + 10}">
  <path d="{path_data}" fill="none" stroke="black" stroke-width="2"/>
</svg>
'''
    
    with open(output_path, 'w') as f:
        f.write(svg_content)
    
    if visualize:
        print(f"Shape: {shape_name}")
        print(f"  Area: {polygon.area:.6f}")
        print(f"  Vertices: {len(coords)}")
        print(f"  Bounds: ({min_x:.2f}, {min_y:.2f}) to ({max_x:.2f}, {max_y:.2f})")
    
    return True


def batch_convert(input_dir: str, output_dir: str):
    """Convert all SVG files in a directory."""
    input_dir = Path(input_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    svg_files = list(input_dir.glob("*.svg"))
    
    if not svg_files:
        print(f"No SVG files found in {input_dir}")
        return
    
    print(f"Found {len(svg_files)} SVG files to convert")
    print("-" * 50)
    
    success_count = 0
    for svg_path in svg_files:
        output_path = output_dir / svg_path.name
        if convert_raw_svg_to_shape(str(svg_path), str(output_path), visualize=True):
            success_count += 1
        print()
    
    print("=" * 50)
    print(f"Converted {success_count}/{len(svg_files)} shapes")
    print(f"Saved to: {output_dir}")


if __name__ == "__main__":
    # Example: Convert raw SVG to shape
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
        output_file = sys.argv[2] if len(sys.argv) > 2 else f"shapes/{Path(input_file).name}"
        convert_raw_svg_to_shape(input_file, output_file, visualize=True)
    else:
        print("Usage: python svg_to_shape.py <input.svg> [output.svg]")