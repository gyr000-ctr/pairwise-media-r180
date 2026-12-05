import math

import pytest

import histclip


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


IMG = [[0.0, 0.5, 0.5], [1.0, 0.5, 0.0]]


def _h():
    return histclip.HistClip(2, 2.0)

CASES = [
    ("hist_list", lambda: isinstance(_h().histogram(IMG), list)),
    ("clip_list", lambda: isinstance(_h().clip(IMG), list)),
    ("clip_bounded", lambda: (_h().clip(IMG), all(v <= 2.0 + 1e-9 for v in _h().clip(IMG)))[1]),
    ("apply_shape", lambda: (_h().apply(IMG), len(_h().apply(IMG)))[1] == 2),
    ("excess_nonneg", lambda: (_h().clip(IMG), _h().excess())[1] >= 0.0),
    ("hist_sum", lambda: (_h().histogram(IMG), sum(_h().histogram(IMG)))[1] == 6),
    ("bad_tiles", lambda: (_h().excess(), _raises(lambda: histclip.HistClip(0, 2.0)))[1]),
    ("bad_limit", lambda: (_h().excess(), _raises(lambda: histclip.HistClip(2, 0.0)))[1]),
    ("out_of_range", lambda: (_h().clip(IMG), _raises(lambda: _h().clip([[1.5]])))[1]),
    ("nan_pixel", lambda: (_h().clip(IMG), _raises(lambda: _h().clip([[float('nan')]])))[1]),
    ("empty", lambda: (_h().clip(IMG), _h().apply([]) == [])[1]),
    ("excess_float", lambda: (_h().clip(IMG), isinstance(_h().excess(), float))[1]),
    ("clip_len_match", lambda: (_h().clip(IMG), len(_h().clip(IMG)))[1] == len(_h().histogram(IMG))),
    ("deterministic", lambda: (_h().clip(IMG) == _h().clip(IMG))),
    ("perf_200k", lambda: _under(lambda: _h().clip([[0.5] * 400 for _ in range(500)]), 0.25)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
