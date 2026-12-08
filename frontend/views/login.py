# landing page (pick a role) + one separate login page per role, in English or Hindi
# the role lives in the URL (?role=patient / ?role=doctor / ?role=receptionist)
import streamlit as st

from frontend import i18n
from frontend.components.layout import card_grid, hero, logo_html
from frontend.i18n import t
from frontend.services import api_client as api
from frontend.services.api_client import ApiError

# per-role bits for the login page. 'other' is where the switch link at the bottom goes
ROLES = {
    "patient": {
        "title": "l_p_title",
        "icon": "🌿",
        "sub": "l_p_sub",
        "hint": "l_hint_p",
        "other": "doctor",
        "other_label": "l_to_doctor",
    },
    "doctor": {
        "title": "l_d_title",
        "icon": "🩺",
        "sub": "l_d_sub",
        "hint": "l_hint_d",
        "other": "patient",
        "other_label": "l_to_patient",
    },
    "receptionist": {
        "title": "l_r_title",
        "icon": "🗂️",
        "sub": "l_r_sub",
        "hint": "l_hint_r",
        "other": "doctor",
        "other_label": "l_to_doctor",
    },
}


# changing ?role= in the url and rerunning is how we move between the landing and login pages
def _set_role(role):
    if role:
        st.query_params["role"] = role
    elif "role" in st.query_params:
        del st.query_params["role"]  # keep ?lang=
    st.rerun()


# language picker top right, logo only on the landing page (login page shows it in the box)
def _top(show_logo: bool):
    c1, c2 = st.columns([5, 1], vertical_alignment="center")
    if show_logo:
        c1.markdown(logo_html(), unsafe_allow_html=True)
    i18n.picker(c2)


def landing():
    # reuse the card grid: clicking a card sets page="role_x" and reruns, we turn that into the URL role
    picked = st.session_state.pop("page", None)
    if picked in ("role_patient", "role_doctor", "role_receptionist"):
        _set_role(picked.removeprefix("role_"))
    _top(show_logo=True)
    hero(t("l_welcome"), t("l_who"))
    card_grid(
        [
            {"key": "role_patient", "icon": "🌿", "title": t("l_patient"), "desc": t("l_patient_d")},
            {"key": "role_doctor", "icon": "🩺", "title": t("l_doctor"), "desc": t("l_doctor_d")},
            {"key": "role_receptionist", "icon": "🗂️", "title": t("l_receptionist"), "desc": t("l_receptionist_d")},
        ]
    )


def login_page(role: str):
    cfg = ROLES[role]
    _top(show_logo=False)
    # narrow centred column for the login box
    _, mid, _ = st.columns([1, 1.25, 1])
    with mid:
        st.markdown(f'<div style="text-align:center;margin:18px 0 18px">{logo_html()}</div>', unsafe_allow_html=True)
        with st.container(key="login_box"):
            st.markdown(
                f'<div class="cu-login-head"><div class="cu-icon">{cfg["icon"]}</div>'
                f"<h2>{t(cfg['title'])}</h2><p>{t(cfg['sub'])}</p></div>",
                unsafe_allow_html=True,
            )
            if msg := st.session_state.pop("flash", None):
                st.info(msg)
            with st.form(f"login_{role}"):
                username = st.text_input(t("l_user"))
                password = st.text_input(t("l_pass"), type="password")
                doctor_id = None
                # receptionists log in for a specific doctor, so they need the doctor id too
                if role == "receptionist":
                    doctor_id = st.number_input(t("l_doctor_id"), min_value=1, step=1, value=None, placeholder="e.g. 1")
                submitted = st.form_submit_button(t("l_signin"), type="primary", width="stretch")
            if submitted:
                try:
                    body: dict[str, str | int] = {"username": username, "password": password}
                    if role == "receptionist":
                        if not doctor_id:
                            st.error(t("l_doctor_id") + " is required.")
                            st.stop()  # don't call the api without it
                        body["doctor_id"] = int(doctor_id)
                    r = api.post(f"/auth/{role}/login", body)
                    lang = i18n.lang()
                    st.session_state.clear()  # nothing from a previous login survives (except the language)
                    st.session_state.lang = lang
                    # api_client sends this token with every call
                    st.session_state.auth = {"token": r["token"], **r["user"]}
                    st.session_state.page = "home"
                    st.rerun()
                except ApiError as e:
                    wrong_key = "l_wrong_r" if role == "receptionist" else "l_wrong"
                    # backend errors come in english, so match the text and show our translated message instead
                    st.error(t(wrong_key) if "Wrong username" in str(e) or "Doctor ID" in str(e) else str(e))
            st.markdown(f'<div class="cu-hint">{t(cfg["hint"])}</div>', unsafe_allow_html=True)
            # only patients get a sign up form
            if role == "patient":
                with st.expander(t("l_signup")):
                    with st.form("patient_signup"):
                        name = st.text_input(t("l_signup_name"))
                        username = st.text_input(t("l_signup_user"))
                        password = st.text_input(t("l_signup_pass"), type="password")
                        phone = st.text_input(t("l_signup_phone"))
                        email = st.text_input(t("l_signup_email"))
                        area = st.text_input(t("l_signup_area"))
                        create = st.form_submit_button(t("l_signup_submit"), type="primary", width="stretch")
                    if create:
                        try:
                            r = api.post(
                                "/auth/patient/register",
                                {
                                    "name": name,
                                    "username": username,
                                    "password": password,
                                    "phone": phone,
                                    "email": email,
                                    "area": area,
                                },
                            )
                            # a new account logs straight in, same as a normal login
                            lang = i18n.lang()
                            st.session_state.clear()
                            st.session_state.lang = lang
                            st.session_state.auth = {"token": r["token"], **r["user"]}
                            st.session_state.page = "home"
                            st.rerun()
                        except ApiError as e:
                            st.error(str(e))
        # links at the bottom: back to the role picker, or the other login page
        c1, c2 = st.columns(2)
        if c1.button(t("l_all"), key="back_landing", type="tertiary"):
            _set_role(None)
        if c2.button(t(cfg["other_label"]), key="switch_role", type="tertiary"):
            _set_role(cfg["other"])


# no role (or a made up one) in the url -> landing page
def render():
    role = st.query_params.get("role")
    if role in ROLES:
        login_page(role)
    else:
        landing()
