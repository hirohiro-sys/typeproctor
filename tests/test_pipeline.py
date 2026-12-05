"""
전체 파이프라인 확인:
  1) CMU 데이터의 한 행을 "브라우저 이벤트"로 되돌린 뒤 features.py 로 다시 계산하면 같은 값이 나오는가
  2) 오타·한글 입력 등은 거부되는가
  3) 웹 앱 API (등록 -> 본인 대조 -> 타인 대조 -> 내보내기) 가 동작하는가
실행: python -m pytest -q tests   (또는 python tests/test_pipeline.py)
"""
import os, sys, tempfile, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "app"))
import pandas as pd
from common.features import FEATURE_COLUMNS, KEYS, events_to_features, InvalidAttempt

CMU_TO_BROWSER = {"period": ".", "t": "t", "i": "i", "e": "e", "five": "5", "Shift.r": "R",
                  "o": "o", "a": "a", "n": "n", "l": "l", "Return": "Enter"}


def row_to_events(row):
    """31개 특징 -> 키별 누른/뗀 시각(ms). 브라우저가 보내는 형식과 같다."""
    t, events = 1000.0, []
    vals = dict(zip(FEATURE_COLUMNS, row))
    for i, k in enumerate(KEYS):
        down, up = t, t + vals[f"H.{k}"] * 1000
        events.append({"key": CMU_TO_BROWSER[k], "down": down, "up": up})
        if i + 1 < len(KEYS):
            t = down + vals[f"DD.{k}.{KEYS[i+1]}"] * 1000
    return events


def load_cmu():
    return pd.read_csv(os.path.join(ROOT, "data", "DSL-StrongPasswordData.csv"))


def test_roundtrip():
    df = load_cmu()
    for _, r in df.sample(200, random_state=0).iterrows():
        row = r[FEATURE_COLUMNS].values.astype(float)
        back = events_to_features(row_to_events(row))
        assert max(abs(a - b) for a, b in zip(back, row)) < 1e-6


def test_shift_is_ignored():
    df = load_cmu(); row = df[FEATURE_COLUMNS].values[0]
    ev = row_to_events(row)
    ev.insert(5, {"key": "Shift", "down": ev[5]["down"] - 30, "up": ev[5]["up"] + 10})
    assert len(events_to_features(ev)) == 31


def test_rejects_bad_input():
    df = load_cmu(); ev = row_to_events(df[FEATURE_COLUMNS].values[0])
    for bad in (ev[:-1], ev[:3] + [{"key": "Backspace", "down": 1, "up": 2}] + ev[3:], [{"key": "ㅅ", "down": 1, "up": 2}] + ev[1:]):
        try:
            events_to_features(bad); assert False, "거부해야 하는 입력"
        except InvalidAttempt:
            pass


def test_app_end_to_end():
    os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db")
    import importlib, db; importlib.reload(db)
    import app as appmod; importlib.reload(appmod)
    c = appmod.app.test_client()
    cfg = json.load(open(os.path.join(ROOT, "models", "config.json")))
    df = load_cmu()
    owner, other = cfg["split"]["test"][0], cfg["split"]["test"][1]
    O = df[df.subject == owner][FEATURE_COLUMNS].values; X = df[df.subject == other][FEATURE_COLUMNS].values
    r = c.post("/api/enroll", json={"student_id": "S1", "attempts": [row_to_events(x) for x in O[:10]], "consent": True}).get_json()
    assert r["ok"], r
    gen = [c.post("/api/verify", json={"student_id": "S1", "events": row_to_events(x)}).get_json() for x in O[200:240]]
    imp = [c.post("/api/verify", json={"student_id": "S1", "events": row_to_events(x)}).get_json() for x in X[200:240]]
    ok_gen = sum(g["decision"] == "OK" for g in gen) / len(gen)
    ok_imp = sum(g["decision"] == "OK" for g in imp) / len(imp)
    print(f"본인 통과율 {ok_gen:.2f} / 타인 통과율 {ok_imp:.2f}")
    assert c.get("/api/results").get_json()["attempts"]
    assert c.get("/api/export").data.decode().startswith("subject,attempt,source,H.period")
    assert c.get("/api/rates?threshold=1.0").get_json()["threshold"] == 1.0
    for p in ("/", "/enroll", "/exam", "/teacher", "/collect"):
        assert c.get(p).status_code == 200, p
    assert c.post("/api/verify", json={"student_id": "nobody", "events": row_to_events(O[0])}).status_code == 404


if __name__ == "__main__":
    for f in (test_roundtrip, test_shift_is_ignored, test_rejects_bad_input, test_app_end_to_end):
        f(); print("OK:", f.__name__)
