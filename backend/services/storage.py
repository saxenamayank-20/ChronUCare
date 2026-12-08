# where uploaded reports and prescriptions are kept.
#   R2_* settings empty -> a folder on this machine (backend/data/uploads/<patient>/<file>)
#   R2_* settings set   -> a private Cloudflare R2 bucket (S3-compatible). Needed on Render: its disk is wiped
#                          on every deploy and restart, so files kept there would disappear.
# Files are never public in either case: the bucket has no public access, and the API only hands a file to the
# patient who owns it or a doctor it is shared with. R2 encrypts everything it stores (AES-256).
import os
import shutil
from pathlib import Path
from typing import Protocol

LOCAL_DIR = Path(__file__).resolve().parent.parent / "data" / "uploads"
R2_SETTINGS = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET")
PREFIX = "uploads/"  # every key in the bucket starts with this, so clear() never touches anything else


class Store(Protocol):
    def put(self, key: str, data: bytes, mime: str) -> None: ...
    def get(self, key: str) -> bytes | None: ...
    def delete(self, key: str) -> None: ...
    def clear(self) -> None: ...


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

    def clear(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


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
        pages = self.client.get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix=PREFIX)
        for page in pages:
            keys = [{"Key": o["Key"]} for o in page.get("Contents", [])]
            if keys:
                self.client.delete_objects(Bucket=self.bucket, Delete={"Objects": keys, "Quiet": True})


def r2_from_env() -> R2Store | None:
    values = {name: os.getenv(name, "").strip() for name in R2_SETTINGS}
    if not any(values.values()):
        return None
    missing = [name for name, v in values.items() if not v]
    if missing:  # half set up is a mistake - fail loudly rather than quietly keep files on a disk that gets wiped
        raise RuntimeError(f"R2 storage is partly set up - missing: {', '.join(missing)}")
    import boto3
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


_store: Store | None = None


def get_store() -> Store:
    global _store
    if _store is None:
        _store = r2_from_env() or LocalStore(LOCAL_DIR)
    return _store


def use_store(store: Store | None) -> None:
    """swap the store (tests). None goes back to the one the settings describe."""
    global _store
    _store = store


def key_for(patient_id: int, stored_name: str) -> str:
    return f"{patient_id}/{stored_name}"


def is_r2() -> bool:
    return isinstance(get_store(), R2Store)
