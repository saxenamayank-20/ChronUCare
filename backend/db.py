# all the database stuff, through SQLAlchemy Core: SQLite on my machine, Postgres (Neon) when deployed.
#   DATABASE_URL not set -> backend/data/chronucare.db (local file, no server needed)
#   DATABASE_URL set     -> that database, e.g. the postgresql://... link Neon gives you
# tables are in backend/schema.py and only get created/changed by Alembic migrations (backend/migrations),
# never by hand.
#
# the rest of the app writes plain SQL with "?" placeholders. get_conn(), rows() and one() turn those into
# SQLAlchemy bound params, so values always go separately from the SQL (no SQL injection).
import os
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event, inspect, text
from sqlalchemy.engine import Connection, CursorResult

DATA_DIR = Path(__file__).parent / "data"
DB_PATH = DATA_DIR / "chronucare.db"
ROOT = Path(__file__).resolve().parent.parent

# either a tuple for ? placeholders or a dict for :name ones
Params = Sequence[Any] | Mapping[str, Any]

_engine: Engine | None = None  # made on first use, tests/scripts swap it with use_database()


def database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    return normalise_url(url) if url else f"sqlite:///{DB_PATH}"


def normalise_url(url: str) -> str:
    """Neon / Render hand out postgres:// or postgresql:// links; use the psycopg (v3) driver for them"""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix) :]
    return url


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = make_engine(database_url())
    return _engine


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        # fastapi runs normal routes in a thread pool, sqlite complains about that unless this is off
        engine = create_engine(url, connect_args={"check_same_thread": False})

        # runs on every new sqlite connection
        @event.listens_for(engine, "connect")
        def _sqlite_pragmas(dbapi_conn, _record):
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA busy_timeout = 5000")  # wait instead of failing if another request is writing
            cur.close()

        return engine
    # pre_ping: Neon closes idle connections when it pauses - check before use and reconnect if needed
    return create_engine(url, pool_pre_ping=True, pool_size=5, max_overflow=5, pool_recycle=300)


def use_database(url: str) -> Engine:
    """point the app at another database (tests, scripts). Returns the new engine."""
    global _engine
    if _engine is not None:
        _engine.dispose()
    _engine = make_engine(normalise_url(url))
    return _engine


def is_postgres() -> bool:
    return get_engine().dialect.name == "postgresql"


# ---------- running SQL ----------
def _bind(sql: str, args: Params) -> tuple[str, dict[str, Any]]:
    """'... WHERE id = ? AND x = ?', (1, 'a')  ->  '... WHERE id = :p0 AND x = :p1', {'p0': 1, 'p1': 'a'}"""
    # already named (:pid style), nothing to do
    if isinstance(args, Mapping):
        return sql, dict(args)
    # careful: a ? inside a quoted string in the sql would get swapped too - just don't write sql like that
    parts = sql.split("?")
    if len(parts) - 1 != len(args):
        raise ValueError(f"SQL has {len(parts) - 1} placeholders but {len(args)} values were given")
    out = parts[0]
    for i, part in enumerate(parts[1:]):
        out += f":p{i}{part}"
    return out, {f"p{i}": v for i, v in enumerate(args)}


class Result:
    """what conn.execute() returns: rows come back as plain dicts"""

    def __init__(self, res: CursorResult):
        self._res = res
        self.rowcount = res.rowcount

    # INSERT/UPDATE without RETURNING have no rows, and asking for them would throw
    def fetchone(self) -> dict[str, Any] | None:
        if not self._res.returns_rows:
            return None
        r = self._res.mappings().fetchone()
        return dict(r) if r is not None else None

    def fetchall(self) -> list[dict[str, Any]]:
        if not self._res.returns_rows:
            return []
        return [dict(r) for r in self._res.mappings().fetchall()]


class Conn:
    """one database connection with an open transaction: execute(), then commit() and close()"""

    def __init__(self, conn: Connection):
        self._conn = conn

    def execute(self, sql: str, args: Params = ()) -> Result:
        stmt, params = _bind(sql, args)
        return Result(self._conn.execute(text(stmt), params))

    def executemany(self, sql: str, seq: Iterable[Params]) -> None:
        # same sql every time, so run it once with the whole list of params
        batch = [_bind(sql, a) for a in seq]
        if batch:
            self._conn.execute(text(batch[0][0]), [p for _, p in batch])

    def insert(self, sql: str, args: Params = ()) -> int:
        """run an INSERT and return the new row's id (works on SQLite and Postgres)"""
        # RETURNING works on both (sqlite 3.35+), so no lastrowid differences between them
        row = self.execute(sql.rstrip() + " RETURNING id", args).fetchone()
        assert row is not None
        return int(row["id"])

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        # anything not committed is rolled back
        self._conn.close()

    def __enter__(self) -> "Conn":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


# remember to commit() - closing without it throws the changes away
def get_conn() -> Conn:
    return Conn(get_engine().connect())


# quick read helpers, open a connection, run, close
def rows(sql: str, args: Params = ()) -> list[dict[str, Any]]:
    with get_conn() as conn:
        return conn.execute(sql, args).fetchall()


def one(sql: str, args: Params = ()) -> dict[str, Any] | None:
    with get_conn() as conn:
        return conn.execute(sql, args).fetchone()


# ---------- creating / upgrading the tables ----------
# columns that older local SQLite databases (made before migrations existed) may be missing
_LEGACY_COLUMNS = [
    ("entries", "extra", "TEXT"),
    ("appointments", "share_symptoms_days", "INTEGER DEFAULT 90"),
    ("appointments", "share_docs_days", "INTEGER DEFAULT 0"),
    ("patients", "default_symptoms_days", "INTEGER DEFAULT 90"),
    ("patients", "default_docs_days", "INTEGER DEFAULT 180"),
    ("appointments", "reason", "TEXT"),
    ("receptionists", "doctor_id", "INTEGER"),
]
BASELINE = "0001"  # the migration that matches the tables as they were before Alembic


def _alembic_config():
    # imported in here so just importing db.py doesn't load alembic
    from alembic.config import Config

    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "backend" / "migrations"))
    cfg.attributes["engine"] = get_engine()  # migrations run on the same database as the app
    return cfg


def init_db() -> None:
    """bring the database up to the latest migration (safe to run on every start)"""
    from alembic import command

    engine = get_engine()
    tables = set(inspect(engine).get_table_names())
    if "patients" in tables and "alembic_version" not in tables:
        # a database from before migrations: add any missing columns, then mark it as the baseline
        with engine.begin() as conn:
            for table, col, decl in _LEGACY_COLUMNS:
                if table in tables and col not in {c["name"] for c in inspect(conn).get_columns(table)}:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {decl}"))
        # tells alembic 0001 is already done so it doesn't try to create the tables again
        command.stamp(_alembic_config(), BASELINE)
    command.upgrade(_alembic_config(), "head")


def reset_db() -> None:
    """delete every table and build them again from the migrations (demo data / tests only)"""
    from backend.schema import metadata

    engine = get_engine()
    with engine.begin() as conn:
        metadata.drop_all(conn)
        # alembic_version isn't in metadata so drop_all leaves it - without this init_db would think it's
        # all up to date and skip making the tables
        conn.execute(text("DROP TABLE IF EXISTS alembic_version"))
    init_db()
