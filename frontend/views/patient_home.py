# patient dashboard: greeting, this-week strip, medicines due now, feature cards (in the language picked at the top)
from datetime import date

import streamlit as st

from frontend.components.layout import card_grid, footer, go, hero, strip
from frontend.i18n import t
from frontend.services import api_client as api
from frontend.services.api_client import ApiError

# backend trend status -> text key
STATUS = {
    "worse": "status_worse",
    "improving": "status_improving",
    "about the same": "status_same",
    "no comparison": "status_nocompare",
    "no data": "status_nodata",
}


def render(user):
    # just the first name, dropping anything in brackets after the name
    first = user["name"].split(" (")[0].split()[0]
    hero(t("welcome", name=first), t("explore"))

    # each call on its own, so one failing only blanks its own bit - the page still draws (one error shown at most)
    errors: list[str] = []

    def fetch(path, default, **params):
        try:
            return api.get(path, **params)
        except ApiError as e:
            errors.append(str(e))
            return default

    trend = fetch("/trends", None)
    upcoming = [
        a
        for a in fetch("/me/appointments", [], history_days=0)
        if a["date"] >= date.today().isoformat() and a["status"] != "completed"
    ]
    n_docs = len(fetch("/me/documents", []))
    doses = fetch("/me/medicines/checklist", [])
    if errors:
        st.error(errors[0])
    if trend:
        strip(f"<b>{t('week_label')}</b> {t(STATUS[trend['status']])}")

    # medicines whose time has come and aren't ticked yet
    due = [d for d in doses if d["overdue"]]
    if due:
        c1, c2 = st.columns([5, 1], vertical_alignment="center")
        names = ", ".join(f"{d['name']} ({d['time']})" for d in due)
        c1.warning(t("meds_due_banner", list=names))
        if c2.button(t("meds_open"), width="stretch"):
            go("medicines")
    # badge on the medicines card: how many doses are left today, or all done
    left = sum(not d["taken"] for d in doses)
    meds_badge = (t("badge_meds_due", n=left) if left else t("badge_meds_done")) if doses else None

    # first upcoming one goes on the appointments card badge
    nxt = upcoming[0] if upcoming else None
    # card keys are page names, clicking one goes to that page
    card_grid(
        [
            {"key": "diary", "icon": "📝", "title": t("c_diary"), "desc": t("c_diary_d")},
            {
                "key": "trends",
                "icon": "📈",
                "title": t("c_trends"),
                "desc": t("c_trends_d"),
                "badge": t("badge_worse") if trend and trend["status"] == "worse" else None,
                "badge_warn": True,
            },
            {"key": "find_doctor", "icon": "🏥", "title": t("c_doctor"), "desc": t("c_doctor_d")},
            {
                "key": "appointments",
                "icon": "📅",
                "title": t("c_appts"),
                "desc": t("c_appts_d"),
                "badge": t("badge_next", when=f"{nxt['date']} {nxt['time']}") if nxt else None,
            },
            {
                "key": "reports",
                "icon": "🧾",
                "title": t("c_reports"),
                "desc": t("c_reports_d"),
                "badge": t("badge_saved", n=n_docs) if n_docs else None,
            },
            {
                "key": "medicines",
                "icon": "💊",
                "title": t("c_meds"),
                "desc": t("c_meds_d"),
                "badge": meds_badge,
                "badge_warn": bool(due),
            },
            {"key": "fitness", "icon": "🧘", "title": t("c_fitness"), "desc": t("c_fitness_d")},
        ]
    )
    footer(t("disclaimer"))
