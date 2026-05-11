"""
Flask API for Tangram Solver with SVG shape support.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from geometry.shapes import SHAPE_DEFINITIONS, list_shapes

from solvers import (
    astar_solver,
    backtracking,
    csp_solver,
)

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend")

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")
CORS(app)

SOLVERS = {
    "backtracking": backtracking,
    "csp": csp_solver,
    "astar": astar_solver,
}


@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/shapes", methods=["GET"])
def get_shapes():
    """Return list of all available shapes."""
    return jsonify(list_shapes())


@app.route("/api/shapes/<shape_name>/svg", methods=["GET"])
def get_shape_svg(shape_name):
    """Return the SVG file for a shape."""
    if shape_name not in SHAPE_DEFINITIONS:
        return jsonify({"error": f"Unknown shape {shape_name}"}), 404
    
    return send_from_directory(
        os.path.join(os.path.dirname(__file__), "shapes", "tangrams-svg"),
        f"{shape_name}.svg"
    )


@app.route("/api/solve", methods=["POST"])
def solve():
    """Solve Tangram puzzle for given shape using specified algorithm."""
    data = request.get_json(force=True)
    shape = data.get("shape")
    algorithm = data.get("algorithm", "csp")
    
    if shape not in SHAPE_DEFINITIONS:
        available = list(SHAPE_DEFINITIONS.keys())
        return jsonify({
            "error": f"Unknown shape '{shape}'. Available: {available}",
        }), 400
    
    if algorithm not in SOLVERS:
        return jsonify({
            "error": f"Unknown algorithm {algorithm}",
        }), 400
    
    result = SOLVERS[algorithm].solve(shape)
    result["algorithm"] = algorithm
    
    return jsonify(result)


@app.route("/api/compare", methods=["POST"])
def compare():
    """Compare all solvers on a given shape."""
    data = request.get_json(force=True)
    shape = data.get("shape")
    
    if shape not in SHAPE_DEFINITIONS:
        return jsonify({
            "error": f"Unknown shape {shape}",
        }), 400
    
    results = {}
    for name, solver in SOLVERS.items():
        r = solver.solve(shape)
        r["algorithm"] = name
        results[name] = r
    
    return jsonify({"results": results})


@app.route("/api/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "shapes_loaded": len(SHAPE_DEFINITIONS),
        "shapes": list(SHAPE_DEFINITIONS.keys())
    })


if __name__ == "__main__":
    print(f"Loaded {len(SHAPE_DEFINITIONS)} shapes:")
    for name in SHAPE_DEFINITIONS:
        print(f"  - {name}")
    
    port = int(os.environ.get("PORT", 5002))  # Use 5002 as default instead of 5001
    app.run(
        host="0.0.0.0",
        port=port,
        debug=True,
    )