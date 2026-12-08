# delete one patient and everything about them: diary, visits, files, medicines, labs, logins.
# for clearing out demo accounts, or when a patient asks for their account to be deleted.
# shows what it would delete first, and only does it with --yes:
#   uv run python scripts/remove_patient.py priya          (just shows the counts)
#   uv run python scripts/remove_patient.py priya --yes    (actually deletes)
# works on whatever database DATABASE_URL points at - check that before using --yes
import sys
from pathlib import Path

# so `from backend...` works when running this file directly
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv  # noqa: E402

from backend.db import get_conn, is_postgres, one, rows  # noqa: E402
from backend.services import storage  # noqa: E402

# child rows first, so nothing is left pointing at a deleted row
WHAT = [
    ("med_logs", "patient_id = :p"),
    ("medicines", "patient_id = :p"),
    ("lab_values", "patient_id = :p"),
    ("activities", "patient_id = :p"),
    ("entries", "patient_id = :p"),
    ("appointment_documents", "appointment_id IN (SELECT id FROM appointments WHERE patient_id = :p)"),
    ("documents", "patient_id = :p"),
    ("appointments", "patient_id = :p"),
    ("access_log", "patient_id = :p"),
    ("share_links", "patient_id = :p"),
    ("sessions", "role = 'patient' AND user_id = :p"),
]


def remove(username: str, really: bool) -> bool:
    p = one("SELECT id, name FROM patients WHERE username = ?", (username,))
    if not p:
        print(f"no patient with username '{username}'")
        return False
    pid = p["id"]
    print(f"{p['name']} (username {username}, id {pid}) on {'Postgres' if is_postgres() else 'local SQLite'}:")
    for table, where in WHAT:
        n = one(f"SELECT COUNT(*) AS n FROM {table} WHERE {where}", {"p": pid})
        print(f"  {table}: {n['n'] if n else 0}")
    if not really:
        print("nothing deleted - run again with --yes to delete all of this")
        return True

    files = [d["stored_name"] for d in rows("SELECT stored_name FROM documents WHERE patient_id = ?", (pid,))]
    with get_conn() as conn:
        # their booked slots that haven't happened yet go back to being free for other patients
        conn.execute(
            "UPDATE slots SET booked = 0 WHERE id IN (SELECT slot_id FROM appointments WHERE patient_id = :p "
            "AND status != 'completed')",
            {"p": pid},
        )
        for table, where in WHAT:
            conn.execute(f"DELETE FROM {table} WHERE {where}", {"p": pid})
        conn.execute("DELETE FROM patients WHERE id = :p", {"p": pid})
        conn.commit()  # all or nothing: if anything above failed, none of it is saved
    # files last - once the rows are gone nothing can point at them any more
    for name in files:
        storage.get_store().delete(storage.key_for(pid, name))
    print(f"deleted {p['name']} and {len(files)} uploaded file(s)")
    return True


if __name__ == "__main__":
    load_dotenv()
    args = [a for a in sys.argv[1:] if a != "--yes"]
    if len(args) != 1:
        sys.exit("usage: python scripts/remove_patient.py <username> [--yes]")
    sys.exit(0 if remove(args[0], "--yes" in sys.argv) else 1)
