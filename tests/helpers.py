"""테스트용 도우미: 31개 특징 <-> 브라우저 키 이벤트 변환, 가상의 타자 리듬 생성."""
from __future__ import annotations

import numpy as np

from common.features import FEATURE_COLUMNS, KEYS

CMU_TO_BROWSER = {"period": ".", "t": "t", "i": "i", "e": "e", "five": "5", "Shift.r": "R",
                  "o": "o", "a": "a", "n": "n", "l": "l", "Return": "Enter"}


def row_to_events(row, start_ms: float = 1000.0) -> list[dict]:
    """31개 특징(초) -> 키별 누른/뗀 시각(ms). 브라우저(keystroke.js)가 보내는 형식과 같다."""
    vals = dict(zip(FEATURE_COLUMNS, row, strict=True))
    t, events = start_ms, []
    for i, k in enumerate(KEYS):
        events.append({"key": CMU_TO_BROWSER[k], "down": t, "up": t + vals[f"H.{k}"] * 1000})
        if i + 1 < len(KEYS):
            t += vals[f"DD.{k}.{KEYS[i + 1]}"] * 1000
    return events


def person_rows(seed: int, n: int, speed: float = 1.0, noise: float = 0.05) -> np.ndarray:
    """가상의 한 사람이 확인 코드를 n회 입력한 31개 특징. speed > 1 이면 느리게 친다."""
    rng = np.random.RandomState(seed)
    hold = rng.uniform(0.06, 0.13, len(KEYS)) * speed           # 키마다 누르고 있는 시간
    gap = rng.uniform(0.12, 0.40, len(KEYS) - 1) * speed        # 다음 키를 누르기까지
    rows = []
    for _ in range(n):
        h = hold * rng.lognormal(0, noise, hold.shape)
        dd = gap * rng.lognormal(0, noise, gap.shape)
        row = []
        for i in range(len(KEYS)):
            row.append(h[i])
            if i + 1 < len(KEYS):
                row += [dd[i], dd[i] - h[i]]                     # DD, UD
        rows.append(row)
    return np.asarray(rows)
