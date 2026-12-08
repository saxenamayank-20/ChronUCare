# uploaded files: the local folder store, the database store, and the R2 store against a fake S3 (moto)
import boto3
import pytest
from moto import mock_aws

from backend.services import storage


# put, get, delete on the plain folder store, and a missing file is just None
def test_local_store_round_trip(tmp_path):
    s = storage.LocalStore(tmp_path / "uploads")
    s.put("7/a.pdf", b"%PDF-1", "application/pdf")
    assert s.get("7/a.pdf") == b"%PDF-1"
    assert s.get("7/missing.pdf") is None
    s.delete("7/a.pdf")
    s.delete("7/a.pdf")  # deleting twice is fine
    assert s.get("7/a.pdf") is None


# a key with ../ shouldn't be able to write outside the uploads folder
def test_local_store_stays_in_its_folder(tmp_path):
    s = storage.LocalStore(tmp_path / "uploads")
    with pytest.raises(ValueError):
        s.put("../outside.txt", b"x", "text/plain")


# moto fakes s3 in memory so this runs without a real bucket
@mock_aws
def test_r2_store_round_trip_and_clear():
    client = boto3.client("s3", region_name="us-east-1")
    client.create_bucket(Bucket="files")
    # something already in the bucket that isn't ours, clear() has to leave it alone
    client.put_object(Bucket="files", Key="not-ours.txt", Body=b"keep me")
    s = storage.R2Store(client, "files")

    s.put("3/x.png", b"\x89PNG", "image/png")
    # files go under uploads/ in the bucket, with the right content type
    assert s.get("3/x.png") == b"\x89PNG"
    head = client.head_object(Bucket="files", Key="uploads/3/x.png")
    assert head["ContentType"] == "image/png"
    assert s.get("3/nope.png") is None

    s.put("4/y.pdf", b"%PDF", "application/pdf")
    s.delete("3/x.png")
    assert s.get("3/x.png") is None
    s.clear()  # removes only our uploads/ prefix
    assert s.get("4/y.pdf") is None
    assert client.get_object(Bucket="files", Key="not-ours.txt")["Body"].read() == b"keep me"


# R2 is used only when all its env vars are set
def test_r2_settings(monkeypatch):
    for name in storage.R2_SETTINGS:
        monkeypatch.delenv(name, raising=False)
    assert storage.r2_from_env() is None  # nothing set -> local folder

    monkeypatch.setenv("R2_BUCKET", "files")
    with pytest.raises(RuntimeError, match="R2_ACCOUNT_ID"):  # half set up -> refuse to start
        storage.r2_from_env()

    # everything set -> R2 store pointed at the cloudflare endpoint for that account
    for name in storage.R2_SETTINGS:
        monkeypatch.setenv(name, "x")
    store = storage.r2_from_env()
    assert isinstance(store, storage.R2Store)
    assert store.client.meta.endpoint_url == "https://x.r2.cloudflarestorage.com"


# same round trip for the store that keeps files in the database (used on postgres)
def test_database_store_round_trip(client):  # client: a fresh test database with the files table
    s = storage.DatabaseStore()
    data = bytes(range(256)) * 100  # any bytes survive, not just text
    s.put("9/scan.jpg", data, "image/jpeg")
    assert s.get("9/scan.jpg") == data
    assert s.get("9/other.jpg") is None
    s.delete("9/scan.jpg")
    assert s.get("9/scan.jpg") is None
    s.put("9/a.pdf", b"%PDF", "application/pdf")
    s.clear()
    assert s.get("9/a.pdf") is None
