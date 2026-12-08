# who looked at a patient's data, and when. written every time a doctor opens a visit with shared data or a
# shared file, a receptionist opens or adds to an appointment, or someone opens an emailed summary link.
# the patient sees this list in My Appointments -> Sharing settings.
from datetime import UTC, datetime, timedelta

from backend.db import get_conn, one, rows

# streamlit redraws the whole page on every click, so the same doctor on the same page would log dozens of
# rows a minute. one row per person + thing per 10 minutes is plenty
SAME_VIEW_MINUTES = 10

NAME_TABLE = {"doctor": "doctors", "receptionist": "receptionists"}


def _now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def _fmt(d: datetime) -> str:
    return d.strftime("%Y-%m-%d %H:%M:%S")


def record(patient_id: int, viewer_role: str, viewer_id: int | None, action: str, detail: str = "") -> None:
    now = _now()
    recent = one(
        "SELECT id FROM access_log WHERE patient_id = ? AND viewer_role = ? AND COALESCE(viewer_id, 0) = ? "
        "AND action = ? AND detail = ? AND at >= ?",
        (patient_id, viewer_role, viewer_id or 0, action, detail, _fmt(now - timedelta(minutes=SAME_VIEW_MINUTES))),
    )
    if recent:
        return
    name = viewer_role
    if viewer_role in NAME_TABLE and viewer_id is not None:
        # table name comes from NAME_TABLE above, never from a request
        who = one(f"SELECT name FROM {NAME_TABLE[viewer_role]} WHERE id = ?", (viewer_id,))
        name = who["name"] if who else viewer_role
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO access_log (patient_id, viewer_role, viewer_id, viewer_name, action, detail, at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (patient_id, viewer_role, viewer_id, name, action, detail, _fmt(now)),
        )
        conn.commit()


def for_patient(patient_id: int, limit: int = 200) -> list[dict]:
    return rows(
        "SELECT viewer_role, viewer_name, action, detail, at FROM access_log WHERE patient_id = ? "
        "ORDER BY at DESC, id DESC LIMIT ?",
        (patient_id, limit),
    )
