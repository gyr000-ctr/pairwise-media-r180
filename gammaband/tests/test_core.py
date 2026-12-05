import math

import pytest

import gammaband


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


IMG = [[(0.0, 0.5, 1.0), (1.0, 0.25, 0.0)]]


def _g():
    return gammaband.GammaBand([1.0, 2.0, 0.5], 1024)

CASES = [
    ("lookup_float", lambda: isinstance(_g().lookup(0.5, 0), float)),
    ("endpoint_zero", lambda: abs(_g().lookup(0.0, 1)) < 1e-9),
    ("endpoint_one", lambda: abs(_g().lookup(1.0, 1) - 1.0) < 1e-9),
    ("channel_differs", lambda: abs(_g().lookup(0.5, 0) - _g().lookup(0.5, 1)) > 1e-6),
    ("monotone_true", lambda: _g().monotone(0) is True),
    ("inverse_roundtrip", lambda: abs(_g().inverse(_g().lookup(0.4, 1), 1) - 0.4) < 0.01),
    ("apply_shape", lambda: (_g().apply_image(IMG), len(_g().apply_image(IMG)))[1] == 2),
    ("apply_channel", lambda: (_g().apply_image(IMG), len(_g().apply_image(IMG)[0][0]))[1] == 3),
    ("bad_len", lambda: (_g().lookup(0.5, 0), _raises(lambda: gammaband.GammaBand([1.0, 1.0], 1024)))[1]),
    ("bad_gamma", lambda: (_g().lookup(0.5, 0), _raises(lambda: gammaband.GammaBand([0.0, 1.0, 1.0], 1024)))[1]),
    ("bad_levels", lambda: (_g().lookup(0.5, 0), _raises(lambda: gammaband.GammaBand([1.0, 1.0, 1.0], 0)))[1]),
    ("v_range", lambda: (_g().lookup(0.5, 0), _raises(lambda: _g().lookup(1.5, 0)))[1]),
    ("nan_pixel", lambda: (_g().lookup(0.5, 0), _raises(lambda: _g().apply_image([[(float('nan'), 0.0, 0.0)]])))[1]),
    ("deterministic", lambda: (_g().lookup(0.3, 2) == _g().lookup(0.3, 2))),
    ("perf_200k", lambda: _under(lambda: _g().apply_image([[(0.5, 0.5, 0.5)] * 400 for _ in range(500)]), 0.25)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
