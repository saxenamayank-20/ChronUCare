# Deploying ChronUCare

| Part | Where | Free plan notes |
|---|---|---|
| Database (Postgres) | [Neon](https://neon.tech) | pauses after 5 idle minutes and wakes on the next query (the API reconnects by itself) |
| Uploaded reports and prescriptions | [Cloudflare R2](https://developers.cloudflare.com/r2/) | 10 GB free; Cloudflare asks for a card to turn R2 on |
| API (FastAPI) | [Render](https://render.com) | sleeps after 15 idle minutes; the first visit afterwards waits up to a minute (the app shows "Waking up the server...") |
| Frontend (Streamlit) | [Streamlit Community Cloud](https://share.streamlit.io) | |

Keep the API and the database in the same region: every page makes several calls from the API to the database.
This guide uses **Oregon (US West)** for both, because Streamlit Community Cloud runs in the US.

**Secrets (database link, R2 keys) only ever go into the Render and Streamlit settings pages.** They never go in
git, chat or screenshots. If one leaks, make a new one at its source (Neon / Cloudflare) and delete the old one.

## 1. Neon: the database

1. Sign up, then **Create project**. Postgres 17, region **AWS US West 2 (Oregon)**.
2. On the project dashboard click **Connect**. Turn **Connection pooling off** (the API keeps its own small pool,
   and migrations need a direct connection) and copy the connection string. It looks like
   `postgresql://user:password@ep-....us-west-2.aws.neon.tech/neondb?sslmode=require`.
3. Keep it for step 3. You don't need to create any tables: the API runs the Alembic migrations when it starts.

## 2. Cloudflare R2: uploaded files

Render's disk is wiped on every deploy and restart, so uploaded reports have to live somewhere else.

1. In the Cloudflare dashboard open **R2 Object Storage** and turn it on.
2. **Create bucket**: name `chronucare-uploads`, location hint **Western North America**.
   Leave **Public access off**: files are only ever handed out through the logged-in API.
3. Back on the R2 overview page, copy the **Account ID**.
4. **Manage API tokens**, then **Create API token**: permission **Object Read & Write**, applied to the
   `chronucare-uploads` bucket **only**. Copy the **Access Key ID** and **Secret Access Key** (the secret is shown once).

## 3. Render: the API

1. Push the code to GitHub first (`git push -u origin main`).
2. In Render choose **New**, then **Blueprint**, and pick the `ChronUCare` repository. Render reads `render.yaml`.
3. It asks for the secret values:

   | Setting | Value |
   |---|---|
   | `DATABASE_URL` | the Neon connection string from step 1 |
   | `R2_ACCOUNT_ID` | Account ID from step 2 |
   | `R2_ACCESS_KEY_ID` | Access Key ID from step 2 |
   | `R2_SECRET_ACCESS_KEY` | Secret Access Key from step 2 |
   | `R2_BUCKET` | `chronucare-uploads` |

4. **Apply**. The first build takes a few minutes. When it's live, open
   `https://<your-service>.onrender.com/health`. It should show `{"ok":true,"guides_loaded":true}`.

`SEED_DEMO` is `true` in `render.yaml`, so the empty database gets the demo patients and doctors (passwords
`patient123` / `doctor123`, listed in the README). That is right for a demo, and wrong for real patients:
before real people use it, set `SEED_DEMO` to `false` in Render, then start with a fresh database.

## 4. Streamlit Community Cloud: the frontend

1. On [share.streamlit.io](https://share.streamlit.io) choose **Create app**, then deploy from GitHub.
2. Repository `ChronUCare`, branch `main`, main file path `frontend/app.py`.
3. **Advanced settings**: Python **3.12**, and under **Secrets**:

   ```toml
   API_URL = "https://<your-service>.onrender.com"
   ```

   It must start with `https://`: the app refuses to send passwords or health data anywhere else.
4. **Deploy**. Streamlit installs `frontend/requirements.txt` (only what the frontend needs).

## 5. Check it works

1. Open the Streamlit app and log in as a demo patient.
2. Upload a report in **Reports & Prescriptions** and open it.
3. In Render, **Manual Deploy**, then **Deploy latest commit**. When it's back up, open the same report again.
   It should still be there, which shows files go to R2 and not to Render's disk.

## Changing things later

- **Code:** push to `main`. Render redeploys the API by itself, and Streamlit Cloud picks up frontend changes.
- **Tables:** change `backend/schema.py`, generate a migration (see README, Database). The API applies it on
  its next start.
- **Packages:** `uv add ...`, then refresh `requirements.txt` (see README, Checks). If a frontend package
  changes, update `frontend/requirements.txt` too.

## Troubleshooting

| What you see | Why / what to do |
|---|---|
| Render build fails on the Python version | set `PYTHON_VERSION` in `render.yaml` to a 3.12 release Render lists |
| API won't start: "R2 storage is partly set up" | one of the four `R2_*` values is empty in Render |
| App says "The server isn't answering" | the API is still starting or crashed: check the Render logs |
| Render restarts during an upload, "out of memory" | the free plan has 512 MB and reading text from a large photo needs a lot of it: try a smaller file |
