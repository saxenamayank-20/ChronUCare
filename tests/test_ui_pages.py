# clicks through the real app: every page, every sub-tab, every button, for a patient, a doctor and a receptionist.
# the API runs for real in a background thread (on the throw-away test database from conftest), and Streamlit's
# AppTest drives the pages. a page fails the test if it crashes or shows a server error.
# slow-ish (a minute or so) - skip it with: uv run pytest -m "not ui"
import threading
import time

import pytest
import uvicorn
from streamlit.testing.v1 import AppTest

from backend.db import get_conn
from backend.services.auth import hash_password
from scripts.seed_demo import DOCTOR_PASSWORD, DOCTORS, PATIENT_PASSWORD, doctor_username

pytestmark = pytest.mark.ui

APP = str(__import__("pathlib").Path(__file__).resolve().parent.parent / "frontend" / "app.py")
PORT = 8791
# error texts that mean something broke, as opposed to normal "please fill this in" messages
BROKEN = ("Something went wrong", "Internal Server Error", "took too long", "Can't reach", "isn't answering")

PAGES = {
    "patient": ["home", "diary", "trends", "find_doctor", "appointments", "reports", "fitness", "medicines"],
    "doctor": ["home", "appointments", "history", "patient", "ask"],
    "receptionist": ["home", "appointments", "history", "visit"],
}


@pytest.fixture(scope="module")
def live_api(client):
    # client (conftest) has set up a fresh database with demo data - serve the same app over real http
    from backend.main import app
    from frontend.services import api_client

    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=PORT, log_level="warning", lifespan="off"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    old = api_client.API
    api_client.API = f"http://127.0.0.1:{PORT}"
    yield client
    api_client.API = old
    server.should_exit = True
    thread.join(timeout=5)


def _login(client, role):
    """token + user for one demo account of each role, plus the extra state a page needs (which visit is open)"""
    extra = {}
    if role == "patient":
        r = client.post("/auth/patient/login", json={"username": "aarav", "password": PATIENT_PASSWORD})
    elif role == "doctor":
        body = {"username": doctor_username(DOCTORS[0][0]), "password": DOCTOR_PASSWORD}
        r = client.post("/auth/doctor/login", json=body)
        h = {"Authorization": f"Bearer {r.json()['token']}"}
        appts = client.get("/doctor/appointments", headers=h).json()
        extra = {"doctor_appt": appts[0]["id"], "doctor_back": "appointments"} if appts else {}
    else:
        dr = client.post(
            "/auth/doctor/login", json={"username": doctor_username(DOCTORS[0][0]), "password": DOCTOR_PASSWORD}
        ).json()["user"]["id"]
        with get_conn() as conn:
            if not conn.execute("SELECT id FROM receptionists WHERE username = 'uidesk'").fetchone():
                conn.execute(
                    "INSERT INTO receptionists (name, username, password_hash, doctor_id) VALUES (?, ?, ?, ?)",
                    ("UI Desk", "uidesk", hash_password("uideskpass"), dr),
                )
                conn.commit()
        r = client.post(
            "/auth/receptionist/login", json={"username": "uidesk", "password": "uideskpass", "doctor_id": dr}
        )
        h = {"Authorization": f"Bearer {r.json()['token']}"}
        appts = client.get("/receptionist/appointments", headers=h).json()
        extra = {"reception_appt": appts[0]["id"]} if appts else {}
    assert r.status_code == 200, r.text
    return {"token": r.json()["token"], **r.json()["user"]}, extra


def _open(auth, page, extra, tab=None):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["api_awake"] = True
    if auth:
        at.session_state["auth"] = auth
        at.session_state["page"] = page
    for k, v in extra.items():
        at.session_state[k] = v
    if tab:
        at.session_state[tab[0]] = tab[1]
    return at


def _check(at, where):
    assert not at.exception, f"{where}: crashed - {[e.value for e in at.exception]}"
    bad = [e.value for e in at.error if any(b in str(e.value) for b in BROKEN)]
    assert not bad, f"{where}: server error shown - {bad}"


def _tabs(at):
    # page_tabs() keeps each tab set's labels in session_state as "<key>_labels"
    out = []
    for k in list(at.session_state.keys()):
        if k.endswith("_labels"):
            out += [(k[: -len("_labels")], label) for label in at.session_state[k]]
    return out


def _click_everything(auth, page, extra):
    """open the page, then every sub-tab, and press each button once (fresh page each time)"""
    at = _open(auth, page, extra)
    at.run()
    _check(at, page)
    views = [None] + _tabs(at)
    clicked = 0
    for tab in views:
        base = _open(auth, page, extra, tab)
        base.run()
        where = f"{page}" + (f" / {tab[1]}" if tab else "")
        _check(base, where)
        for i, button in enumerate(base.button):
            if button.key == "logout":
                continue  # checked on its own below, it ends the session
            at = _open(auth, page, extra, tab)
            at.run()
            if i >= len(at.button):
                continue
            at.button[i].click().run()
            _check(at, f"{where} -> button '{at.button[i].label if i < len(at.button) else i}'")
            clicked += 1
    return clicked


@pytest.mark.parametrize("role", ["patient", "doctor", "receptionist"])
def test_login_page_and_sign_in(live_api, role):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["api_awake"] = True
    at.query_params["role"] = role
    at.run()
    _check(at, f"{role} login page")
    # empty form -> a normal message, not a crash
    next(b for b in at.button if "Sign in" in b.label).click().run()
    _check(at, f"{role} empty sign in")


@pytest.mark.parametrize("role", ["patient", "doctor", "receptionist"])
def test_every_page_and_button(live_api, role):
    auth, extra = _login(live_api, role)
    total = 0
    for page in PAGES[role]:
        total += _click_everything(auth, page, extra)
    assert total > 0


def test_logout_goes_back_to_login(live_api):
    auth, extra = _login(live_api, "patient")
    at = _open(auth, "home", extra)
    at.run()
    at.button(key="logout").click().run()
    _check(at, "logout")
    assert "auth" not in at.session_state
