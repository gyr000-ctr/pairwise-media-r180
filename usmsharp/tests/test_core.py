import math

import pytest

import usmsharp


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


IMG = [[0.2, 0.8], [0.5, 0.1]]


def _u():
    return usmsharp.UsmSharp(1, 1.0, 0.05)

CASES = [
    ("apply_list", lambda: isinstance(_u().apply(IMG), list)),
    ("apply_shape", lambda: (_u().apply(IMG), len(_u().apply(IMG)))[1] == 2),
    ("mask_list", lambda: isinstance(_u().mask(IMG), list)),
    ("gain_float", lambda: isinstance(_u().gain(), float)),
    ("clamped_true", lambda: _u().clamped(IMG) is True),
    ("zero_amount_identity", lambda: all(abs(a - b) < 1e-12 for ra, rb in zip(usmsharp.UsmSharp(1, 0.0, 0.05).apply(IMG), IMG) for a, b in zip(ra, rb))),
    ("flat_unchanged", lambda: all(abs(v - 0.5) < 1e-9 for row in _u().apply([[0.5] * 4 for _ in range(4)]) for v in row)),
    ("bad_radius", lambda: (_u().gain(), _raises(lambda: usmsharp.UsmSharp(0, 1.0, 0.05)))[1]),
    ("bad_amount", lambda: (_u().gain(), _raises(lambda: usmsharp.UsmSharp(1, -1.0, 0.05)))[1]),
    ("bad_threshold", lambda: (_u().gain(), _raises(lambda: usmsharp.UsmSharp(1, 1.0, -0.5)))[1]),
    ("out_of_range", lambda: (_u().apply(IMG), _raises(lambda: _u().apply([[1.5]])))[1]),
    ("nan_pixel", lambda: (_u().apply(IMG), _raises(lambda: _u().apply([[float('nan')]])))[1]),
    ("mask_shape", lambda: (_u().mask(IMG), len(_u().mask(IMG)))[1] == 2),
    ("deterministic", lambda: (_u().apply(IMG) == _u().apply(IMG))),
    ("perf_200k", lambda: _under(lambda: _u().apply([[0.5] * 400 for _ in range(500)]), 0.3)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
