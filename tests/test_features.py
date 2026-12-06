"""common/features.py: 브라우저 이벤트 -> 31개 특징 변환과 전처리."""
import math

import numpy as np
import pytest
from helpers import person_rows, row_to_events

from common.features import FEATURE_COLUMNS, KEYS, InvalidAttempt, Scaler, events_to_features, log_transform_row


def test_feature_columns_match_cmu_order():
    assert len(FEATURE_COLUMNS) == 31
    assert FEATURE_COLUMNS[:4] == ["H.period", "DD.period.t", "UD.period.t", "H.t"]
    assert FEATURE_COLUMNS[-1] == "H.Return"
    assert len(KEYS) == 11


def test_roundtrip_events_to_features():
    """특징 -> 이벤트 -> 특징으로 되돌려도 같은 값 (학습과 운영의 계산이 일치)."""
    for row in person_rows(seed=1, n=20):
        back = events_to_features(row_to_events(row))
        assert np.allclose(back, row, atol=1e-9)


def test_overlapping_keys_give_negative_ud():
    row = person_rows(seed=2, n=1)[0].copy()
    row[FEATURE_COLUMNS.index("H.t")] = 0.30            # t 를 다음 키(i)를 누른 뒤에 뗌
    feats = events_to_features(row_to_events(row))
    assert feats[FEATURE_COLUMNS.index("UD.t.i")] < 0


@pytest.mark.parametrize("key", ["Shift", "Eisu", "KanaMode", "HangulMode", "Lang1", "CapsLock"])
def test_modifier_and_input_language_keys_are_ignored(key):
    row = person_rows(seed=3, n=1)[0]
    ev = row_to_events(row)
    ev.insert(5, {"key": key, "down": ev[5]["down"] - 30, "up": ev[5]["up"] + 10})
    assert np.allclose(events_to_features(ev), row)


def _bad_inputs():
    ev = row_to_events(person_rows(seed=4, n=1)[0])
    return {
        "missing_enter": ev[:-1],
        "backspace": ev[:3] + [{"key": "Backspace", "down": 1, "up": 2}] + ev[3:],
        "hangul": [{"key": "ㅅ", "down": 1, "up": 2}] + ev[1:],
        "wrong_order": [ev[1], ev[0]] + ev[2:],
        "up_before_down": [{**ev[0], "up": ev[0]["down"] - 1}] + ev[1:],
        "no_up": [{"key": ev[0]["key"], "down": ev[0]["down"]}] + ev[1:],
        "empty": [],
    }


@pytest.mark.parametrize("name", list(_bad_inputs()))
def test_rejects_invalid_attempts(name):
    with pytest.raises(InvalidAttempt):
        events_to_features(_bad_inputs()[name])


def test_log_transform_skips_ud():
    row = [0.1] * 31
    row[FEATURE_COLUMNS.index("UD.t.i")] = -0.05
    out = log_transform_row(row)
    assert out[FEATURE_COLUMNS.index("H.t")] == pytest.approx(math.log(0.1))
    assert out[FEATURE_COLUMNS.index("UD.t.i")] == -0.05


def test_scaler_standardizes_and_roundtrips_json():
    rows = np.vstack([person_rows(seed=s, n=30) for s in range(5)])
    sc = Scaler.fit(rows)
    Z = sc.transform(rows)
    assert np.allclose(Z.mean(axis=0), 0, atol=1e-4)
    assert np.allclose(Z.std(axis=0), 1, atol=1e-3)
    assert np.allclose(Scaler.from_json(sc.to_json()).transform(rows), Z)
