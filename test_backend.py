"""Simple backend smoke-test — no external dependencies required."""
import json
import urllib.request
import urllib.error

BASE = 'http://localhost:5001/api'


def request_json(path, payload=None):
    url = BASE + path
    if payload is not None:
        body = json.dumps(payload).encode()
        req = urllib.request.Request(url, data=body,
                                     headers={'Content-Type': 'application/json'},
                                     method='POST')
    else:
        req = urllib.request.Request(url, method='GET')
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.getcode(), json.loads(r.read())


def ok(label):
    print(f'  PASS  {label}')


def fail(label, reason):
    print(f'  FAIL  {label}: {reason}')


def test_shapes():
    code, shapes = request_json('/shapes')
    assert code == 200, f'status {code}'
    assert isinstance(shapes, list) and len(shapes) > 0
    assert all('id' in s and 'label' in s and 'vertices' in s for s in shapes)
    ok(f'GET /shapes — {len(shapes)} shapes returned')
    return [s['id'] for s in shapes]


def test_solve(shape_id, algorithm):
    code, data = request_json('/solve', {'shape': shape_id, 'algorithm': algorithm})
    assert code == 200, f'status {code}'
    assert 'solution_found' in data
    assert 'runtime_ms' in data
    assert 'nodes_explored' in data
    found = data['solution_found']
    ms = data['runtime_ms']
    ok(f'POST /solve shape={shape_id} algo={algorithm} — found={found} time={ms:.1f}ms')
    return data


def test_compare(shape_id):
    code, data = request_json('/compare', {'shape': shape_id})
    assert code == 200, f'status {code}'
    assert 'results' in data
    results = data['results']
    assert set(results.keys()) >= {'backtracking', 'csp', 'astar'}
    ok(f'POST /compare shape={shape_id} — algorithms: {list(results.keys())}')


def test_bad_shape():
    try:
        code, _ = request_json('/solve', {'shape': 'nonexistent', 'algorithm': 'backtracking'})
        assert code == 400, f'expected 400, got {code}'
    except urllib.error.HTTPError as e:
        assert e.code == 400, f'expected 400, got {e.code}'
    ok('POST /solve with bad shape returns 400')


def main():
    print(f'Smoke-testing backend at {BASE}')
    print('Make sure Flask is running:  cd backend && python app.py')
    print('-' * 56)

    passed = failed = 0

    try:
        shape_ids = test_shapes()
        passed += 1
    except Exception as e:
        fail('GET /shapes', e)
        failed += 1
        print('\nBackend not reachable — aborting remaining tests.')
        return

    # Solve with each algorithm on the first available shape
    shape_id = shape_ids[0]
    for algo in ('backtracking', 'csp', 'astar'):
        try:
            test_solve(shape_id, algo)
            passed += 1
        except Exception as e:
            fail(f'POST /solve algo={algo}', e)
            failed += 1

    try:
        test_compare(shape_id)
        passed += 1
    except Exception as e:
        fail('POST /compare', e)
        failed += 1

    try:
        test_bad_shape()
        passed += 1
    except Exception as e:
        fail('bad shape validation', e)
        failed += 1

    print('-' * 56)
    print(f'Results: {passed} passed, {failed} failed')
    if failed == 0:
        print('Backend is working correctly.')
    else:
        print('Some tests failed — check the output above.')


if __name__ == '__main__':
    main()
