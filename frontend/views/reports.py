# reports & prescriptions: upload a photo or PDF, the text is read automatically (OCR), lab values go to
# My Trends, and the patient decides which documents their doctors can see.
from datetime import date
from html import escape

import streamlit as st

from frontend.components.layout import go
from frontend.components.ui import page_tabs
from frontend.i18n import t
from frontend.services import api_client as api
from frontend.services.api_client import ApiError

KINDS = ["prescription", "report", "scan", "other"]
# filter radio label key -> kind (None = everything)
FILTERS = {"rf_all": None, "rf_presc": "prescription", "rf_reports": "report", "rf_scans": "scan", "rf_other": "other"}

# the 'visible to doctors' / 'only me' pill
CSS = """
<style>
.cu-doc-meta { font-size: 13px; color: var(--muted); }
.cu-pill { display: inline-block; font-size: 11.5px; font-weight: 600; padding: 2px 9px; border-radius: 999px;
  margin-left: 6px; }
.cu-pill.on { background: var(--accent-soft); color: var(--accent); }
.cu-pill.off { background: #F1F0EC; color: var(--muted); }
</style>
"""


def _kind(k):
    return t(f"k_{k}")


# upload form. clear_on_submit empties it after each upload
def _upload():
    with st.form("upload_doc", clear_on_submit=True):
        st.markdown(f"**{t('rp_add')}**")
        f = st.file_uploader(t("rp_file"), type=["jpg", "jpeg", "png", "webp", "pdf"])
        c1, c2, c3 = st.columns([1.2, 1.6, 1])
        kind = c1.selectbox(t("rp_type"), KINDS, format_func=_kind)
        title = c2.text_input(t("rp_name"), placeholder=t("rp_name_ph"))
        doc_date = c3.date_input(t("rp_date"), value=date.today(), max_value=date.today())
        shared = st.checkbox(t("rp_share"), value=True)
        submitted = st.form_submit_button(t("rp_upload"), type="primary")
    if not submitted:
        return
    if not f:
        st.warning(t("rp_choose"))
        return
    with st.spinner(t("rp_reading")):
        try:
            d = api.post_file(
                "/me/documents",
                f.name,
                f.getvalue(),
                f.type or "application/octet-stream",
                {"kind": kind, "title": title, "doc_date": doc_date.isoformat(), "shared": str(shared).lower()},
            )
            # count the lab values the backend pulled out of this file, just for the message
            n_values = sum(v["document_id"] == d["id"] for v in api.get("/me/labs")["values"])
        except ApiError as e:
            st.error(str(e))
            return
    # readable prescription -> see if any medicines can be picked up from it, then offer to set up reminders
    if d["kind"] == "prescription" and d["ocr_status"] == "ok":
        try:
            n_meds = len(api.get(f"/me/medicines/suggest/{d['id']}")["suggestions"])
        except ApiError:
            n_meds = 0
        if n_meds:
            st.session_state.rx_prompt = (d["id"], n_meds)
    # message goes through session_state since we rerun straight after
    if d["ocr_status"] == "ok":
        st.session_state.rp_flash = (
            "success",
            t("rp_ok", title=d["title"]) + (" " + t("rp_ok_values", n=n_values) if n_values else ""),
        )
    else:
        st.session_state.rp_flash = ("warning", t("rp_empty", title=d["title"]))
    # jump to the My documents tab (index 1) with the new doc already opened
    st.session_state.open_doc = d["id"]
    st.session_state.rp_tab_go = 1
    st.rerun()


# sends the patient to Medicines with this prescription already picked
def _reminders_button(doc_id, key):
    if st.button(t("rp_meds_go"), key=key, type="primary"):
        st.session_state.med_doc = doc_id
        st.session_state.md_tab_go = 2  # open Medicines on the Add tab with this prescription picked
        st.session_state.rx_prompt = None
        go("medicines")


# one document as an expander: file on the left, the read text + lab values on the right, edit form below
def _doc(d: dict, labs: dict, lab_values: list[dict]):
    pill = (
        f'<span class="cu-pill on">{escape(t("rp_visible"))}</span>'
        if d["shared"]
        else f'<span class="cu-pill off">{escape(t("rp_only_me"))}</span>'
    )
    # only the doc we just uploaded/saved opens by itself. the split keeps just the emoji from the kind label
    with st.expander(
        f"{_kind(d['kind']).split(' ', 1)[0]} {d['title']} · {d['doc_date']}",
        expanded=st.session_state.get("open_doc") == d["id"],
    ):
        st.markdown(
            f'<div class="cu-doc-meta">{escape(_kind(d["kind"]))} · {escape(d["filename"])} · '
            f"{d['size'] // 1024} KB {pill}</div>",
            unsafe_allow_html=True,
        )

        left, right = st.columns([1, 1.3], gap="medium")
        with left:
            try:
                data = api.get_bytes(f"/me/documents/{d['id']}/file")
            except ApiError as e:
                st.error(str(e))
                data = None
            # only images get a preview, pdfs just get the download button
            if data and d["mime"].startswith("image/"):
                st.image(data, width="stretch")
            if data:
                st.download_button(t("rp_download"), data, d["filename"], d["mime"], key=f"dl_{d['id']}")
        with right:
            st.markdown(f"**{t('rp_text')}**")
            if d["ocr_text"]:
                st.markdown(f'<div class="cu-ocr">{escape(d["ocr_text"])}</div>', unsafe_allow_html=True)
            else:
                st.caption(t("rp_no_text"))
            st.caption(t("rp_check"))
            if d["kind"] == "prescription" and d["ocr_text"]:
                _reminders_button(d["id"], f"rx_{d['id']}")
            found = [v for v in lab_values if v["document_id"] == d["id"]]
            if found:
                st.markdown(f"**{t('rp_values')}**")
                st.markdown(
                    "  \n".join(
                        f"- {t('lab_' + v['test'])}: **{v['value']:g} {labs[v['test']]['unit']}**" for v in found
                    )
                )

        # fix the title/type/text if the OCR got it wrong, or change who can see it
        with st.form(f"edit_{d['id']}"):
            c1, c2 = st.columns([2, 1])
            title = c1.text_input(t("rp_name_l"), d["title"])
            kind_new = c2.selectbox(t("rp_type"), KINDS, index=KINDS.index(d["kind"]), format_func=_kind)
            text = st.text_area(t("rp_fix"), d["ocr_text"] or "", height=140)
            shared = st.toggle(t("rp_visible"), value=bool(d["shared"]))
            s1, s2 = st.columns(2)
            save = s1.form_submit_button(t("rp_save"), type="primary")
            remove = s2.form_submit_button(t("rp_delete"))
        if save:
            try:
                api.patch(
                    f"/me/documents/{d['id']}", {"title": title, "kind": kind_new, "ocr_text": text, "shared": shared}
                )
                st.session_state.open_doc = d["id"]  # keep it open after the rerun
                st.rerun()
            except ApiError as e:
                st.error(str(e))
        # delete asks first. confirm_delete holds which doc is waiting for a yes/no
        if remove:
            st.session_state.confirm_delete = d["id"]
        if st.session_state.get("confirm_delete") == d["id"]:
            st.warning(t("rp_confirm"))
            y, n = st.columns(2)
            if y.button(t("rp_yes_delete"), key=f"yes_{d['id']}", type="primary"):
                try:
                    api.delete(f"/me/documents/{d['id']}")
                except ApiError as e:
                    st.error(str(e))
                st.session_state.confirm_delete = None
                st.rerun()
            if n.button(t("rp_keep"), key=f"no_{d['id']}"):
                st.session_state.confirm_delete = None
                st.rerun()


def render():
    st.markdown(CSS, unsafe_allow_html=True)
    st.header(t("rp_title"))
    st.caption(t("rp_sub"))
    try:
        docs = api.get("/me/documents")
        lab_data = api.get("/me/labs")
    except ApiError as e:
        st.error(str(e))
        return

    # doc count in the tab label. page_tabs keeps the right tab open even when the count changes
    up_tab, docs_tab = page_tabs([f"📤 {t('rp_add')}", f"📁 {t('rp_mine')} ({len(docs)})"], "rp_tab")

    with up_tab:
        _upload()

    with docs_tab:
        # flash = (st function name, text), left by _upload
        if flash := st.session_state.pop("rp_flash", None):
            getattr(st, flash[0])(flash[1])
        # 'found N medicines, set up reminders?' prompt after uploading a prescription
        if st.session_state.get("rx_prompt"):
            doc_id, n = st.session_state.rx_prompt
            st.info(t("rp_meds_found", n=n))
            _reminders_button(doc_id, "rx_prompt_btn")
        # filter by kind
        pick = st.radio(t("rp_mine"), list(FILTERS), format_func=t, horizontal=True, label_visibility="collapsed")
        shown = [d for d in docs if FILTERS[pick] in (None, d["kind"])]
        if not shown:
            st.info(t("rp_nothing"))
        for d in shown:
            _doc(d, lab_data["tests"], lab_data["values"])
