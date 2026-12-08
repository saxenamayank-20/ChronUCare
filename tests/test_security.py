# the security fixes: hashed login tokens, lock-out after wrong passwords, password rules, emailed links that
# run out (and a daily limit), the patient's "who looked at my data" list, the /docs switch, headers + size limit
import hashlib
import re
from urllib.parse import unquote

from backend.db import get_conn
from backend.services import auth
from tests.test_api_flow import _auth, _doctor, _register


def _unlock(key: str):
    # stands in for waiting 15 minutes
    with get_conn() as conn:
        conn.execute("UPDATE login_attempts SET locked_until = 0 WHERE key = ?", (key,))
        conn.commit()


# the database only ever holds a hash of the token, and the hash alone doesn't get you in
def test_tokens_are_stored_hashed(client):
    r = client.post(
        "/auth/patient/register", json={"name": "Hash Test", "username": "hashtest", "password": "blue-river-42"}
    )
    token = r.json()["token"]
    with get_conn() as conn:
        stored = [row["token_hash"] for row in conn.execute("SELECT token_hash FROM sessions").fetchall()]
    assert token not in stored
    assert hashlib.sha256(token.encode()).hexdigest() in stored
    assert client.get("/me/settings", headers=_auth(token)).status_code == 200
    # someone who copied the table only has the hash - that's not a working token
    assert client.get("/me/settings", headers=_auth(auth.hash_token(token))).status_code == 401


def test_lock_out_after_five_wrong_passwords(client):
    _register(client, "locktest")
    wrong = {"username": "locktest", "password": "not-the-password"}
    for _ in range(auth.MAX_FAILURES - 1):
        assert client.post("/auth/patient/login", json=wrong).status_code == 401
    assert client.post("/auth/patient/login", json=wrong).status_code == 401  # the 5th one locks it
    # now even the right password is refused for a while
    right = {"username": "locktest", "password": "longpassword1"}
    locked = client.post("/auth/patient/login", json=right)
    assert locked.status_code == 429 and "wait" in locked.json()["detail"]
    _unlock("patient:locktest")
    assert client.post("/auth/patient/login", json=right).status_code == 200
    # a good login wipes the count, so the next mistake starts again from 1
    assert client.post("/auth/patient/login", json=wrong).status_code == 401
    assert client.post("/auth/patient/login", json=right).status_code == 200


# names that don't exist get locked the same way, so the lock-out can't tell anyone which ones are real
def test_lock_out_for_unknown_usernames_too(client):
    body = {"username": "nobody-here", "password": "whatever123"}
    codes = [client.post("/auth/doctor/login", json=body).status_code for _ in range(auth.MAX_FAILURES + 1)]
    assert codes == [401] * auth.MAX_FAILURES + [429]


def test_password_rules(client):
    def signup(username, password):
        return client.post(
            "/auth/patient/register", json={"name": "Rules Test", "username": username, "password": password}
        )

    assert signup("rules1", "short").status_code == 400
    assert signup("rules1", "12345678").status_code == 400  # too common
    assert signup("rules1", "Password123").status_code == 400  # common, whatever the capitals
    assert signup("rules1", "aaaaaaaaaa").status_code == 400
    assert signup("rules1", "rules1-is-me").status_code == 400  # has the username in it
    ok = signup("rules1", "mango-tree-river")
    assert ok.status_code == 200

    # change password: same rules, and other logins of the account get logged out
    first = _auth(ok.json()["token"])
    second = _auth(
        client.post("/auth/patient/login", json={"username": "rules1", "password": "mango-tree-river"}).json()["token"]
    )
    bad = client.post(
        "/auth/change-password",
        json={"current_password": "mango-tree-river", "new_password": "qwerty123"},
        headers=first,
    )
    assert bad.status_code == 400
    good = client.post(
        "/auth/change-password",
        json={"current_password": "mango-tree-river", "new_password": "green-kite-77"},
        headers=first,
    )
    assert good.status_code == 200, good.text
    assert client.get("/me/settings", headers=first).status_code == 200  # the one that changed it stays in
    assert client.get("/me/settings", headers=second).status_code == 401  # the other one is out


def _book(client, h, n):
    _, dr_id = _doctor(client, n)
    slot = client.get(f"/doctors/{dr_id}/slots", headers=h).json()[0]
    r = client.post(
        "/appointments", json={"slot_id": slot["id"], "consent_share": True, "share_docs_days": 180}, headers=h
    )
    assert r.status_code == 200, r.text
    return r.json()


def test_emailed_summary_is_a_link_that_runs_out(client, monkeypatch):
    for name in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS"):
        monkeypatch.delenv(name, raising=False)  # no mail server -> falls back to mailto, which has the same link
    h = _register(client, "mailtest")
    appt = _book(client, h, 5)
    assert (
        client.post("/share/email", json={"appointment_id": appt["id"], "to": "not an email"}, headers=h).status_code
        == 400
    )

    r = client.post("/share/email", json={"appointment_id": appt["id"], "to": "dr@example.com"}, headers=h).json()
    assert not r["sent"]
    found = re.search(r"/s/([A-Za-z0-9_-]+)", unquote(r["mailto"]))
    assert found, r["mailto"]
    token = found.group(1)
    opened = client.get(f"/s/{token}")
    assert opened.status_code == 200 and opened.content.startswith(b"%PDF")
    # opening it shows up in the patient's list
    log = client.get("/me/access-log", headers=h).json()
    assert any(e["viewer_role"] == "link" and "dr@example.com" in e["detail"] for e in log)

    # after it runs out it's just a "link expired" page
    with get_conn() as conn:
        conn.execute("UPDATE share_links SET expires_at = 0")
        conn.commit()
    assert client.get(f"/s/{token}").status_code == 404
    assert client.get("/s/made-up-token").status_code == 404


def test_email_daily_limit(client, monkeypatch):
    for name in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS"):
        monkeypatch.delenv(name, raising=False)
    h = _register(client, "spamtest")
    appt = _book(client, h, 6)
    body = {"appointment_id": appt["id"], "to": "someone@example.com"}
    from backend.main import EMAILS_PER_DAY

    for _ in range(EMAILS_PER_DAY):
        assert client.post("/share/email", json=body, headers=h).status_code == 200
    assert client.post("/share/email", json=body, headers=h).status_code == 429


def test_access_log(client):
    h = _register(client, "logtest")
    appt = _book(client, h, 7)
    dh, _ = _doctor(client, 7)
    assert client.get("/me/access-log", headers=h).json() == []
    # the doctor opening the visit twice in a row is one entry, not two
    client.get(f"/doctor/appointments/{appt['id']}", headers=dh)
    client.get(f"/doctor/appointments/{appt['id']}", headers=dh)
    log = client.get("/me/access-log", headers=h).json()
    assert len(log) == 1 and log[0]["viewer_role"] == "doctor" and log[0]["viewer_name"]
    # other patients see only their own list
    other = _register(client, "logtest2")
    assert client.get("/me/access-log", headers=other).json() == []
    # and doctors can't read the list at all
    assert client.get("/me/access-log", headers=dh).status_code == 403


def test_api_docs_setting(monkeypatch):
    from backend import main

    monkeypatch.delenv("SHOW_API_DOCS", raising=False)
    monkeypatch.setattr(main, "is_postgres", lambda: True)
    assert not main.api_docs_enabled()  # off on the server
    monkeypatch.setenv("SHOW_API_DOCS", "true")
    assert main.api_docs_enabled()
    monkeypatch.delenv("SHOW_API_DOCS")
    monkeypatch.setattr(main, "is_postgres", lambda: False)
    assert main.api_docs_enabled()  # on locally


def test_security_headers_and_size_limit(client):
    r = client.get("/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["cache-control"] == "no-store"
    h = _register(client, "bigtest")
    from backend.guard import MAX_BODY

    # says up front it's too big
    big = client.post(
        "/entry/preview", content=b"x" * (MAX_BODY + 1), headers={**h, "content-type": "application/json"}
    )
    assert big.status_code == 413

    # doesn't say how big (chunked) - caught while it's coming in
    def chunks():
        for _ in range(12):
            yield b"x" * (1024 * 1024)

    sneaky = client.post("/entry/preview", content=chunks(), headers={**h, "content-type": "application/json"})
    assert sneaky.status_code == 413
