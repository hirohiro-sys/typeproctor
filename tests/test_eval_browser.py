"""scripts/eval_browser.py: 자체 데이터 평가 (실험 7·8)."""
import csv

import numpy as np
from eval_browser import compare, eer, evaluate, load_from_csv, scaled_manhattan
from helpers import person_rows
from inference import Verifier

from common.features import FEATURE_COLUMNS


def test_eer_perfect_and_overlapping():
    assert eer([0.1, 0.2], [0.8, 0.9])[0] == 0.0
    assert eer([0.1, 0.9], [0.1, 0.9])[0] == 0.5


def test_scaled_manhattan_is_zero_at_enroll_mean():
    enroll = person_rows(seed=1, n=10)
    assert scaled_manhattan(enroll, enroll.mean(axis=0, keepdims=True))[0] < 1e-6


def test_load_from_csv_keeps_only_collect(tmp_path):
    path = tmp_path / "b.csv"
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["subject", "attempt", "source"] + FEATURE_COLUMNS)
        for i, row in enumerate(person_rows(seed=1, n=3)):
            w.writerow(["me", i + 1, "collect"] + list(row))
        w.writerow(["2026001", 1, "enroll"] + list(person_rows(seed=2, n=1)[0]))
    data, _ = load_from_csv(str(path))
    assert list(data) == ["me"] and len(data["me"]) == 3


def test_evaluate_and_compare_report_rates():
    data = {"me": person_rows(seed=1, n=30).tolist(),
            "member1": person_rows(seed=50, n=10, speed=2.0).tolist()}
    res = evaluate(data, Verifier(), threshold=0.6)
    assert len(res) == 1 and res[0]["n_genuine"] == 20 and res[0]["n_impostor"] == 10
    assert 0 <= res[0]["FRR"] <= 1 and 0 <= res[0]["FAR"] <= 1
    rows = compare(data, Verifier(), threshold=0.6)
    assert len(rows) == 6 and all(np.isfinite(r["EER"]) for r in rows)
