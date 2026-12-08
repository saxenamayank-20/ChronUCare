# where uploaded reports and prescriptions are kept - picked once, from the settings:
#   R2_* settings set        -> a private Cloudflare R2 bucket (optional; for when files outgrow the database)
#   database is Postgres     -> the "files" table in that database (the free deploy: Render's own disk is wiped
#                               on every deploy and restart, so files can't live there; Neon encrypts its storage)
#   otherwise (local SQLite) -> a folder on this machine (backend/data/uploads/<patient>/<file>)
# files are never public: the API only hands a file to the patient who owns it or a doctor it is shared with.
import os
import shutil
from pathlib import Path
from typing import Protocol

LOCAL_DIR = Path(__file__).resolve().parent.parent / "data" / "uploads"
R2_SETTINGS = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET")
PREFIX = "uploads/"  # every key in the bucket starts with this, so clear() never touches anything else


# all three stores below look like this, so the rest of the app doesn't care which one is in use
class Store(Protocol):
    def put(self, key: str, data: bytes, mime: str) -> None: ...
    def get(self, key: str) -> bytes | None: ...
    def delete(self, key: str) -> None: ...
    def clear(self) -> None: ...


# plain files in a folder - fine on my laptop, useless on render
class LocalStore:
    def __init__(self, root: Path):
        self.root = root

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root.resolve()):  # keys are built by us, but never leave the folder
            raise ValueError(f"bad file key: {key}")
        return path

    def put(self, key: str, data: bytes, mime: str) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def get(self, key: str) -> bytes | None:
        path = self._path(key)
        return path.read_bytes() if path.exists() else None

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)

    def clear(self) -> None:  # wipes every upload, used when the demo data is reset
        shutil.rmtree(self.root, ignore_errors=True)


# R2 speaks the S3 api, so it's just boto3 pointed at cloudflare
class R2Store:
    def __init__(self, client, bucket: str):
        self.client = client
        self.bucket = bucket

    def put(self, key: str, data: bytes, mime: str) -> None:
        self.client.put_object(Bucket=self.bucket, Key=PREFIX + key, Body=data, ContentType=mime)

    def get(self, key: str) -> bytes | None:
        try:
            return self.client.get_object(Bucket=self.bucket, Key=PREFIX + key)["Body"].read()
        except self.client.exceptions.NoSuchKey:
            return None

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=PREFIX + key)

    def clear(self) -> None:
        # list_objects only gives up to 1000 keys a go, hence the paginator
        pages = self.client.get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix=PREFIX)
        for page in pages:
            keys = [{"Key": o["Key"]} for o in page.get("Contents", [])]
            if keys:
                self.client.delete_objects(Bucket=self.bucket, Delete={"Objects": keys, "Quiet": True})


# the file bytes go in a row of the "files" table. the db imports sit inside the methods since only this
# store needs them
class DatabaseStore:
    def put(self, key: str, data: bytes, mime: str) -> None:
        from backend.db import get_conn

        with get_conn() as conn:
            conn.execute("INSERT INTO files (key, mime, data) VALUES (?, ?, ?)", (key, mime, data))
            conn.commit()

    def get(self, key: str) -> bytes | None:
        from backend.db import one

        row = one("SELECT data FROM files WHERE key = ?", (key,))
        return bytes(row["data"]) if row else None  # bytes() in case the driver hands back something bytes-like

    def delete(self, key: str) -> None:
        from backend.db import get_conn

        with get_conn() as conn:
            conn.execute("DELETE FROM files WHERE key = ?", (key,))
            conn.commit()

    def clear(self) -> None:
        from backend.db import get_conn

        with get_conn() as conn:
            conn.execute("DELETE FROM files")
            conn.commit()


def r2_from_env() -> R2Store | None:
    # none of the R2_* settings -> not using R2, that's normal
    values = {name: os.getenv(name, "").strip() for name in R2_SETTINGS}
    if not any(values.values()):
        return None
    missing = [name for name, v in values.items() if not v]
    if missing:  # half set up is a mistake - fail loudly rather than quietly keep files on a disk that gets wiped
        raise RuntimeError(f"R2 storage is partly set up - missing: {', '.join(missing)}")
    import boto3  # only needed when R2 is on, so imported here
    from botocore.config import Config

    client = boto3.client(
        "s3",
        endpoint_url=f"https://{values['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
        aws_access_key_id=values["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=values["R2_SECRET_ACCESS_KEY"],
        region_name="auto",
        config=Config(retries={"max_attempts": 3, "mode": "standard"}),
    )
    return R2Store(client, values["R2_BUCKET"])


_store: Store | None = None  # picked on first use, then reused


def get_store() -> Store:
    global _store
    if _store is None:
        from backend.db import is_postgres

        # R2 wins if it's set up, then postgres, then the local folder
        _store = r2_from_env() or (DatabaseStore() if is_postgres() else LocalStore(LOCAL_DIR))
    return _store


def use_store(store: Store | None) -> None:
    """swap the store (tests). None goes back to the one the settings describe."""
    global _store
    _store = store


# files are grouped by patient, e.g. "12/3f9a...c1.pdf"
def key_for(patient_id: int, stored_name: str) -> str:
    return f"{patient_id}/{stored_name}"


def is_r2() -> bool:
    return isinstance(get_store(), R2Store)
