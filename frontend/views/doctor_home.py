# doctor dashboard: greeting, appointment numbers, feature cards
from datetime import date, timedelta

import streamlit as st

from frontend.components.layout import card_grid, footer, hero, stat_tiles
from frontend.services import api_client as api
from frontend.services.api_client import ApiError


def render(user):
    # need both up front, if either fails there's nothing useful to show
    try:
        me = api.get("/doctor/me")
        appts = api.get("/doctor/appointments")
    except ApiError as e:
        st.error(str(e))
        return
    # drop the "(Demo)" tag from the seeded doctor names
    hero(f"Good to see you, {me['name'].replace(' (Demo)', '')}.", f"{me['specialty']} · {me['clinic']}, {me['area']}")

    # receptionists can't log in without this id, so make it hard to miss
    st.info(
        f"🪪 **Your Doctor ID is {me['id']}** — share this number with your receptionist. "
        f"They need it along with their username and password to log in to the clinic queue.",
        icon=None,
    )

    today = date.today().isoformat()
    # iso date strings compare fine as text. api sends these sorted by date+time, so upcoming[0] is the next one
    upcoming = [a for a in appts if a["date"] >= today and a["status"] != "completed"]
    shared = [a for a in upcoming if a["consent_share"]]
    stat_tiles(
        [
            ("Appointments today", sum(a["date"] == today and a["status"] != "completed" for a in appts)),
            ("Upcoming", len(upcoming)),
            ("Diaries shared with you", len(shared)),
        ]
    )
    st.write("")

    nxt = upcoming[0] if upcoming else None
    # attention flags come from the backend (worse week, blood, fever, urgent warning in the shared diary)
    attention = sum(bool(a["attention"]) for a in upcoming)
    # unique patients for the history card badge: anyone with a completed visit, or a past one this year
    seen = len(
        {
            a["patient_id"]
            for a in appts
            if a["status"] == "completed"
            or (a["date"] < today and a["date"] >= (date.today() - timedelta(days=365)).isoformat())
        }
    )
    # card keys double as page names - clicking a card sets st.session_state.page to its key
    card_grid(
        [
            {
                "key": "appointments",
                "icon": "🗓️",
                "title": "Upcoming appointments",
                "desc": "Your schedule as a table: reason, last visit with you, and who needs attention. "
                "Click a patient "
                "for their full file.",
                "badge": f"Next: {nxt['date']} {nxt['time']} · {nxt['patient_name'].split(' (')[0]}" if nxt else None,
            },
            {
                "key": "history",
                "icon": "🗂️",
                "title": "Patient history",
                "desc": "Everyone you've seen in the last year, with their last visit and reason.",
                "badge": f"{seen} patients" if seen else None,
            },
            {
                "key": "ask",
                "icon": "📚",
                "title": "Research Library",
                "desc": "Ask about IBD and get answers taken word for word from the research papers and "
                "guidelines, with "
                "the source and page.",
            },
        ]
    )
    if attention:
        st.warning(
            f"⚠️ {attention} upcoming patient{'s' if attention != 1 else ''} may need attention "
            "(worse symptoms, blood, fever or an urgent warning in their diary)."
        )
    footer(
        "Patient-reported data, not a clinical record. You only see diaries that patients "
        "explicitly shared for an appointment with you."
    )
