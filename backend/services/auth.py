# logins for patients and doctors - salted password hashes + session tokens
# a token only ever belongs to one role, so a patient token can't open doctor endpoints (and the other way round)
import hashlib
import hmac
import secrets
import time

from sqlalchemy.exc import IntegrityError

from backend.db import get_conn, one

SESSION_HOURS = 12  # after this you just have to log in again
# which table to look the user up in, per role
ROLE_TABLE = {"patient": "patients", "doctor": "doctors", "receptionist": "receptionists"}


# pbkdf2 with a random salt, so two same passwords still look different. stored as "salt$hash"
def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str | None) -> bool:
    # no hash or a weird one (e.g. an account with no password set) -> just say no
    if not stored or "$" not in stored:
        return False
    salt, digest = stored.split("$", 1)
    check = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()
    # compare_digest instead of == so the time taken doesn't leak how much of it matched
    return hmac.compare_digest(check, digest)


def login(role: str, username: str, password: str) -> dict | None:
    table = ROLE_TABLE[role]
    # usernames are saved lowercased, so "Ravi" and "ravi" are the same login
    user = one(f"SELECT id, name, username, password_hash FROM {table} WHERE username = ?", (username.strip().lower(),))
    if not user or not verify_password(password, user["password_hash"]):
        return None  # same answer for wrong username and wrong password, so nobody can fish for usernames
    # random token, saved with the role it's for and when it runs out
    token = secrets.token_urlsafe(32)
    conn = get_conn()
    conn.execute(
        "INSERT INTO sessions (token, role, user_id, expires_at) VALUES (?, ?, ?, ?)",
        (token, role, user["id"], time.time() + SESSION_HOURS * 3600),
    )
    conn.commit()
    conn.close()
    return {
        "token": token,
        "user": {"id": user["id"], "name": user["name"], "username": user["username"], "role": role},
    }


def register_patient(
    name: str, username: str, password: str, phone: str = "", email: str = "", area: str = ""
) -> dict | None:
    """Create a patient account and return None if the username is already taken."""
    username = username.strip().lower()
    conn = get_conn()
    try:
        patient_id = conn.insert(
            "INSERT INTO patients (name, phone, email, area, username, password_hash) VALUES (?, ?, ?, ?, ?, ?)",
            (name.strip(), phone.strip(), email.strip().lower(), area.strip(), username, hash_password(password)),
        )
        conn.commit()
    except IntegrityError:  # username already taken
        conn.close()
        return None
    conn.close()
    # sign them straight in after signing up, no second login step
    token = secrets.token_urlsafe(32)
    conn = get_conn()
    conn.execute(
        "INSERT INTO sessions (token, role, user_id, expires_at) VALUES (?, 'patient', ?, ?)",
        (token, patient_id, time.time() + SESSION_HOURS * 3600),
    )
    conn.commit()
    conn.close()
    return {"token": token, "user": {"id": patient_id, "name": name.strip(), "username": username, "role": "patient"}}


# old tokens stay in the table, they just stop working once expires_at has passed
def get_session(token: str) -> dict | None:
    s = one("SELECT token, role, user_id, expires_at FROM sessions WHERE token = ?", (token,))
    if not s or s["expires_at"] < time.time():
        return None
    return s


# delete the token so it's dead right away, not only when it expires
def logout(token: str):
    conn = get_conn()
    conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
    conn.commit()
    conn.close()
