# receptionist dashboard: queue numbers and the two cards (upcoming, history)
import streamlit as st

from frontend.components.layout import card_grid, footer, hero, stat_tiles
from frontend.views.receptionist_common import appointments


def render(user):
    # or [] so a failed call still draws the page (the error is already shown)
    upcoming = appointments() or []
    history = appointments(history=True) or []
    hero(f"Welcome, {user['name']}.", "Clinic reception · appointment check-in and prescription filing")
    stat_tiles(
        [
            ("Upcoming patients", len(upcoming)),
            ("Completed visits", sum(a["status"] == "completed" for a in history)),
            # completed visits still missing a prescription scan
            ("Prescriptions to scan", sum(not a["has_prescription"] for a in history if a["status"] == "completed")),
        ]
    )
    st.write("")
    card_grid(
        [
            {
                "key": "appointments",
                "icon": "🗓️",
                "title": "Upcoming patients",
                "desc": "Check the clinic queue, mark a consultation complete and attach its prescription scan.",
                "badge": f"{len(upcoming)} appointments" if upcoming else None,
            },
            {
                "key": "history",
                "icon": "🗂️",
                "title": "Patient history",
                "desc": "Find completed visits and add a missing prescription scan.",
                "badge": f"{len(history)} visits" if history else None,
            },
        ]
    )
    footer(
        "Reception can manage appointment status and prescription files. "
        "Clinical diary details remain available only to the doctor and patient."
    )
