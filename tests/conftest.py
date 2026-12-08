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


# module scope so each test file gets its own clean database, and it runs once per backend
@pytest.fixture(scope="module", params=BACKENDS)
def client(request, tmp_path_factory):
    from backend import db
    from backend.services import storage

    tmp = tmp_path_factory.mktemp(request.param)
    url = f"sqlite:///{tmp / 'test.db'}" if request.param == "sqlite" else os.environ["TEST_DATABASE_URL"]
    # same as deployed: files in the database on Postgres; a temp folder on SQLite (never the real one, never R2)
    storage.use_store(storage.DatabaseStore() if request.param == "postgres" else storage.LocalStore(tmp / "uploads"))
    db.use_database(url)
    db.reset_db()  # empty tables built from the migrations; the app seeds demo data on start
    old_seed = os.environ.get("SEED_DEMO")
    os.environ["SEED_DEMO"] = "true"  # the tests use the demo doctors, on Postgres too
    from backend.main import app

    # entering the client runs the app's startup, which is where the demo data gets seeded
    with TestClient(app) as c:
        yield c
    # undo everything so the next file (or a plain run of the app) isn't left pointing at the temp stuff
    storage.use_store(None)
    if old_seed is None:
        os.environ.pop("SEED_DEMO", None)
    else:
        os.environ["SEED_DEMO"] = old_seed
    db.use_database(db.database_url())
