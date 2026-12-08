# make a receptionist account and tie it to one doctor. there's no signup page for receptionists on purpose,
# the clinic runs this:  python scripts/add_receptionist.py
"""Provision a receptionist login from the clinic side; receptionists cannot self-register."""

import getpass
import sys
from pathlib import Path

# so `from backend...` works when running this file directly
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.db import get_conn, init_db, rows  # noqa: E402
from backend.services.auth import hash_password  # noqa: E402


# list the doctors and keep asking until they type an id that's actually in the list
def _pick_doctor(conn) -> int:
    doctors = rows("SELECT id, name, specialty, clinic FROM doctors ORDER BY name")
    if not doctors:
        raise SystemExit("No doctors in the database yet. Run scripts/seed_demo.py first (or add doctors manually).")
    print("\nAvailable doctors:")
    for d in doctors:
        print(f"  [{d['id']}] {d['name']} — {d['specialty']}, {d['clinic']}")
    while True:
        raw = input("\nEnter doctor ID to assign: ").strip()
        try:
            did = int(raw)
            if any(d["id"] == did for d in doctors):
                return did
        except ValueError:
            pass  # typed something that isn't a number, just ask again
        print("Please enter a valid ID from the list above.")


def main():
    init_db()  # makes sure the tables (and receptionists.doctor_id) exist first
    name = input("Receptionist name: ").strip()
    username = input("Username: ").strip().lower()
    password = getpass.getpass("Temporary password (8+ characters): ")  # hidden while typing
    if len(name) < 2 or len(username) < 3 or len(password) < 8:
        raise SystemExit("Name, username, or password is too short.")
    conn = get_conn()
    doctor_id = _pick_doctor(conn)
    try:
        conn.execute(
            "INSERT INTO receptionists (name, username, password_hash, doctor_id) VALUES (?, ?, ?, ?)",
            (name, username, hash_password(password), doctor_id),
        )
        conn.commit()
    except Exception as ex:  # most likely the username is already taken (it's unique)
        conn.close()
        raise SystemExit(f"Could not create receptionist: {ex}") from ex
    conn.close()
    doctor = next(d for d in rows("SELECT name FROM doctors WHERE id = ?", (doctor_id,)))
    print(f"Receptionist account '{username}' created and assigned to {doctor['name']}.")


if __name__ == "__main__":
    main()
