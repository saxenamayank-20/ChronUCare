# ChronUCare

I built ChronUCare for people living with Crohn's disease and ulcerative colitis. You write how your gut was today in plain English or Hinglish, it turns that into a proper log, warns you when something needs a doctor, helps you book a nearby doctor, and (only if you agree) the doctor sees your last 30 days before you walk in.

It does not diagnose anything. It only tracks, flags "contact your doctor", and shares.

## Run it

The project uses [uv](https://docs.astral.sh/uv/) for Python, packages and the virtual environment
(`pyproject.toml` + `uv.lock`). Install uv once, then:

```
uv sync                                   # creates .venv with the exact locked versions

uv run python scripts/seed_demo.py        # fake demo data (run again any time to reset)
uv run uvicorn backend.main:app --reload
```

In a second terminal:

```
uv run streamlit run frontend/app.py
```

Backend docs: http://127.0.0.1:8000/docs

## Database

SQLAlchemy Core talks to the database: a local SQLite file when `DATABASE_URL` is empty, Postgres (Neon) when it
is set. The tables are defined in `backend/schema.py` and created or changed only by **Alembic migrations** in
`backend/migrations/versions/` - every change to the tables is a numbered file in git, like a commit for the
database. The API runs any pending migrations when it starts.

```
uv run alembic upgrade head                                          # bring the database up to date
uv run alembic revision --autogenerate -m "add x" --rev-id 0002      # after changing backend/schema.py
uv run alembic check                                                 # does the database match schema.py?
```

Read every generated migration before committing it.

To delete a patient and everything about them (a demo account, or a patient asking for their account to be
deleted): `uv run python scripts/remove_patient.py <username>` shows what would go, add `--yes` to delete.
It works on whatever `DATABASE_URL` points at.

## Checks

```
uv run ruff check          # lint
uv run ruff format         # format the code
uv run mypy                # type checks
uv run pytest              # tests (API tests use a throw-away SQLite database and uploads folder)
```

To run the API tests on Postgres as well (the database is wiped, never use a real one):

```
docker run -d --rm --name chronucare-test-pg -e POSTGRES_PASSWORD=test -p 127.0.0.1:5433:5432 postgres:17
TEST_DATABASE_URL=postgresql://postgres:test@127.0.0.1:5433/postgres uv run pytest
docker stop chronucare-test-pg
```

Add a package with `uv add <name>` (or `uv add --dev <name>` for tools), never `pip install`. After changing
packages, refresh `requirements.txt` for hosts that read it:
`uv export --no-hashes --no-dev --no-header -o requirements.txt`.

## Logging in

Patients, doctors and receptionists sign in separately, each with their own dashboard:

- Patient login: http://localhost:8501/?role=patient (patients can create an account on this page)
- Doctor login: http://localhost:8501/?role=doctor (accounts are provided by the clinic)
- Receptionist login: http://localhost:8501/?role=receptionist (accounts are provided by the clinic)

The API checks every request's session token: patients only ever see their own data, and a doctor only sees a
patient's diary for an appointment with that doctor where the patient ticked "share". Five wrong passwords lock an
account for 15 minutes, and patients can see every time a doctor or receptionist opened their data. The full list
of protections, and what's still missing, is in [SECURITY.md](SECURITY.md).

Receptionists can view the clinic appointment queue, mark consultations complete, and upload the prescription scan
for that appointment. The scan appears in the patient's Reports & Prescriptions and in the linked doctor's file.
Create a receptionist account from the clinic environment with `python scripts/add_receptionist.py`.

## Patient features

Symptom Diary, My Trends, Find a Doctor, My Appointments, Reports & Prescriptions, Fitness, and a small
"Help" button (bottom-right) that explains how to use the app.

- **Reports & prescriptions** are stored in `backend/data/uploads/<patient id>/` and only served through the
  logged-in API. Their text is read with OCR (RapidOCR, runs offline, installed from `requirements.txt`).
  A doctor only sees a document if the patient marked it "Visible to my doctors" **and** shared their summary
  for an appointment with that doctor.
- **Fitness** suggests gentle exercises based on the last 3 diary days (rough patch / some symptoms / calm).
- **My Trends** shows symptom trends and lab-report trends (values read from uploaded reports or typed in), each
  with plain-language notes underneath. The **Symptom Diary** has a "My history" tab with filters.
- **Sharing with a doctor** is chosen per booking: symptom diary (default last 3 months) and reports &
  prescriptions (default last 6 months). Patients can change their defaults in My Appointments. The doctor sees
  only that window. Nothing is deleted automatically.
- **My Medicines:** medicines are read from an uploaded prescription (the patient checks each one before adding)
  or added by hand. Daily checklist to tick off each dose, reminders inside the app, and a calendar file
  (`.ics`) that makes the phone remind the patient every day even when the app is closed.
- **Find a Doctor** books up to a month ahead on its own screen, with a reason for the visit. **My Appointments**
  shows upcoming visits and the last 6 months of past ones with their reasons.
- **Languages:** English and Hindi for every patient page (picker at the top). Text lives in `frontend/i18n.py`
  and `frontend/i18n_pages.py`; the first file also has Marathi, Bengali, Tamil and Telugu for the diary, ready to
  switch on.

## The research papers

The "Ask ChronUCare" page answers only from the papers in `backend/data/kb/`. A ready index is already in `backend/data/index/`, so it works straight away. If you add or remove papers, rebuild it (takes a few minutes):

```
python scripts/build_index.py
```

The build skips the old app's own notes and one pirated copy, so only published papers and guidelines are used.

## Deploying

API on Render, frontend on Streamlit Community Cloud, Postgres on Neon (uploaded files are kept in the database
there), all on free plans with no card. The steps are in [DEPLOY.md](DEPLOY.md). Locally none of that is needed: with no settings the app
uses a SQLite file and keeps uploads in `backend/data/uploads/`.

## What's demo-only

The included seed data is fake and intended only for local demos. WhatsApp sharing uses a click-to-chat link, not the WhatsApp Business API. Email only sends for real if you fill in `.env` (copy `.env.example`), otherwise it opens your mail app.
