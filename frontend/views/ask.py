# Ask ChronUCare - a chat. answers come only from the research papers, with the source shown.
# earlier questions are sent along so short follow-ups ("what about children?") keep the topic.
from html import escape

import streamlit as st

from frontend.services import api_client as api
from frontend.services.api_client import ApiError

CSS = """
<style>
.cu-crisis { background: #FFF4F2; border: 1px solid #F3C6BD; border-left: 4px solid #C2410C; border-radius: 12px;
  padding: 14px 16px; color: #431407; font-size: 15px; line-height: 1.55; }
.cu-crisis b { color: #9A3412; }
.cu-lead { font-weight: 600; margin-bottom: 4px; }
.cu-point { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 10px 14px;
  margin: 8px 0; line-height: 1.55; }
.cu-point.first { border-left: 4px solid var(--accent); }
.cu-src { display: block; font-size: 12px; color: var(--muted); margin-top: 4px; }
.cu-gloss { font-size: 13.5px; color: var(--muted); margin-top: 6px; }
.cu-gloss b { color: var(--ink); }
.cu-next { font-size: 12.5px; color: var(--muted); margin: 10px 0 2px; font-weight: 500; }
[data-testid="stChatMessage"] { background: transparent; }
</style>
"""


def _send(text: str):
    st.session_state.chat_pending = text


def _ask(question: str):
    # only real IBD questions are carried forward as context (not crisis, small talk or off-topic messages)
    msgs = st.session_state.chat
    history = [
        m["content"]
        for m, reply in zip(msgs, msgs[1:], strict=False)
        if m["role"] == "user" and reply.get("data", {}).get("kind") in ("answer", "passages_only", "not_found")
    ]
    st.session_state.chat.append({"role": "user", "content": question})
    try:
        r = api.post("/ask", {"question": question, "history": history})
    except ApiError as e:
        r = {"kind": "error", "answer": str(e)}
    st.session_state.chat.append({"role": "assistant", "content": r.get("answer", ""), "data": r})


def _render_answer(r: dict, i: int, last: bool):
    kind = r.get("kind")
    if kind == "crisis":
        st.markdown(f'<div class="cu-crisis">{escape(r["answer"])}</div>', unsafe_allow_html=True)
        cols = st.columns(len(r["helplines"]))
        for col, h in zip(cols, r["helplines"], strict=False):
            col.link_button(
                f"📞 {h['label']}",
                f"tel:{h['tel']}",
                width="stretch",
                type="primary" if h is r["helplines"][0] else "secondary",
            )
        st.caption("Tele MANAS: free, confidential, 24×7 mental-health support from the Government of India.")
        return
    if kind == "error":
        st.error(r["answer"])
        return

    if r.get("medicine_question"):
        st.warning(r["answer"])
    elif kind in ("answer", "passages_only"):
        st.markdown(f'<div class="cu-lead">{escape(r["answer"])}</div>', unsafe_allow_html=True)
    else:
        st.write(r["answer"])

    for n, p in enumerate(r.get("points", [])):
        src = p["source"].removesuffix(".pdf") + (f", page {p['page']}" if p.get("page") else "")
        st.markdown(
            f'<div class="cu-point{" first" if n == 0 else ""}">{escape(p["text"])}'
            f'<span class="cu-src">📄 {escape(src)}</span></div>',
            unsafe_allow_html=True,
        )

    if r.get("glossary"):
        words = " · ".join(f"<b>{g['term']}</b>: {g['meaning']}" for g in r["glossary"])
        st.markdown(f'<div class="cu-gloss">💡 In plain words: {words}</div>', unsafe_allow_html=True)

    if r.get("passages"):
        with st.expander("Read the full passages from the papers", expanded=(kind == "passages_only")):
            for p in r["passages"]:
                src = p["source"] + (f", page {p['page']}" if p.get("page") else "")
                st.caption(f"{src} (match {p['score']})")
                st.write(p["text"][:900] + ("..." if len(p["text"]) > 900 else ""))

    # follow-up chips only under the latest answer
    if last and r.get("suggestions"):
        st.markdown('<div class="cu-next">You could also ask</div>', unsafe_allow_html=True)
        cols = st.columns(len(r["suggestions"]))
        for k, (col, s) in enumerate(zip(cols, r["suggestions"], strict=False)):
            col.button(s, key=f"sugg_{i}_{k}", on_click=_send, args=(s,), width="stretch")


def render():
    st.markdown(CSS, unsafe_allow_html=True)
    st.session_state.setdefault("chat", [])

    c1, c2 = st.columns([5, 1], vertical_alignment="bottom")
    is_doctor = (st.session_state.get("auth") or {}).get("role") == "doctor"
    c1.header("Research Library" if is_doctor else "Ask ChronUCare")
    if st.session_state.chat and c2.button("New chat", width="stretch"):
        st.session_state.chat = []
        st.rerun()
    if is_doctor:
        st.caption(
            "Answers are sentences quoted word for word from the IBD research papers and guidelines loaded "
            "into ChronUCare, each with its source and page. Nothing is generated. Follow-up questions work."
        )
    else:
        st.caption(
            "Answers come only from the research papers and guidelines loaded into ChronUCare, with the "
            "source shown. Ask follow-up questions any time. Not medical advice."
        )

    typed = st.chat_input("Ask about Crohn's, colitis, diet, sleep, stress... (English or Hinglish)")
    question = typed or st.session_state.pop("chat_pending", None)
    if question and question.strip():
        _ask(question.strip())

    if not st.session_state.chat:
        with st.chat_message("assistant", avatar="🩺"):
            st.write(
                "Hi! Ask me anything about Crohn's, colitis or gut health. "
                "I'll answer from the research papers and show you where it comes from."
            )
            for k, (col, s) in enumerate(
                zip(
                    st.columns(3),
                    ["What can trigger a flare?", "Does stress affect IBD?", "How does IBD affect sleep?"],
                    strict=False,
                )
            ):
                col.button(s, key=f"start_{k}", on_click=_send, args=(s,), width="stretch")
        return

    msgs = st.session_state.chat
    for i, m in enumerate(msgs):
        if m["role"] == "user":
            with st.chat_message("user", avatar="🙂"):
                st.write(m["content"])
        else:
            with st.chat_message("assistant", avatar="🩺"):
                _render_answer(m["data"], i, last=(i == len(msgs) - 1))
