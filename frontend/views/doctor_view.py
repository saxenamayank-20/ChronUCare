# Compatibility exports for the task-specific doctor screens.
from frontend.views.doctor_history import render as render_history
from frontend.views.doctor_patient import render as render_patient
from frontend.views.doctor_upcoming import render as render_upcoming


def render():
    render_upcoming()
