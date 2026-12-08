# Security

ChronUCare holds health data: symptom diaries, lab reports, prescriptions and appointments. This page explains how
that data is protected, what is still missing, and how to report a problem.

## Reporting a problem

Please don't open a public issue for a security problem. Use GitHub's private report instead: the repository's
**Security** tab, then **Report a vulnerability**.

## Accounts and logins

| What | How |
| --- | --- |
| Passwords | Stored as PBKDF2-SHA256 hashes (200,000 rounds, random salt per password). The password itself is never stored. |
| Password rules | At least 8 characters. The most common passwords (`12345678`, `password123`, …), repeated characters, and passwords containing the username are refused. The same rules apply when changing a password. |
| Guessing passwords | 5 wrong passwords in a row lock that account for 15 minutes. Usernames that don't exist are locked the same way, so the lock-out can't reveal which usernames are real. A wrong "current password" on the change-password form counts too. |
| Wrong login message | The same for a wrong username and a wrong password. |
| Login sessions | A 32-byte random token, valid for 12 hours. The database keeps only its SHA-256 hash, so a copy of the database can't be used to log in. Logging out deletes it at once. Changing the password logs out every other session of that account. |
| Roles | A token belongs to one role. A patient token can't open doctor or receptionist endpoints, and the other way round. |

Code: [backend/services/auth.py](backend/services/auth.py).

## Who can see what

- **Patients** see only their own data. Asking for another patient's appointment or file gives the same "not
  found" answer as an id that doesn't exist, so ids can't be probed.
- **Doctors** see a patient's diary and reports only for an appointment with them, only if the patient agreed when
  booking, and only for the time window the patient picked. The window counts back from the visit date, so a
  past visit shows what was shared then, not anything added later. Reports must also be marked "shared" by the
  patient.
- **Receptionists** see only their own doctor's appointments. They have to type their doctor's id at login, and a
  wrong id counts as a wrong password.
- **Doctor and receptionist accounts** can't be created through the app. The clinic creates them with scripts on
  the server.

### The patient can see every look at their data

Each time a doctor opens a visit with shared data or a shared file, a receptionist opens or adds to an appointment,
or someone opens an emailed summary link, it is recorded with who, what and when. The patient sees the list under
**My appointments → Sharing settings → Who has looked at my data**. Repeat views of the same thing by the same
person within 10 minutes count once.

Code: [backend/services/access_log.py](backend/services/access_log.py).

## Files (reports and prescriptions)

- The real file type is checked from the file's first bytes, not from its name. Only PDF, JPG, PNG and WEBP are
  accepted, up to 10 MB.
- Files are saved under random names, with nothing about the patient in the name.
- Files are never public. The API hands a file only to the patient who owns it, or to a doctor it is shared with
  as described above.
- Deployed, files are kept in the Postgres database (Neon encrypts its storage). Locally, they are kept in
  `backend/data/uploads/`.

## Sharing a summary

- **Email:** the email contains a link to the PDF, not the PDF itself, so health data doesn't sit in mailboxes for
  ever. The link works for 7 days. Only a hash of the link's secret is stored, and each opening appears in the
  patient's access list.
- **Limits:** a patient can email at most 5 summaries a day, so the clinic's mail account can't be used to spam
  people.
- **WhatsApp and PDF download:** the patient sends these from their own device.

## The server

- **HTTPS only when deployed:** Render and Streamlit Cloud serve over HTTPS, and the frontend refuses to talk to a
  non-HTTPS API unless it's running on the same machine.
- **Security headers on every answer:**
  - `nosniff` stops browsers guessing a file's type.
  - `DENY` framing stops other sites showing our pages inside theirs.
  - `no-referrer` keeps our addresses out of other sites' logs.
  - `no-store` stops browsers and proxies caching health data.
  - HSTS keeps browsers on HTTPS.
- **Size limit:** requests over 11 MB are refused, including ones that don't say their size up front. See
  [backend/guard.py](backend/guard.py).
- **API documentation page:** `/docs` lists every endpoint. It is on locally and off on the server unless
  `SHOW_API_DOCS=true`.
- **Database queries:** every query passes values as parameters. Table and column names in SQL only ever come from
  fixed lists in the code, never from a request.
- **Secrets:** the database URL and the SMTP password live only in the Render and Streamlit settings pages, or in a
  local `.env` file, which git ignores. None are in the repository.
- **Patient data stays on the server:** diary entries and questions are read by rules and a search index that run
  on the server. No patient data goes to an outside AI service.

## Demo data

`SEED_DEMO=true` fills an empty database with fake patients and doctors whose passwords are in the README. That is
fine for a demo and wrong for real patients. Before real use, set `SEED_DEMO=false`, start from an empty database,
and create doctor accounts with the scripts.

`scripts/remove_patient.py <username>` deletes a patient and everything about them: diary, visits, files, logins,
access list and emailed links. Use it when a patient asks for their account to be deleted.

## Known gaps

We know about these, and they're the next things to fix:

1. **No email verification or password reset.** Anyone can create a patient account, and a forgotten password
   can't be recovered. Planned: a one-time code by email, sent over a free SMTP service.
2. **Doctor access doesn't end after the visit.** A doctor can keep opening a past visit's shared data. Planned:
   sharing closes once the visit is finished, the doctor keeps a frozen copy of that visit's summary, and the
   patient gets a "Stop sharing" button.
3. **Doctors aren't checked against the medical register.** Today only the clinic can create doctor accounts.
   When doctors can sign up themselves, they will need a National Medical Commission registration number and an
   admin's approval.
4. **No two-step login.**
5. **The lock-out can be misused.** Someone who knows a username can keep that account locked by repeatedly
   typing wrong passwords. This is the usual trade-off of locking per account. IP-based limits don't help here,
   because every request reaches the API from the Streamlit server.
