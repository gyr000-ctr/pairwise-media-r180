import math

import pytest

import edgearea

def _raises(fn):
    try:
        fn()
    except Exception:
        return True
    return False


def _under(fn, limit):
    import time
    t0 = time.perf_counter()
    fn()
    return (time.perf_counter() - t0) <= limit


IMG = [[0.0, 0.9, 0.0], [0.0, 0.0, 0.0], [0.0, 0.9, 0.0]]


def _e():
    return edgearea.EdgeArea(0.1, 0.5, 2)

CASES = [
    ('detect_list', lambda: isinstance(_e().detect(IMG), list)),
    ('detect_shape', lambda: (_e().detect(IMG), len(_e().detect(IMG)))[1] == 3),
    ('components_int', lambda: isinstance(_e().components(IMG), int)),
    ('small_dropped', lambda: (_e().detect(IMG), _e().dropped() >= 1)[1]),
    ('density_range', lambda: 0.0 <= _e().density(IMG) <= 1.0),
    ('flat_no_edge', lambda: all(v == 0 for row in _e().detect([[0.5] * 4 for _ in range(4)]) for v in row)),
    ('strong_superset', lambda: (_e().strong(IMG), _e().detect(IMG), all(s <= d for rs, rd in zip(_e().strong(IMG), _e().detect(IMG)) for s, d in zip(rs, rd)))[2]),
    ('big_block_kept', lambda: (lambda x: (x.detect([[0.9] * 3 for _ in range(3)]), x.components([[0.9] * 3 for _ in range(3)]))[1] >= 1)(edgearea.EdgeArea(0.1, 0.5, 1))),
    ('bad_order', lambda: (_e().density(IMG), _raises(lambda: edgearea.EdgeArea(0.5, 0.1, 2)))[1]),
    ('bad_area', lambda: (_e().density(IMG), _raises(lambda: edgearea.EdgeArea(0.1, 0.5, 0)))[1]),
    ('out_of_range', lambda: (_e().detect(IMG), _raises(lambda: _e().detect([[1.5]])))[1]),
    ('nan_pixel', lambda: (_e().detect(IMG), _raises(lambda: _e().detect([[float('nan')]])))[1]),
    ('empty', lambda: (_e().detect(IMG), _e().detect([]) == [])[1]),
    ('deterministic', lambda: (_e().detect(IMG) == _e().detect(IMG))),
    ('perf_200k', lambda: _under(lambda: _e().detect([[0.5] * 400 for _ in range(500)]), 0.3)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
