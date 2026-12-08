# every call to the backend goes through here so errors are handled in one place
import os

import requests
import streamlit as st

API = os.getenv("API_URL", "http://127.0.0.1:8000")
TIMEOUT = 10


class ApiError(Exception):
    pass


def _headers():
    a = st.session_state.get("auth")
    return {"Authorization": f"Bearer {a['token']}"} if a else {}


def _call(method, path, timeout=TIMEOUT, **kw):
    try:
        r = requests.request(method, API + path, timeout=timeout, headers=_headers(), **kw)
    except requests.exceptions.ConnectionError:
        raise ApiError("Can't reach the backend. Start it with: uv run uvicorn backend.main:app --reload") from None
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
