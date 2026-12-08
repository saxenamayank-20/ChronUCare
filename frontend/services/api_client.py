# every call to the backend goes through here so errors are handled in one place
import os
import time

import requests
import streamlit as st

# on Streamlit Cloud, put API_URL in the app's Secrets (top-level keys there also become environment variables)
API = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
LOCAL = API.startswith(("http://127.0.0.1", "http://localhost"))
TIMEOUT = 30
WAKE_LIMIT = 120  # seconds to wait for a sleeping server to start


class ApiError(Exception):
    pass


def _headers():
    a = st.session_state.get("auth")
    return {"Authorization": f"Bearer {a['token']}"} if a else {}


def _call(method, path, timeout=TIMEOUT, **kw):
    try:
        r = requests.request(method, API + path, timeout=timeout, headers=_headers(), **kw)
    except requests.exceptions.ConnectionError:
        if LOCAL:
            raise ApiError("Can't reach the backend. Start it with: uv run uvicorn backend.main:app --reload") from None
        raise ApiError("Can't reach the server right now. Please try again in a minute.") from None
    except requests.exceptions.Timeout:
        raise ApiError("The backend took too long to answer. Try again.") from None
    if r.status_code == 401 and st.session_state.get("auth"):
        # token expired or revoked - drop it so the app shows the login page again (keep the language)
        lang = st.session_state.get("lang", "en")
        st.session_state.clear()
        st.session_state.lang = lang
        from frontend.i18n import t

        st.session_state.flash = t("session_ended")
        st.rerun()
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail", r.text)
        except ValueError:
            detail = r.text
        raise ApiError(str(detail))
    return r


def get(path, **params):
    return _call("GET", path, params=params).json()


def post(path, body):
    return _call("POST", path, json=body).json()


def get_bytes(path, **params):
    return _call("GET", path, params=params).content


def post_file(path, file_name, data, mime, fields):
    # uploads run OCR on the server, which can take a few seconds per page
    return _call("POST", path, timeout=120, files={"file": (file_name, data, mime)}, data=fields).json()


def patch(path, body):
    return _call("PATCH", path, json=body).json()


def delete(path):
    return _call("DELETE", path).json()


def put(path, body):
    return _call("PUT", path, json=body).json()


def wake_up() -> bool:
    """once per visit: make sure the API is up. On Render's free plan it sleeps after ~15 idle minutes and the
    first request then waits while it starts, so show a message instead of an error. Returns False if it never woke."""
    if st.session_state.get("api_awake"):
        return True
    if not LOCAL and not API.startswith("https://"):
        # passwords and health data must never travel unencrypted
        st.error("API_URL must start with https:// - check the app's Secrets.")
        st.stop()
    deadline = time.monotonic() + (5 if LOCAL else WAKE_LIMIT)
    with st.spinner("Waking up the server... this can take up to a minute after a quiet spell."):
        while True:
            try:
                if requests.get(API + "/health", timeout=30).ok:
                    st.session_state.api_awake = True
                    return True
            except requests.exceptions.RequestException:
                pass  # still starting (refused, timed out or a 502 from the host)
            if time.monotonic() > deadline:
                return False
            time.sleep(3)
