'use strict';

const API_BASE = '/api';
const CANVAS_W = 400, CANVAS_H = 400, PAD = 20;

let shapeMeta = [];
let currentSolution = null;
let canvas, ctx, stepSlider, stepInfo;
let viewBounds = { minX: 0, minY: 0, maxX: 1, maxY: 1 };

// ── Coordinate transform: unit [0,1] → canvas pixels (Y-flip) ──────────────

function toCanvas(x, y) {
    const width = viewBounds.maxX - viewBounds.minX || 1;
    const height = viewBounds.maxY - viewBounds.minY || 1;
    const scale = Math.min((CANVAS_W - 2 * PAD) / width, (CANVAS_H - 2 * PAD) / height);
    const drawW = width * scale;
    const drawH = height * scale;
    const offsetX = (CANVAS_W - drawW) / 2;
    const offsetY = (CANVAS_H - drawH) / 2;

    return [
        offsetX + (x - viewBounds.minX) * scale,
        CANVAS_H - offsetY - (y - viewBounds.minY) * scale,
    ];
}

function getSelectedShapeMeta() {
    const select = document.getElementById('shape-select');
    return shapeMeta.find(s => s.id === select.value);
}

function flattenRings(vertices) {
    if (!vertices || !vertices.length) return [];
    return Array.isArray(vertices[0][0]) ? vertices : [vertices];
}

function setViewBounds(polygons) {
    const points = polygons.flat();
    if (!points.length) {
        viewBounds = { minX: 0, minY: 0, maxX: 1, maxY: 1 };
        return;
    }

    const xs = points.map(p => p[0]);
    const ys = points.map(p => p[1]);
    const minX = Math.min(...xs);
    const minY = Math.min(...ys);
    const maxX = Math.max(...xs);
    const maxY = Math.max(...ys);
    const padX = Math.max((maxX - minX) * 0.05, 0.02);
    const padY = Math.max((maxY - minY) * 0.05, 0.02);

    viewBounds = {
        minX: minX - padX,
        minY: minY - padY,
        maxX: maxX + padX,
        maxY: maxY + padY,
    };
}

function updateViewBounds(includeSolution = false) {
    const meta = getSelectedShapeMeta();
    const polygons = meta ? flattenRings(meta.vertices) : [];
    if (includeSolution && currentSolution) {
        currentSolution.forEach(piece => polygons.push(piece.vertices));
    }
    setViewBounds(polygons);
}

// ── Drawing helpers ──────────────────────────────────────────────────────────

function clearCanvas() {
    ctx.clearRect(0, 0, CANVAS_W, CANVAS_H);
}

function drawPolygon(verts, fillStyle, strokeStyle = 'rgba(0,0,0,0.35)', lineWidth = 1.5) {
    if (!verts || verts.length < 3) return;
    ctx.beginPath();
    const [sx, sy] = toCanvas(verts[0][0], verts[0][1]);
    ctx.moveTo(sx, sy);
    for (let i = 1; i < verts.length; i++) {
        const [px, py] = toCanvas(verts[i][0], verts[i][1]);
        ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.fillStyle = fillStyle;
    ctx.fill();
    ctx.strokeStyle = strokeStyle;
    ctx.lineWidth = lineWidth;
    ctx.stroke();
}

function drawLabel(verts, text) {
    const cx = verts.reduce((s, v) => s + v[0], 0) / verts.length;
    const cy = verts.reduce((s, v) => s + v[1], 0) / verts.length;
    const [lx, ly] = toCanvas(cx, cy);
    ctx.save();
    ctx.fillStyle = 'rgba(0,0,0,0.75)';
    ctx.font = 'bold 8px sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, lx, ly);
    ctx.restore();
}

// Draw target shape outline (called on page load and shape change)
function drawTargetShape() {
    clearCanvas();
    updateViewBounds(false);
    const meta = getSelectedShapeMeta();
    if (!meta) return;
    const groups = flattenRings(meta.vertices);
    groups.forEach(ring => drawPolygon(ring, 'rgba(67,97,238,0.08)', '#4361ee', 2));
}

// Draw pieces up to `step` index on top of target outline
function drawSolution(step) {
    clearCanvas();
    updateViewBounds(true);
    // target outline as faint grey guide
    const meta = getSelectedShapeMeta();
    if (meta) {
        const groups = flattenRings(meta.vertices);
        groups.forEach(ring => drawPolygon(ring, 'rgba(0,0,0,0)', '#ddd', 1));
    }
    if (!currentSolution) return;
    const pieces = currentSolution.slice(0, step);
    pieces.forEach(p => {
        drawPolygon(p.vertices, p.color, 'rgba(0,0,0,0.3)', 1.5);
        drawLabel(p.vertices, p.label.replace(' Triangle', ' Tri').replace('Parallelogram', 'Para'));
    });
}

// ── API calls ────────────────────────────────────────────────────────────────

async function loadShapes() {
    const res = await fetch(`${API_BASE}/shapes`);
    if (!res.ok) throw new Error(`GET /shapes returned ${res.status}`);
    shapeMeta = await res.json();
    const select = document.getElementById('shape-select');
    select.innerHTML = '';
    shapeMeta.forEach(s => {
        const opt = document.createElement('option');
        opt.value = s.id;
        opt.textContent = s.label;
        select.appendChild(opt);
    });
    drawTargetShape();
}

async function onSolve() {
    const shape = document.getElementById('shape-select').value;
    const algorithm = document.getElementById('algorithm-select').value;
    const loading = document.getElementById('loading');
    const btn = document.getElementById('solve-btn');

    loading.style.display = 'block';
    btn.disabled = true;
    currentSolution = null;
    stepSlider.value = 0;
    stepSlider.disabled = true;
    stepInfo.textContent = '0/0';

    try {
        if (algorithm === 'compare') {
            await runCompare(shape);
        } else {
            await runSingle(shape, algorithm);
        }
    } catch (err) {
        console.error(err);
        alert('Error: ' + err.message + '\n\nMake sure the Flask server is running:\n  cd backend && python app.py');
    } finally {
        loading.style.display = 'none';
        btn.disabled = false;
    }
}

async function runSingle(shape, algorithm) {
    const res = await fetch(`${API_BASE}/solve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ shape, algorithm }),
    });
    if (!res.ok) {
        const body = await res.text();
        throw new Error(`Solver failed (${res.status}): ${body}`);
    }
    const data = await res.json();
    updateTable([data]);

    if (data.solution_found && data.solution?.length) {
        currentSolution = data.solution;
        setupSlider();
        drawSolution(currentSolution.length);
    } else {
        drawTargetShape();
        ctx.save();
        ctx.fillStyle = '#ef4444';
        ctx.font = 'bold 17px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(data.message ? 'No exact layout for this shape' : 'No solution found', CANVAS_W / 2, CANVAS_H / 2);
        ctx.restore();
    }
}

async function runCompare(shape) {
    const res = await fetch(`${API_BASE}/compare`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ shape }),
    });
    if (!res.ok) {
        const body = await res.text();
        throw new Error(`Compare failed (${res.status}): ${body}`);
    }
    const data = await res.json();
    // API returns { results: { backtracking: {...}, csp: {...}, astar: {...} } }
    const rows = Object.values(data.results);
    updateTable(rows);

    const winner = rows.find(r => r.solution_found && r.solution?.length);
    if (winner) {
        currentSolution = winner.solution;
        setupSlider();
        drawSolution(currentSolution.length);
    } else {
        drawTargetShape();
        ctx.save();
        ctx.fillStyle = '#ef4444';
        ctx.font = 'bold 17px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('No exact layout for this shape', CANVAS_W / 2, CANVAS_H / 2);
        ctx.restore();
    }
}

// ── UI helpers ───────────────────────────────────────────────────────────────

function setupSlider() {
    stepSlider.max = currentSolution.length;
    stepSlider.value = currentSolution.length;
    stepSlider.disabled = false;
    stepInfo.textContent = `${currentSolution.length}/${currentSolution.length}`;
}

const ALGO_LABELS = {
    backtracking: 'Backtracking',
    csp: 'CSP (Forward Checking)',
    astar: 'A* Search',
};

function updateTable(rows) {
    const tbody = document.querySelector('#results-table tbody');
    tbody.innerHTML = '';
    rows.forEach(r => {
        const tr = tbody.insertRow();
        tr.insertCell(0).textContent = ALGO_LABELS[r.algorithm] || r.algorithm;
        const solvedCell = tr.insertCell(1);
        solvedCell.textContent = r.solution_found ? 'Yes' : 'No';
        solvedCell.style.color = r.solution_found ? '#16a34a' : '#dc2626';
        solvedCell.style.fontWeight = '600';
        tr.insertCell(2).textContent = r.runtime_ms != null ? r.runtime_ms.toFixed(2) : '—';
        tr.insertCell(3).textContent = r.memory_mb != null ? r.memory_mb.toFixed(4) : '—';
        tr.insertCell(4).textContent = r.nodes_explored ?? '—';
        tr.insertCell(5).textContent = r.backtracks ?? '—';
        tr.insertCell(6).textContent = r.constraint_checks ?? '—';
    });
}

// ── Initialisation ───────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', async () => {
    canvas = document.getElementById('solution-canvas');
    ctx = canvas.getContext('2d');
    stepSlider = document.getElementById('step-slider');
    stepInfo = document.getElementById('step-info');

    stepSlider.addEventListener('input', () => {
        const step = parseInt(stepSlider.value);
        drawSolution(step);
        stepInfo.textContent = `${step}/${currentSolution ? currentSolution.length : 0}`;
    });

    document.getElementById('shape-select').addEventListener('change', () => {
        currentSolution = null;
        stepSlider.value = 0;
        stepSlider.disabled = true;
        stepInfo.textContent = '0/0';
        drawTargetShape();
    });

    document.getElementById('solve-btn').addEventListener('click', onSolve);

    try {
        await loadShapes();
    } catch (err) {
        console.error(err);
        alert('Cannot connect to backend.\n\nStart it with:\n  cd backend\n  python app.py');
    }
});
