# page chrome shared by all roles: CSS, top bar, clickable card grid, stat tiles
from html import escape

import streamlit as st

from frontend import i18n
from frontend.i18n import t
from frontend.services import api_client as api
from frontend.services.api_client import ApiError

ACCENTS = {  # distinct accents make each role easy to recognize
    "patient": ("#0F766E", "#E6F4F1"),
    "doctor": ("#4338CA", "#EEF0FF"),
    "receptionist": ("#9A3412", "#FFF1E8"),
}

# all the app's css in one string. it goes through % formatting for the role colors,
# so any literal % in here has to be written %%
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Devanagari:wght@400;600&family=Noto+Sans+Bengali:wght@400;600&family=Noto+Sans+Tamil:wght@400;600&family=Noto+Sans+Telugu:wght@400;600&display=swap');
:root {
  --accent: %(accent)s; --accent-soft: %(soft)s;
  --bg: #F7F6F3; --card: #FFFFFF; --line: #E7E4DE; --ink: #1F2933; --muted: #6B7280;
  --radius: 14px; --shadow: 0 1px 2px rgba(16,24,40,.04);
  --shadow-hover: 0 10px 24px -8px rgba(16,24,40,.14);
}
html, body, .stApp, .stApp p, .stApp input, .stApp textarea, .stApp button, .stApp label,
.stApp h1, .stApp h2, .stApp h3, .stApp [data-testid="stMarkdownContainer"],
[data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] input, [data-testid="stPopoverBody"] button,
[data-testid="stPopoverBody"] [data-testid="stMarkdownContainer"] { font-family: 'Inter', 'Noto Sans Devanagari',
  'Noto Sans Bengali', 'Noto Sans Tamil', 'Noto Sans Telugu', system-ui, sans-serif; }
.stApp { background: var(--bg); color: var(--ink); }
header[data-testid="stHeader"], #MainMenu, footer, [data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"], [data-testid="stToolbar"] { display: none !important; }
.block-container { padding-top: 1.4rem !important; padding-bottom: 2rem; max-width: 1180px; }
h1, h2, h3 { color: var(--ink); letter-spacing: -0.01em; }

/* ---- top bar ---- */
.cu-logo { display: inline-flex; align-items: center; gap: 10px; text-decoration: none; }
.cu-logo-mark { width: 38px; height: 38px; border-radius: 10px; background: var(--accent);
  color: #fff; display: grid; place-items: center; font-size: 20px; }
.cu-logo-text { font-weight: 700; font-size: 20px; color: var(--ink); line-height: 1.1; }
.cu-logo-text small { display: block; font-weight: 500; font-size: 11px; color: var(--muted); letter-spacing: .02em; }
.cu-user { display: flex; justify-content: flex-end; align-items: center; gap: 10px; height: 100%%; padding-top: 4px; }
.cu-chip { font: 600 12px/1 ui-monospace, 'SFMono-Regular', Menlo, monospace; letter-spacing: .06em;
  text-transform: uppercase; color: var(--muted); }
.cu-role { font-size: 11px; font-weight: 600; padding: 4px 9px; border-radius: 999px;
  background: var(--accent-soft); color: var(--accent); }
.cu-rule { border: none; border-top: 1px solid var(--line); margin: 14px 0 6px; }

/* ---- hero ---- */
.cu-hero { text-align: center; margin: 26px 0 22px; }
.cu-hero h1 { font-size: 26px; font-weight: 700; margin: 0 0 6px; padding: 0; }
.cu-hero p { color: var(--muted); margin: 0; font-size: 15px; }

/* ---- info strip ---- */
.cu-strip { background: var(--card); border: 1px solid var(--line); border-radius: var(--radius);
  padding: 14px 18px; font-size: 14px; color: var(--muted); margin-bottom: 16px; }
.cu-strip b { color: var(--ink); }

/* ---- clickable cards: the whole card is an invisible button ---- */
[class*="st-key-card_"] { position: relative; background: var(--card); border: 1px solid var(--line);
  border-radius: var(--radius); box-shadow: var(--shadow); padding: 26px 22px 22px; min-height: 214px;
  transition: transform .15s ease, box-shadow .15s ease, border-color .15s ease; justify-content: center; }
[class*="st-key-card_"]:hover { transform: translateY(-2px); box-shadow: var(--shadow-hover);
  border-color: var(--accent); }
/* Streamlit gives the button's container an inline width, so inset alone isn't enough - force full size */
[class*="st-key-card_"] [class*="st-key-go_"] { position: absolute !important; inset: 0 !important; z-index: 3;
  margin: 0; width: 100%% !important; max-width: none !important; height: 100%% !important; }
[class*="st-key-card_"] [class*="st-key-go_"] *,
[class*="st-key-card_"] [class*="st-key-go_"] button { width: 100%% !important; height: 100%% !important; }
[class*="st-key-card_"] [class*="st-key-go_"] button { opacity: 0; cursor: pointer; border-radius: var(--radius); }
[class*="st-key-card_"] [class*="st-key-go_"] button:focus-visible { opacity: 1; background: transparent;
  outline: 2px solid var(--accent); outline-offset: 2px; color: transparent; }
.cu-card { text-align: center; }
.cu-icon { width: 58px; height: 58px; margin: 0 auto 12px; border-radius: 50%%; display: grid; place-items: center;
  font-size: 28px; background: radial-gradient(circle at 30%% 30%%, #fff, var(--accent-soft) 70%%);
  border: 1px solid var(--line); }
.cu-title { font-weight: 600; font-size: 16px; color: var(--ink); margin-bottom: 6px; }
.cu-desc { font-size: 13.5px; color: var(--muted); line-height: 1.5; max-width: 560px; margin: 0 auto; }
.cu-badge { display: inline-block; margin-top: 10px; font-size: 11.5px; font-weight: 600; padding: 3px 10px;
  border-radius: 999px; background: var(--accent-soft); color: var(--accent); }
.cu-badge.warn { background: #FEF3E2; color: #B45309; }

/* ---- stat tiles ---- */
.cu-stat { background: var(--card); border: 1px solid var(--line); border-radius: var(--radius);
  padding: 16px 18px; box-shadow: var(--shadow); }
.cu-stat .k { font-size: 12.5px; color: var(--muted); font-weight: 500; }
.cu-stat .v { font-size: 26px; font-weight: 700; color: var(--ink); margin-top: 2px;
  font-variant-numeric: tabular-nums; }

/* ---- login ---- */
.st-key-login_box { background: var(--card); border: 1px solid var(--line); border-radius: 18px;
  padding: 30px 30px 24px; box-shadow: 0 12px 32px -14px rgba(16,24,40,.18); }
.st-key-login_box [data-testid="stForm"] { border: none; padding: 0; }
.cu-login-head { text-align: center; margin-bottom: 8px; }
.cu-login-head h2 { font-size: 22px; margin: 10px 0 4px; padding: 0; }
.cu-login-head p { color: var(--muted); font-size: 14px; margin: 0; }
.cu-hint { font-size: 12.5px; color: var(--muted); background: var(--bg); border-radius: 10px;
  padding: 10px 12px; margin-top: 6px; }

/* ---- buttons + inputs ---- */
.stButton button, .stFormSubmitButton button, .stLinkButton a, .stDownloadButton button {
  border-radius: 10px !important; font-weight: 500; }
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primaryFormSubmit"] {
  background: var(--accent) !important; border-color: var(--accent) !important; }
[data-testid="stTextInputRootElement"], [data-testid="stTextArea"] textarea { border-radius: 10px !important; }
.stTextInput input:focus, .stTextArea textarea:focus { border-color: var(--accent) !important; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: var(--radius) !important; background: var(--card); }

/* ---- text read from documents (OCR) ---- */
.cu-ocr { white-space: pre-wrap; font-size: 14px; line-height: 1.55; background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 10px; padding: 12px 14px; max-height: 320px; overflow-y: auto; color: var(--ink); }

/* ---- footer pills ---- */
.cu-foot { text-align: center; color: var(--muted); font-size: 12.5px; line-height: 1.6;
  max-width: 560px; margin: 28px auto 0; }

@media (max-width: 640px) {
  .block-container { padding-left: 16px; padding-right: 16px; }
  [class*="st-key-card_"] { min-height: 0; }
  .cu-hero h1 { font-size: 22px; }
}
</style>
"""


# once per run, the role picks the accent colors
def inject_css(role: str = "patient"):
    accent, soft = ACCENTS.get(role, ACCENTS["patient"])
    st.markdown(CSS % {"accent": accent, "soft": soft}, unsafe_allow_html=True)


# on_click version for cards - streamlit reruns after a callback anyway, no st.rerun needed
def _open(page: str):
    st.session_state.page = page


# for normal code (not callbacks): switch page and rerun right now
def go(page: str):
    st.session_state.page = page
    st.rerun()


def logo_html(subtitle="IBD care: diary, doctors & research"):
    return (
        f'<div class="cu-logo"><div class="cu-logo-mark">🩺</div>'
        f'<div class="cu-logo-text">ChronUCare<small>{escape(subtitle)}</small></div></div>'
    )


# change password pops up as a modal. quick checks here before bothering the api
@st.dialog("🔑 " + "Change password")
def _change_password_dialog():
    with st.form("cp_form", border=False):
        current = st.text_input(t("cp_current"), type="password")
        new = st.text_input(t("cp_new"), type="password")
        confirm = st.text_input(t("cp_confirm"), type="password")
        submitted = st.form_submit_button(t("cp_save"), type="primary", use_container_width=True)
    if submitted:
        if len(new) < 8:
            st.error(t("cp_short"))
        elif new != confirm:
            st.error(t("cp_mismatch"))
        else:
            try:
                api.post("/auth/change-password", {"current_password": current, "new_password": new})
                st.success(t("cp_done"))
            except ApiError as e:
                st.error(str(e))


# logo | role + username | language | change password | log out
def top_bar(user: dict, on_logout):
    c1, c2, c3, c4, c5 = st.columns([3, 2.2, 1.3, 0.9, 1], vertical_alignment="center")
    c1.markdown(logo_html(), unsafe_allow_html=True)
    # anything that isn't doctor/receptionist shows as patient
    role_label = t({"doctor": "role_doctor", "receptionist": "role_receptionist"}.get(user["role"], "role_patient"))
    c2.markdown(
        f'<div class="cu-user"><span class="cu-role">{escape(role_label)}</span>'
        f'<span class="cu-chip">{escape(user["username"])}</span></div>',
        unsafe_allow_html=True,
    )
    i18n.picker(c3)
    if c4.button("🔑", key="open_cp", help=t("change_password"), width="stretch"):
        _change_password_dialog()
    if c5.button(t("logout"), key="logout", width="stretch"):
        on_logout()
    st.markdown('<hr class="cu-rule">', unsafe_allow_html=True)


def hero(title: str, subtitle: str):
    st.markdown(f'<div class="cu-hero"><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>', unsafe_allow_html=True)


# takes html as is (not escaped), so only pass our own text in here
def strip(html: str):
    st.markdown(f'<div class="cu-strip">{html}</div>', unsafe_allow_html=True)


# a card = a keyed container (css finds it by st-key-card_...) with an invisible button stretched over it
def _card(c: dict):
    with st.container(key=f"card_{c['key']}"):
        badge = ""
        if c.get("badge"):
            cls = "cu-badge warn" if c.get("badge_warn") else "cu-badge"
            badge = f'<div><span class="{cls}">{escape(c["badge"])}</span></div>'
        st.markdown(
            f'<div class="cu-card"><div class="cu-icon">{c["icon"]}</div>'
            f'<div class="cu-title">{escape(c["title"])}</div>'
            f'<div class="cu-desc">{escape(c["desc"])}</div>{badge}</div>',
            unsafe_allow_html=True,
        )
        # on_click runs before the redraw, so one click = one run (no extra st.rerun round trip)
        st.button(
            f"Open {c['title']}",
            key=f"go_{c['key']}",
            on_click=c.get("on_click", _open),
            args=(c.get("arg", c["key"]),),
        )


def card_grid(cards: list[dict]):
    # two per row; an odd last card sits centred, like the reference design
    for i in range(0, len(cards), 2):
        pair = cards[i : i + 2]
        if len(pair) == 2:
            for col, c in zip(st.columns(2, gap="small"), pair, strict=False):
                with col:
                    _card(c)
        else:
            _, mid, _ = st.columns([1, 2, 1])
            with mid:
                _card(pair[0])


# row of number tiles, one column each
def stat_tiles(items: list[tuple[str, str | int]]):
    for col, (k, v) in zip(st.columns(len(items), gap="small"), items, strict=False):
        col.markdown(
            f'<div class="cu-stat"><div class="k">{escape(k)}</div><div class="v">{escape(str(v))}</div></div>',
            unsafe_allow_html=True,
        )


# app.py puts this above every page except home
def back_home():
    if st.button(t("back_home"), key="back_home"):
        go("home")


def footer(text: str):
    st.markdown(f'<div class="cu-foot">{escape(text)}</div>', unsafe_allow_html=True)
