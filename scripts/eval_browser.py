"""
브라우저(/collect)에서 모은 자체 데이터로, 웹 앱에 실제로 들어 있는 모델을 평가한다.

- 앱과 똑같은 계산(app/inference.py 의 Verifier)과 똑같은 임계값을 사용한다.
  (노트북에서 다시 학습한 모델이 아니라, 지금 models/ 에 저장되어 앱이 쓰고 있는 모델을 평가)
- source == 'collect' 인 데이터만 사용한다. (/enroll 에서 동의하고 저장된 데이터는 이름이 학번이라
  같은 사람이 '다른 사람'으로 섞일 수 있으므로 제외)
- 11회 이상 입력한 사람: 처음 10회로 등록 -> 나머지로 본인 거부율(FRR)
- 다른 모든 사람의 입력: 그 사람의 템플릿에 대한 타인 통과율(FAR)

실행 방법 (Mac, typeproctor 폴더에서):
    docker compose run --rm -v "$PWD/scripts:/srv/scripts:ro" web python /srv/scripts/eval_browser.py
CSV 로 실행:
    python scripts/eval_browser.py --csv data/browser_samples.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sqlite3
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
for p in (ROOT, os.path.join(ROOT, "app"), "/srv", "/srv/app"):
    if os.path.isdir(p) and p not in sys.path:
        sys.path.insert(0, p)

from common.features import FEATURE_COLUMNS  # noqa: E402
from inference import Verifier  # noqa: E402

ENROLL = 10


def load_from_db(path):
    con = sqlite3.connect(path)
    rows = con.execute("SELECT subject, features FROM samples WHERE source = 'collect' ORDER BY id").fetchall()
    thr = con.execute("SELECT value FROM settings WHERE key = 'threshold'").fetchone()
    con.close()
    data = {}
    for subject, feats in rows:
        data.setdefault(subject, []).append(json.loads(feats))
    return data, (float(thr[0]) if thr else None)


def load_from_csv(path):
    data = {}
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    rows.sort(key=lambda r: (r["subject"], int(r["attempt"])))
    for r in rows:
        if r.get("source", "collect") != "collect":
            continue
        data.setdefault(r["subject"], []).append([float(r[c]) for c in FEATURE_COLUMNS])
    return data, None


def eer(gen, imp):
    ths = np.unique(np.r_[gen, imp])
    best = (1.0, None)
    for t in ths:
        frr, far = float((gen > t).mean()), float((imp <= t).mean())
        if abs(frr - far) < best[0]:
            best = (abs(frr - far), (frr + far) / 2, t)
    return best[1], best[2]


def evaluate(data, verifier, threshold):
    people = sorted(data)
    print("수집 데이터 (source=collect):", ", ".join(f"{s} {len(data[s])}회" for s in people))
    print(f"앱의 임계값: {threshold:.4f}  (거리가 이 값 이하면 OK, 넘으면 확인 필요)\n")
    results = []
    for s in people:
        X = np.asarray(data[s])
        if len(X) <= ENROLL:
            continue
        others = [o for o in people if o != s]
        if not others:
            print(f"[{s}] 다른 사람의 데이터가 없어 타인 통과율은 계산할 수 없습니다.")
        tmpl = verifier.make_template(X[:ENROLL])
        gen = np.array([verifier.distance(tmpl, r) for r in X[ENROLL:]])
        imp_by = {o: np.array([verifier.distance(tmpl, r) for r in data[o]]) for o in others}
        imp = np.concatenate(list(imp_by.values())) if others else np.array([])

        print(f"===== 본인: {s}  (등록 {ENROLL}회, 본인 테스트 {len(gen)}회)")
        print(f"  본인 거리   평균 {gen.mean():.3f} / 최대 {gen.max():.3f}")
        print(f"  본인 거부율 (FRR) = {(gen > threshold).mean():.1%}  ({int((gen > threshold).sum())}/{len(gen)}회가 '확인 필요')")
        if others:
            for o, d in imp_by.items():
                print(f"  타인 {o:<10} 거리 평균 {d.mean():.3f} / 최소 {d.min():.3f}  -> 통과 {int((d <= threshold).sum())}/{len(d)}회")
            far = float((imp <= threshold).mean())
            e, t_eer = eer(gen, imp)
            t5 = float(np.quantile(gen, 0.95))
            print(f"  타인 통과율 (FAR) = {far:.1%}  ({int((imp <= threshold).sum())}/{len(imp)}회가 OK)")
            print(f"  EER = {e:.1%}  (FRR 과 FAR 이 같아지는 임계값 {t_eer:.3f})")
            print(f"  참고: 본인 거부율을 5% 이하로 하려면 임계값 {t5:.3f} -> 그때 타인 통과율 {(imp <= t5).mean():.1%}")
            results.append({"subject": s, "n_genuine": len(gen), "n_impostor": len(imp), "threshold": threshold,
                            "FRR": float((gen > threshold).mean()), "FAR": far, "EER": e, "thr_eer": float(t_eer),
                            "thr_frr5": t5, "FAR_at_thr_frr5": float((imp <= t5).mean())})
        print()
    if not results:
        print("11회 이상 입력한 사람과, 다른 사람의 데이터가 모두 필요합니다.")
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", help="browser_samples.csv 경로 (생략하면 SQLite DB 를 직접 읽음)")
    ap.add_argument("--db", default=os.environ.get("DB_PATH", os.path.join(ROOT, "data", "typeproctor.db")))
    ap.add_argument("--threshold", type=float, help="임계값을 직접 지정 (생략하면 앱의 현재 값)")
    args = ap.parse_args()

    verifier = Verifier()
    data, db_thr = load_from_csv(args.csv) if args.csv else load_from_db(args.db)
    threshold = args.threshold or db_thr or float(verifier.config["threshold"])
    evaluate(data, verifier, threshold)


if __name__ == "__main__":
    main()
