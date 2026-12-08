# leftover entry point. nothing in the app imports it now (app.py uses the doctor_*.py pages directly),
# render() just shows the upcoming list
from frontend.views.doctor_upcoming import render as render_upcoming


def render():
    render_upcoming()
