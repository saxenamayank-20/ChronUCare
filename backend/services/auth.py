# logins for patients, doctors and receptionists - salted password hashes + session tokens
# a token only ever belongs to one role, so a patient token can't open doctor endpoints (and the other way round)
import hashlib
import hmac
import secrets
import time
from collections.abc import Callable

from sqlalchemy.exc import IntegrityError

from backend.db import get_conn, one

SESSION_HOURS = 12  # after this you just have to log in again
# which table to look the user up in, per role
ROLE_TABLE = {"patient": "patients", "doctor": "doctors", "receptionist": "receptionists"}

# guessing passwords: 5 wrong in a row -> that account is locked for 15 minutes.
# it's per account, not per IP, because every request comes through the Streamlit server's one IP anyway
MAX_FAILURES = 5
LOCK_MINUTES = 15

# the passwords people pick most often (from public leaked-password lists). 8+ characters isn't enough
# on its own - "12345678" and "password" are always the first guesses
COMMON_PASSWORDS = frozenset(
    """
    12345678 123456789 1234567890 0123456789 87654321 98765432 11111111 00000000 12341234 12121212
    password password1 password12 password123 passw0rd p@ssword p@ssw0rd qwertyui qwerty123 qwerty1234
    qwertyuiop asdfghjk asdfghjkl zxcvbnm1 1q2w3e4r 1qaz2wsx qazwsxedc iloveyou iloveyou1 sunshine
    princess football baseball welcome1 welcome123 letmein1 abcd1234 abc12345 aa123456 admin123
    administrator superman batman123 trustno1 starwars whatever computer internet master123 monkey123
    dragon123 shadow123 michael1 jennifer charlie1 freedom1 secret123 changeme changeme1 default1
    test1234 testtest india123 india@123 bharat123 krishna1 ganesh123 sairam123 omsairam jaishreeram
    mumbai123 delhi123 cricket1 sachin10 chronucare chronucare1 chronucare123 health123 doctor123
    patient1 patient123 hospital
    """.split()
)


class LockedOut(Exception):
    def __init__(self, minutes: int):
        super().__init__(f"Too many wrong passwords. Please wait {minutes} minutes and try again.")
        self.minutes = minutes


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


def password_problem(password: str, username: str = "") -> str | None:
    """what's wrong with a new password, or None if it's fine. used for sign up and change password"""
    if len(password) < 8:
        return "Choose a password with at least 8 characters."
    if len(password) > 128:
        return "That password is too long - please keep it under 128 characters."
    low = password.lower()
    if low in COMMON_PASSWORDS or len(set(password)) < 3:  # "aaaaaaaa", "abababab" and the like
        return "That password is too easy to guess. Try a few words together, or mix in numbers and symbols."
    if username and username.lower() in low:
        return "Your password shouldn't contain your username."
    return None


# the token goes to the browser; the database only gets its sha256. a plain sha256 is enough here (unlike
# passwords) because the token is 32 random bytes - there's nothing to guess
def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _new_session(role: str, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    now = time.time()
    with get_conn() as conn:
        conn.execute("DELETE FROM sessions WHERE expires_at < ?", (now,))  # tidy up old ones while we're here
        conn.execute(
            "INSERT INTO sessions (token_hash, role, user_id, expires_at) VALUES (?, ?, ?, ?)",
            (hash_token(token), role, user_id, now + SESSION_HOURS * 3600),
        )
        conn.commit()
    return token


# ---------- lock-out after too many wrong passwords ----------
def _check_not_locked(key: str) -> None:
    row = one("SELECT locked_until FROM login_attempts WHERE key = ?", (key,))
    left = (row["locked_until"] or 0) - time.time() if row else 0
    if left > 0:
        raise LockedOut(max(1, round(left / 60)))


def _record_failure(key: str) -> None:
    now = time.time()
    with get_conn() as conn:
        row = conn.execute("SELECT failures, last_failure FROM login_attempts WHERE key = ?", (key,)).fetchone()
        # a wrong password from ages ago doesn't count towards a new run of them
        failures = row["failures"] + 1 if row and now - row["last_failure"] < LOCK_MINUTES * 60 else 1
        locked = now + LOCK_MINUTES * 60 if failures >= MAX_FAILURES else None
        if locked:
            failures = 0  # after the lock runs out they get a fresh 5 tries
        if row:
            conn.execute(
                "UPDATE login_attempts SET failures = ?, last_failure = ?, locked_until = ? WHERE key = ?",
                (failures, now, locked, key),
            )
        else:
            conn.execute(
                "INSERT INTO login_attempts (key, failures, last_failure, locked_until) VALUES (?, ?, ?, ?)",
                (key, failures, now, locked),
            )
        # forget anything older than a day, so made-up usernames don't pile up forever
        conn.execute("DELETE FROM login_attempts WHERE last_failure < ? AND key != ?", (now - 86400, key))
        conn.commit()


def _clear_failures(key: str) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM login_attempts WHERE key = ?", (key,))
        conn.commit()


def login(role: str, username: str, password: str, also_check: Callable[[int], bool] | None = None) -> dict | None:
    """token + user, or None for a wrong login. raises LockedOut after too many wrong tries.
    also_check(user_id) is for anything else that must be right (the receptionist's doctor id) - getting that
    wrong counts as a wrong try too"""
    table = ROLE_TABLE[role]
    # usernames are saved lowercased, so "Ravi" and "ravi" are the same login
    username = username.strip().lower()
    key = f"{role}:{username}"
    _check_not_locked(key)  # before even looking at the password, so a locked account can't be guessed at
    user = one(f"SELECT id, name, username, password_hash FROM {table} WHERE username = ?", (username,))
    ok = bool(user) and verify_password(password, user["password_hash"] if user else None)
    if ok and also_check and user:
        ok = also_check(user["id"])
    if not ok or not user:
        _record_failure(key)
        return None  # same answer for wrong username and wrong password, so nobody can fish for usernames
    _clear_failures(key)
    return {
        "token": _new_session(role, user["id"]),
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
    token = _new_session("patient", patient_id)
    return {"token": token, "user": {"id": patient_id, "name": name.strip(), "username": username, "role": "patient"}}


# old tokens just stop working once expires_at has passed (and get cleared out at the next login)
def get_session(token: str) -> dict | None:
    s = one("SELECT role, user_id, expires_at FROM sessions WHERE token_hash = ?", (hash_token(token),))
    if not s or s["expires_at"] < time.time():
        return None
    return s


# delete the token so it's dead right away, not only when it expires
def logout(token: str):
    with get_conn() as conn:
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (hash_token(token),))
        conn.commit()


# after a password change every other login of that account is ended, in case someone else had one
def end_other_sessions(role: str, user_id: int, keep_token: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "DELETE FROM sessions WHERE role = ? AND user_id = ? AND token_hash != ?",
            (role, user_id, hash_token(keep_token)),
        )
        conn.commit()


def change_password(role: str, user_id: int, current: str, new: str, keep_token: str) -> str | None:
    """None when it's changed, otherwise what went wrong. raises LockedOut like login does - a wrong current
    password counts as a wrong try, so a stolen session can't be used to guess the real password"""
    table = ROLE_TABLE[role]  # from our own dict, so the f-string sql is safe
    user = one(f"SELECT id, username, password_hash FROM {table} WHERE id = ?", (user_id,))
    if not user:
        return "Account not found."
    key = f"{role}:{user['username']}"
    _check_not_locked(key)
    if not verify_password(current, user["password_hash"]):
        _record_failure(key)
        return "Current password is incorrect."
    problem = password_problem(new, user["username"])
    if problem:
        return problem
    with get_conn() as conn:
        conn.execute(f"UPDATE {table} SET password_hash = ? WHERE id = ?", (hash_password(new), user_id))
        conn.commit()
    end_other_sessions(role, user_id, keep_token)
    return None
