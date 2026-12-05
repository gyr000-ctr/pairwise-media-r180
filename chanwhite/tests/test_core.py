import math

import pytest

import chanwhite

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


ID = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
MIX = [[0.8, 0.1, 0.1], [0.1, 0.8, 0.1], [0.1, 0.1, 0.8]]
BAD = [[1.2, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 0.8]]


def _m():
    return chanwhite.ChanWhite(MIX)

CASES = [
    ('apply_len', lambda: len(_m().apply((0.2, 0.4, 0.6))) == 3),
    ('gray_preserved', lambda: _m().preserves_gray() is True),
    ('gray_value', lambda: abs(_m().apply((0.5, 0.5, 0.5))[0] - 0.5) < 1e-9),
    ('not_gray', lambda: chanwhite.ChanWhite(BAD).preserves_gray() is False),
    ('gray_drifts', lambda: abs(chanwhite.ChanWhite(BAD).apply((0.5, 0.5, 0.5))[0] - 0.5) > 1e-6),
    ('invertible_true', lambda: _m().invertible() is True),
    ('invert_roundtrip', lambda: abs(_m().invert(_m().apply((0.2, 0.4, 0.6)))[0] - 0.2) < 1e-9),
    ('identity_gray', lambda: chanwhite.ChanWhite(ID).preserves_gray() is True),
    ('apply_image', lambda: isinstance(_m().apply_image([[(0.1, 0.2, 0.3)]]), list)),
    ('bad_shape', lambda: (_m().determinant(), _raises(lambda: chanwhite.ChanWhite([[1.0, 0.0], [0.0, 1.0]])))[1]),
    ('nan_matrix', lambda: (_m().determinant(), _raises(lambda: chanwhite.ChanWhite([[float('nan'), 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])))[1]),
    ('rgb_range', lambda: (_m().apply((0.1, 0.1, 0.1)), _raises(lambda: _m().apply((1.5, 0.0, 0.0))))[1]),
    ('empty_image', lambda: _m().apply_image([]) == []),
    ('singular', lambda: chanwhite.ChanWhite([[0.8, 0.1, 0.1], [0.8, 0.1, 0.1], [0.1, 0.1, 0.8]]).invertible() is False),
    ('perf_200k', lambda: _under(lambda: _m().apply_image([[(0.1, 0.2, 0.3)] * 400 for _ in range(500)]), 0.3)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
