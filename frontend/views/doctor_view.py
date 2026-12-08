# Compatibility exports for the task-specific doctor screens.
from frontend.views.doctor_upcoming import render as render_upcoming


def render():
    render_upcoming()
