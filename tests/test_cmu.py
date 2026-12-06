"""CMU 데이터가 data/ 에 있을 때만: 실제 데이터의 행이 브라우저 이벤트를 거쳐도 같은 특징으로 계산되는가."""
import csv
import os
from itertools import islice

import numpy as np
import pytest
from conftest import CMU_CSV
from helpers import row_to_events

from common.features import FEATURE_COLUMNS, events_to_features

pytestmark = pytest.mark.skipif(not os.path.exists(CMU_CSV), reason="data/DSL-StrongPasswordData.csv 없음 (README 1장 참고)")


def test_cmu_rows_roundtrip():
    with open(CMU_CSV) as f:
        rows = [[float(r[c]) for c in FEATURE_COLUMNS] for r in islice(csv.DictReader(f), 2000)]
    for row in rows[::10]:
        assert np.allclose(events_to_features(row_to_events(row)), row, atol=1e-6)
