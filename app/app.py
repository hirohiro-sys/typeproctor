"""
TypeProctor (타자 감독관) — 타자 리듬으로 대리시험을 잡아내는 웹 앱

화면
  /            시작 화면
  /enroll      학생: 확인 코드 10회 입력으로 등록
  /exam        학생: 시험 시작 시 확인 코드 1회 입력 -> OK / 확인 필요
  /teacher     교수: 대조 로그, 확인 필요 목록, 임계값 슬라이더
  /collect     팀: 재학습·재평가용 타자 데이터 수집

API
  POST /api/enroll      {student_id, attempts: [[event...] x N], consent}
  POST /api/verify      {student_id, events: [event...], consent}
  GET  /api/results     대조 로그
  POST /api/threshold   {threshold}
  GET  /api/rates?threshold=   임계값별 본인 거부율/타인 통과율 (테스트 10명 기준)
  POST /api/collect     {subject, events}
  GET  /api/export      수집 데이터 CSV (노트북 10장에서 사용)
"""
from __future__ import annotations

import csv
import io
import os
import sys

from flask import Flask, Response, jsonify, render_template, request

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from common.features import FEATURE_COLUMNS, PASSCODE, InvalidAttempt  # noqa: E402

import db  # noqa: E402
from inference import Verifier  # noqa: E402

app = Flask(__name__)
verifier = Verifier()
ENROLL_COUNT = int(verifier.config.get("enroll_count", 10))


# 앱의 기본 임계값. 환경변수 APP_THRESHOLD 가 있으면 그것을 쓴다 (docker-compose.yml 에서 지정).
# 실험 7 (팀 자체 데이터): 모델의 기본값 1.277 에서는 타인 통과율 96.7% → 데모·운영용으로 0.6 (자체 데이터의 EER 지점 부근)
DEFAULT_THRESHOLD = float(os.environ.get("APP_THRESHOLD") or verifier.config["threshold"])


def current_threshold() -> float:
    return float(db.get_setting("threshold", DEFAULT_THRESHOLD))


def bad_request(msg, code=400):
    return jsonify({"ok": False, "error": msg}), code


# ------------------------------------------------------------------ 화면
@app.route("/")
def index():
    return render_template("index.html", passcode=PASSCODE)


@app.route("/enroll")
def enroll_page():
    return render_template("enroll.html", passcode=PASSCODE, enroll_count=ENROLL_COUNT)


@app.route("/exam")
def exam_page():
    return render_template("exam.html", passcode=PASSCODE)


@app.route("/teacher")
def teacher_page():
    cfg = verifier.config
    return render_template("teacher.html", threshold=current_threshold(), default_threshold=DEFAULT_THRESHOLD, model_threshold=cfg["threshold"],
                           threshold_frr5=cfg.get("threshold_frr5"), has_curve=verifier.curve is not None,
                           curve_min=verifier.curve["min"] if verifier.curve else 0,
                           curve_max=verifier.curve["max"] if verifier.curve else 2)


@app.route("/collect")
def collect_page():
    return render_template("collect.html", passcode=PASSCODE)


# ------------------------------------------------------------------ API
@app.post("/api/enroll")
def api_enroll():
    data = request.get_json(force=True)
    sid = (data.get("student_id") or "").strip()
    attempts = data.get("attempts") or []
    if not sid:
        return bad_request("학번(ID)을 입력해 주세요.")
    if len(attempts) < ENROLL_COUNT:
        return bad_request(f"확인 코드를 {ENROLL_COUNT}회 입력해야 합니다.")
    try:
        rows = [verifier.features(ev) for ev in attempts]
    except InvalidAttempt as e:
        return bad_request(str(e))
    db.save_template(sid, verifier.make_template(rows), len(rows))
    if data.get("consent"):
        for r in rows:
            db.save_sample(sid, r, "enroll")
    return jsonify({"ok": True, "student_id": sid, "n": len(rows)})


@app.post("/api/verify")
def api_verify():
    data = request.get_json(force=True)
    sid = (data.get("student_id") or "").strip()
    template = db.get_template(sid)
    if template is None:
        return bad_request("등록되지 않은 학번입니다. 먼저 등록해 주세요.", 404)
    try:
        row = verifier.features(data.get("events") or [])
    except InvalidAttempt as e:
        return bad_request(str(e))
    dist = verifier.distance(template, row)
    thr = current_threshold()
    decision = "OK" if dist <= thr else "REVIEW"
    db.log_attempt(sid, dist, thr, decision)
    if data.get("consent"):
        db.save_sample(sid, row, "verify")
    return jsonify({"ok": True, "decision": decision, "distance": round(dist, 4), "threshold": round(thr, 4)})


@app.get("/api/results")
def api_results():
    return jsonify({"attempts": db.list_attempts(), "students": db.list_students(), "threshold": current_threshold()})


@app.post("/api/threshold")
def api_threshold():
    thr = float(request.get_json(force=True)["threshold"])
    db.set_setting("threshold", thr)
    return jsonify({"ok": True, "threshold": thr, "rates": verifier.rates_at(thr)})


@app.get("/api/rates")
def api_rates():
    thr = float(request.args.get("threshold", current_threshold()))
    return jsonify({"threshold": thr, "rates": verifier.rates_at(thr)})


@app.post("/api/collect")
def api_collect():
    data = request.get_json(force=True)
    subject = (data.get("subject") or "").strip()
    if not subject:
        return bad_request("이름(또는 ID)을 입력해 주세요.")
    try:
        row = verifier.features(data.get("events") or [])
    except InvalidAttempt as e:
        return bad_request(str(e))
    db.save_sample(subject, row, "collect")
    n = sum(1 for s in db.all_samples() if s["subject"] == subject)
    return jsonify({"ok": True, "count": n})


@app.get("/api/export")
def api_export():
    import json
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["subject", "attempt", "source"] + FEATURE_COLUMNS)
    counter = {}
    for s in db.all_samples():
        counter[s["subject"]] = counter.get(s["subject"], 0) + 1
        w.writerow([s["subject"], counter[s["subject"]], s["source"]] + json.loads(s["features"]))
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=browser_samples.csv"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)), debug=False)
