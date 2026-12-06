"""
공통 특징량 모듈 (학습 노트북과 웹 앱이 "같은 함수"를 사용한다)

- CMU Keystroke Dynamics Benchmark 와 동일한 31개 특징을 정의한다.
- 브라우저에서 받은 원시 키 이벤트(누른 시각/뗀 시각)를 31개 특징으로 변환한다.
- 전처리(로그 변환 + 표준화)를 정의한다.

학습 때와 운영 때 계산이 조금이라도 다르면 모델 성능이 크게 떨어진다.
그래서 이 파일 하나를 노트북과 앱이 함께 import 한다.
"""
from __future__ import annotations

import json
import math
from typing import Dict, List, Sequence

# 확인 코드 (CMU 데이터셋의 비밀번호와 동일)
PASSCODE = ".tie5Roanl"

# CMU 데이터셋의 키 이름 순서 (마지막은 Enter)
# 'R' 은 Shift 를 누른 채 입력하므로 CMU 에서는 "Shift.r" 로 기록되어 있다.
KEYS: List[str] = ["period", "t", "i", "e", "five", "Shift.r", "o", "a", "n", "l", "Return"]

# 브라우저 KeyboardEvent.key 값 -> CMU 키 이름
BROWSER_KEY_TO_CMU: Dict[str, str] = {
    ".": "period", "t": "t", "i": "i", "e": "e", "5": "five",
    "R": "Shift.r", "o": "o", "a": "a", "n": "n", "l": "l", "Enter": "Return",
}


def feature_columns() -> List[str]:
    """CMU CSV 와 같은 순서의 31개 특징 컬럼 이름."""
    cols: List[str] = []
    for i, k in enumerate(KEYS):
        cols.append(f"H.{k}")
        if i + 1 < len(KEYS):
            nxt = KEYS[i + 1]
            cols.append(f"DD.{k}.{nxt}")
            cols.append(f"UD.{k}.{nxt}")
    return cols


FEATURE_COLUMNS: List[str] = feature_columns()
assert len(FEATURE_COLUMNS) == 31


# 입력 언어 전환·수정 키 등은 리듬과 관계없으므로 무시한다.
# (예: Mac 일본어 키보드의 英数=Eisu / かな=KanaMode, 한/영=HangulMode·Lang1, Caps Lock 등)
IGNORED_KEYS = {"Shift", "Eisu", "KanaMode", "KanjiMode", "Alphanumeric", "HangulMode", "HanjaMode",
                "Lang1", "Lang2", "CapsLock", "Meta", "Alt", "Control", "Fn", "Unidentified"}


class InvalidAttempt(ValueError):
    """오타, 누락 등으로 특징을 계산할 수 없는 입력."""


def events_to_features(events: Sequence[dict]) -> List[float]:
    """
    브라우저에서 받은 키 이벤트 목록을 31개 특징(초 단위)으로 변환한다.

    events: [{"key": ".", "down": 1234.5, "up": 1301.2}, ...]  (시각은 ms, performance.now())
      - Shift·입력 언어 전환 키(IGNORED_KEYS)의 이벤트는 무시한다 (CMU 와 동일하게 'R' 을 Shift.r 로 취급).
      - Backspace 가 있거나 입력 문자열이 확인 코드와 다르면 InvalidAttempt.
    """
    seq = []
    for ev in events:
        key = ev.get("key")
        if key in IGNORED_KEYS:
            continue
        if key == "Backspace":
            raise InvalidAttempt("Backspace 가 포함된 입력은 사용할 수 없습니다.")
        if key not in BROWSER_KEY_TO_CMU:
            raise InvalidAttempt(f"확인 코드에 없는 키가 입력되었습니다: {key!r}")
        down, up = ev.get("down"), ev.get("up")
        if down is None or up is None or up < down:
            raise InvalidAttempt("키를 누른/뗀 시각이 올바르지 않습니다.")
        seq.append((BROWSER_KEY_TO_CMU[key], float(down) / 1000.0, float(up) / 1000.0))

    if [k for k, _, _ in seq] != KEYS:
        typed = "".join(ev.get("key", "") for ev in events if ev.get("key") not in IGNORED_KEYS)
        raise InvalidAttempt(f"확인 코드와 다르게 입력되었습니다: {typed!r}")

    feats: List[float] = []
    for i, (_, d, u) in enumerate(seq):
        feats.append(u - d)                       # H  : 누르고 있던 시간
        if i + 1 < len(seq):
            nd = seq[i + 1][1]
            feats.append(nd - d)                  # DD : 누른 뒤 다음 키를 누르기까지
            feats.append(nd - u)                  # UD : 뗀 뒤 다음 키를 누르기까지 (겹쳐 치면 음수)
    return feats


# ---------------------------------------------------------------- 전처리
def _is_positive_col(col: str) -> bool:
    """H 와 DD 는 항상 양수 -> 로그 변환 대상. UD 는 음수가 될 수 있어 제외."""
    return col.startswith("H.") or col.startswith("DD.")


def log_transform_row(row: Sequence[float], use_log: bool = True) -> List[float]:
    if not use_log:
        return [float(v) for v in row]
    out = []
    for col, v in zip(FEATURE_COLUMNS, row, strict=True):
        v = float(v)
        out.append(math.log(max(v, 1e-4)) if _is_positive_col(col) else v)
    return out


class Scaler:
    """평균 0, 표준편차 1 로 맞추는 표준화. JSON 으로 저장해 앱에서도 동일하게 사용한다."""

    def __init__(self, mean: Sequence[float], std: Sequence[float], use_log: bool = True):
        self.mean = [float(m) for m in mean]
        self.std = [float(s) if s > 1e-12 else 1.0 for s in std]
        self.use_log = use_log

    @classmethod
    def fit(cls, rows, use_log: bool = True) -> "Scaler":
        import numpy as np
        X = np.array([log_transform_row(r, use_log) for r in rows], dtype=float)
        return cls(X.mean(axis=0), X.std(axis=0), use_log)

    def transform_row(self, row: Sequence[float]) -> List[float]:
        x = log_transform_row(row, self.use_log)
        return [(v - m) / s for v, m, s in zip(x, self.mean, self.std, strict=True)]

    def transform(self, rows):
        import numpy as np
        return np.array([self.transform_row(r) for r in rows], dtype="float32")

    def to_json(self) -> str:
        return json.dumps({"mean": self.mean, "std": self.std, "use_log": self.use_log,
                           "columns": FEATURE_COLUMNS}, ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, text: str) -> "Scaler":
        d = json.loads(text)
        assert d["columns"] == FEATURE_COLUMNS, "특징 컬럼 순서가 학습 때와 다릅니다."
        return cls(d["mean"], d["std"], d.get("use_log", True))
