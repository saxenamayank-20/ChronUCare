# API tests run on a fresh, throw-away database - never on backend/data/chronucare.db.
#   SQLite: always (a temp file)
#   Postgres: also, when TEST_DATABASE_URL is set, e.g.
#     docker run -d --name chronucare-pg -e POSTGRES_PASSWORD=test -p 5433:5432 postgres:17
#     TEST_DATABASE_URL=postgresql://postgres:test@localhost:5433/postgres uv run pytest
#   (the Postgres database is wiped by these tests - never point it at a real one)
import os

import pytest
from fastapi.testclient import TestClient

BACKENDS = ["sqlite"] + (["postgres"] if os.getenv("TEST_DATABASE_URL") else [])


@pytest.fixture(scope="module", params=BACKENDS)
def client(request, tmp_path_factory):
    from backend import db
    from backend.services import documents

    tmp = tmp_path_factory.mktemp(request.param)
    url = f"sqlite:///{tmp / 'test.db'}" if request.param == "sqlite" else os.environ["TEST_DATABASE_URL"]
    old_upload_dir = documents.UPLOAD_DIR
    documents.UPLOAD_DIR = tmp / "uploads"
    db.use_database(url)
    db.reset_db()  # empty tables built from the migrations; the app seeds demo data on start
    from backend.main import app

    with TestClient(app) as c:
        yield c
    documents.UPLOAD_DIR = old_upload_dir
    db.use_database(db.database_url())
