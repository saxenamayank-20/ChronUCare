# small "Help" chat that floats at the bottom-right of every page. it only explains how to USE the app
# (where things are, how to do them) - it does not answer medical questions.
# simple keyword rules, so every answer is something the app really does. crisis words always get Tele MANAS.
import re
from html import escape

import streamlit as st

from frontend.i18n import t

# crisis words in english, hinglish and a few hindi spellings - checked before anything else
CRISIS = re.compile(
    r"suicid\w*|kill\s*(my\s*self|myself)|end\s+(my|this)\s+life|(want|wanna)\s+to\s+die|self[\s-]?harm|"
    r"hurt(ing)?\s+my\s*self|(don'?t|do\s+not)\s+want\s+to\s+live|khud\s*kushi|aatm\s*hatya|atmahatya|"
    r"marna\s+chah|jeena\s+nahi|mar\s+ja(na|un|unga|ungi)",
    re.I,
)
# (keywords incl. Hindi, answer key, page to open, page-title key) - checked top to bottom, first match wins
PATIENT_RULES = [
    (
        r"\b(medicine|medicines|tablet|tablets|pill|pills|dose|doses|remind\w*|dawai|dawa|goli|checklist)\b"
        r"|दवा|दवाई|दवाइयाँ|गोली|रिमाइंडर|याद दिला",
        "hb_meds",
        "medicines",
        "c_meds",
    ),
    (
        r"\b(report|reports|prescription|prescriptions|upload|scan|scans|ocr|lab|test result|blood test|x-?ray|mri|"
        r"photo|pdf|document|parcha|parchi)\w*|रिपोर्ट|पर्च|अपलोड|स्कैन|जाँच|दस्तावेज़|लैब",
        "hb_reports",
        "reports",
        "c_reports",
    ),
    (
        r"\b(exercise|fitness|yoga|walk|walking|workout|gym|activity|stretch|vyayam|kasrat)\w*|व्यायाम|कसरत|योग|फ़िटनेस|फिटनेस|सैर",
        "hb_fitness",
        "fitness",
        "c_fitness",
    ),
    (
        r"\b(trend|trends|chart|graph|progress|improv|worse|lab value)\w*|प्रगति|ग्राफ़|ग्राफ|चार्ट|रुझान",
        "hb_trends",
        "trends",
        "c_trends",
    ),
    (
        r"\b(diary|log|symptom|symptoms|entry|today|likh|aaj|how was|record|history|past)\w*"
        r"|डायरी|लक्षण|इतिहास|पुरान|एंट्री",
        "hb_diary",
        "diary",
        "c_diary",
    ),
    (
        r"\b(my appointment|appointments|booking|booked|upcoming|cancel|reschedul)\w*|अपॉइंटमेंट|बुकिंग|रद्द",
        "hb_appts",
        "appointments",
        "c_appts",
    ),
    (
        r"\b(doctor|doctors|book|slot|specialist|gastro|dietitian|clinic|hospital)\w*|डॉक्टर|बुक|विशेषज्ञ|अस्पताल",
        "hb_doctor",
        "find_doctor",
        "c_doctor",
    ),
    (
        r"\b(share|sharing|summary|whatsapp|email|privacy|private|who can see|doctor see|data)\w*"
        r"|साझा|प्राइवेसी|निजी|कौन देख|सारांश|जानकारी",
        "hb_privacy",
        "appointments",
        "c_appts",
    ),
]
# doctors and receptionists get shorter lists, same tuple shape
DOCTOR_RULES = [
    (
        r"\b(report|reports|prescription|prescriptions|document|scan|lab|ocr)\w*|रिपोर्ट|पर्च",
        "hb_d_reports",
        "appointments",
        "c_d_appts",
    ),
    (
        r"\b(appointment|appointments|schedule|booking|today|upcoming|summary|diary|patient file)\w*|अपॉइंटमेंट",
        "hb_d_appts",
        "appointments",
        "c_d_appts",
    ),
    (r"\b(research|paper|papers|guideline|guidelines|library|evidence)\w*|शोध", "hb_d_research", "ask", "c_d_research"),
    (r"\b(history|previous|old|past|last year|seen)\b|इतिहास|पुराने", "hb_d_history", "history", "c_d_history"),
]
RECEPTIONIST_RULES = [
    (r"\b(prescription|prescriptions|scan|upload|document)\w*|पर्च|स्कैन", "hb_d_reports", "appointments", "c_d_appts"),
    (r"\b(history|completed|past|previous)\b|इतिहास|पुराने", "hb_d_history", "history", "c_d_history"),
    (
        r"\b(appointment|appointments|schedule|queue|upcoming|patient)\w*|अपॉइंटमेंट|मरीज़",
        "hb_d_appts",
        "appointments",
        "c_d_appts",
    ),
]
# for every role, tried after the role's own rules. page None = just the text, no button
COMMON_RULES = [
    (r"\b(log ?out|logout|sign ?out|exit)\b|लॉग आउट|बाहर", "hb_logout", None, None),
    (r"\b(password|login|log in|sign in|account|username)\b|पासवर्ड|लॉग इन|साइन इन", "hb_password", None, None),
    (r"\b(home|back|dashboard|main|menu)\b|होम|वापस", "hb_home", "home", "hb_go_home"),
]
# "should i / is it safe / can i eat" - for patients these go to "see a doctor"
ADVICE = re.compile(
    r"\b(should\s+i|can\s+i\s+(take|eat|drink|stop|skip)|is\s+it\s+(safe|ok|normal)|"
    r"what\s+(should|can)\s+i\s+eat|how\s+much\s+(should|can)|cure|diagnos\w*|why\s+do\s+i)\b|"
    r"क्या खाऊँ|लेनी चाहिए|खानी चाहिए|इलाज|सुरक्षित है",
    re.I,
)
# words that mean they're asking how to use the app, these win over ADVICE
NAV = re.compile(
    r"\b(where|how\s+do\s+i|how\s+to|upload|book|open|find|add|remind\w*|kahan|kaise)\b|कहाँ|कैसे|अपलोड|"
    r"बुक|खोल|जोड़|रिमाइंडर",
    re.I,
)
# last check before giving up: anything medicine-ish no rule caught still gets "see a doctor"
MEDICAL = re.compile(
    r"\b(should i|can i|is it safe|what (should|can) i eat|dose|medicine|tablet|dawai|cure|"
    r"treatment|diagnos|why do i|is it normal)\b|दवा|इलाज|क्या खाऊँ|खुराक",
    re.I,
)

# pins the help button to the bottom right. css hack - streamlit has no floating button
CSS = """
<style>
.st-key-helpbot { position: fixed !important; right: 22px; bottom: 22px; z-index: 1000; width: auto !important; }
.st-key-helpbot button { border-radius: 999px !important; background: var(--accent) !important; color: #fff !important;
  border: none !important; padding: 10px 18px !important; box-shadow: 0 8px 24px -8px rgba(16,24,40,.35); }
.st-key-helpbot button p { color: #fff !important; font-weight: 600; }
.cu-hb-msg { padding: 8px 12px; border-radius: 12px; margin: 6px 0; font-size: 14px; line-height: 1.5; }
.cu-hb-msg.user { background: var(--accent-soft); margin-left: 32px; }
.cu-hb-msg.bot { background: var(--bg); border: 1px solid var(--line); margin-right: 16px; }
.cu-hb-msg.crisis { background: #FFF4F2; border: 1px solid #F3C6BD; color: #431407; }
</style>
"""


def _md(text: str) -> str:
    # escape first, then turn **bold** and *italic* into tags
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(text))
    return re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)


# reply for one message: {text, page, label}. page + label turn into a "go there" button
def answer(text: str, role: str) -> dict:
    q = text.strip()
    if CRISIS.search(q):
        return {"text": t("hb_crisis"), "crisis": True}
    # greetings and thanks only count when that's the whole message
    if re.fullmatch(r"(hi+|hello+|hey+|namaste|hii+|नमस्ते|नमस्कार|हेलो)[\s!.।]*", q, re.I):
        return {"text": t("hb_hi")}
    if re.fullmatch(r"(thanks?|thank you|ok(ay)?|great|shukriya|dhanyavad|धन्यवाद|शुक्रिया|ठीक है)[\s!.।]*", q, re.I):
        return {"text": t("hb_thanks")}
    # "should I take / is it safe / can I eat" is a medical question, even if it mentions a medicine -
    # unless it's clearly about using the app ("where / how do I / upload / book")
    if role == "patient" and ADVICE.search(q) and not NAV.search(q):
        return {"text": t("hb_medical"), "page": "find_doctor", "label": t("c_doctor")}
    role_rules = {"patient": PATIENT_RULES, "doctor": DOCTOR_RULES, "receptionist": RECEPTIONIST_RULES}
    # unknown role falls back to the doctor rules
    rules = role_rules.get(role, DOCTOR_RULES) + COMMON_RULES
    for pattern, reply, page, label in rules:
        if re.search(pattern, q, re.I):
            return {"text": t(reply), "page": page, "label": t(label) if label else None}
    if role == "patient" and MEDICAL.search(q):
        return {"text": t("hb_medical"), "page": "find_doctor", "label": t("c_doctor")}
    return {"text": t("hb_unknown_p" if role == "patient" else "hb_unknown_d")}


# starter questions when the chat is empty. receptionists don't get any
SUGGEST = {"patient": ["hb_s1", "hb_s2", "hb_s3", "hb_s4"], "doctor": ["hb_sd1", "hb_sd2", "hb_sd3"]}


# used as an on_click callback, so it runs before the redraw and the new messages show straight away
def _ask(text: str, role: str):
    st.session_state.help_chat.append({"role": "user", "text": text})
    st.session_state.help_chat.append({"role": "bot", **answer(text, role)})


# same trick: set the page in the callback, no st.rerun needed
def _go(page):
    st.session_state.page = page


def render(role: str):
    st.markdown(CSS, unsafe_allow_html=True)
    st.session_state.setdefault("help_chat", [])  # lives in session_state so it survives page changes
    with st.container(key="helpbot"):
        with st.popover(t("hb_button"), width="content"):
            st.markdown(f"**{t('hb_title')}**")
            st.caption(t("hb_sub"))
            # only the last 8 messages, the popover gets too long otherwise
            chat = st.session_state.help_chat[-8:]
            for n, m in enumerate(chat):
                cls = "user" if m["role"] == "user" else ("bot crisis" if m.get("crisis") else "bot")
                st.markdown(f'<div class="cu-hb-msg {cls}">{_md(m["text"])}</div>', unsafe_allow_html=True)
                if m["role"] == "bot" and m.get("crisis"):
                    c1, c2 = st.columns(2)
                    c1.link_button("📞 Tele MANAS 14416", "tel:14416", type="primary", width="stretch")
                    c2.link_button("📞 Emergency 112", "tel:112", width="stretch")
                # jump button only under the newest answer. key uses the chat length so each answer gets a fresh one
                if m["role"] == "bot" and m.get("page") and n == len(chat) - 1:
                    st.button(
                        f"→ {m['label']}",
                        key=f"hb_go_{len(st.session_state.help_chat)}",
                        on_click=_go,
                        args=(m["page"],),
                        type="primary",
                    )
            if not chat:
                for k, s in enumerate(SUGGEST.get(role, [])):
                    st.button(t(s), key=f"hb_s_{k}", on_click=_ask, args=(t(s), role), width="stretch")
            # form so the box empties after sending, then rerun so the reply shows right away
            with st.form("helpbot_form", clear_on_submit=True, border=False):
                c1, c2 = st.columns([4, 1], vertical_alignment="bottom")
                text = c1.text_input("Ask", placeholder=t("hb_ph"), label_visibility="collapsed")
                if c2.form_submit_button(t("hb_send")) and text.strip():
                    _ask(text, role)
                    st.rerun()
