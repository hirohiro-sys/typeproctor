"""웹 앱 API: 등록 -> 시험 시작 대조 -> 교수 대시보드 -> 데이터 수집/내보내기."""
import csv
import io

from helpers import person_rows, row_to_events


def _enroll(client, sid="S1", seed=10):
    attempts = [row_to_events(r) for r in person_rows(seed=seed, n=10)]
    return client.post("/api/enroll", json={"student_id": sid, "attempts": attempts})


def test_pages_render(client):
    for path in ("/", "/enroll", "/exam", "/teacher", "/collect"):
        assert client.get(path).status_code == 200, path


def test_enroll_validation(client):
    assert client.post("/api/enroll", json={"attempts": []}).status_code == 400
    few = [row_to_events(r) for r in person_rows(seed=1, n=3)]
    assert client.post("/api/enroll", json={"student_id": "S1", "attempts": few}).status_code == 400
    bad = [row_to_events(r) for r in person_rows(seed=1, n=10)]
    bad[0] = bad[0][:-1]                                   # Enter 가 빠진 입력
    assert client.post("/api/enroll", json={"student_id": "S1", "attempts": bad}).status_code == 400


def test_malformed_json_is_400_not_500(client):
    for url in ("/api/enroll", "/api/verify", "/api/collect", "/api/threshold"):
        r = client.post(url, data="not json", content_type="application/json")
        assert r.status_code in (400, 404), url


def test_verify_flow_and_log(client):
    assert _enroll(client).get_json()["ok"]
    genuine = client.post("/api/verify", json={"student_id": "S1", "events": row_to_events(person_rows(seed=10, n=1)[0])}).get_json()
    impostor = client.post("/api/verify", json={"student_id": "S1",
                                                "events": row_to_events(person_rows(seed=99, n=1, speed=2.5)[0])}).get_json()
    assert genuine["decision"] in ("OK", "REVIEW") and impostor["decision"] in ("OK", "REVIEW")
    assert genuine["distance"] < impostor["distance"]
    log = client.get("/api/results").get_json()
    assert len(log["attempts"]) == 2 and log["students"][0]["student_id"] == "S1"


def test_verify_unknown_student_is_404(client):
    r = client.post("/api/verify", json={"student_id": "nobody", "events": row_to_events(person_rows(seed=1, n=1)[0])})
    assert r.status_code == 404


def test_threshold_is_validated_and_applied(client):
    for bad in ("abc", -1, 0, None, "nan"):
        assert client.post("/api/threshold", json={"threshold": bad}).status_code == 400, bad
    assert client.get("/api/rates?threshold=abc").status_code == 400
    r = client.post("/api/threshold", json={"threshold": 0.01}).get_json()
    assert r["ok"] and r["threshold"] == 0.01
    _enroll(client)
    res = client.post("/api/verify", json={"student_id": "S1", "events": row_to_events(person_rows(seed=10, n=1)[0])}).get_json()
    assert res["threshold"] == 0.01 and res["decision"] == "REVIEW"   # 아주 작은 임계값이면 본인도 확인 필요


def test_collect_and_export(client):
    for i, row in enumerate(person_rows(seed=5, n=3)):
        r = client.post("/api/collect", json={"subject": "me", "events": row_to_events(row)}).get_json()
        assert r["count"] == i + 1
    client.post("/api/collect", json={"subject": "member1", "events": row_to_events(person_rows(seed=6, n=1)[0])})
    rows = list(csv.DictReader(io.StringIO(client.get("/api/export").data.decode())))
    assert [r["subject"] for r in rows] == ["me", "me", "me", "member1"]
    assert [r["attempt"] for r in rows[:3]] == ["1", "2", "3"] and rows[0]["source"] == "collect"
    assert client.post("/api/collect", json={"subject": "", "events": []}).status_code == 400
