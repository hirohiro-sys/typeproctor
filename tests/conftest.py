import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for p in (ROOT, os.path.join(ROOT, "app"), os.path.join(ROOT, "scripts"), os.path.dirname(__file__)):
    if p not in sys.path:
        sys.path.insert(0, p)

CMU_CSV = os.path.join(ROOT, "data", "DSL-StrongPasswordData.csv")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """임시 SQLite 를 쓰는 웹 앱 테스트 클라이언트."""
    import db
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    import app as appmod
    return appmod.app.test_client()
