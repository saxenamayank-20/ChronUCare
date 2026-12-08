# Deploying ChronUCare (free plans, no card)

| Part | Where | Free plan notes |
| --- | --- | --- |
| Database (Postgres), including uploaded reports and prescriptions | [Neon](https://neon.tech) | 0.5 GB; pauses after 5 idle minutes and wakes on the next query (the API reconnects by itself) |
| API (FastAPI) | [Render](https://render.com) | sleeps after 15 idle minutes; the first visit afterwards waits up to a minute (the app shows "Waking up the server...") |
| Frontend (Streamlit) | [Streamlit Community Cloud](https://share.streamlit.io) | |

None of these asks for a card. Sign in to Render and Streamlit with your GitHub account.

**The Neon connection link is a password.** It goes only into Render's Environment page (and your own `.env`,
which git ignores). It never goes in git, chat or screenshots. If it leaks: Neon, then Roles, then reset the password.

## 1. Push the code to GitHub

```bash
git push -u origin main
```

## 2. Neon: the database

1. **Create project**, Postgres 17. Pick a region and remember it, because Render must use the closest one:

   | Neon region | Render region |
   | --- | --- |
   | AWS US West 2 (Oregon) | Oregon (US West) |
   | AWS US East 1 / US East 2 | Virginia / Ohio (US East) |
   | AWS Europe Central 1 (Frankfurt) | Frankfurt |
   | AWS Asia Pacific 1 (Singapore) | Singapore |

2. Click **Connect**, turn **Connection pooling off**, and copy the connection string. It looks like
   `postgresql://user:password@ep-....neon.tech/neondb?sslmode=require`.

You don't need to create tables: the API sets them up when it starts.

## 3. Render: the API

1. In the dashboard click **+ New**, then **Web Service**. Choose **Git Provider**, connect GitHub, and pick
   the `ChronUCare` repository.
2. Fill in the form:

   | Field | Value |
   | --- | --- |
   | Name | `chronucare-api` (this becomes the web address) |
   | Language | Python 3 |
   | Branch | `main` |
   | Region | the one matching Neon (table above) |
   | Root Directory | leave empty |
   | Build Command | `pip install uv && uv sync --frozen --no-dev` |
   | Start Command | `.venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port $PORT` |
   | Instance Type | **Free** |

3. Under **Environment Variables** add:

   | Key | Value |
   | --- | --- |
   | `DATABASE_URL` | the Neon connection string from step 2 |
   | `SEED_DEMO` | `true` |
   | `PYTHON_VERSION` | `3.12.12` |
   | `UV_PYTHON_DOWNLOADS` | `never` |

4. Under **Advanced**, set **Health Check Path** to `/health`.
5. Click **Deploy Web Service**. The first build takes about 5 minutes. When the log says **Your service is
   live**, open `https://chronucare-api.onrender.com/health` (use your own name if it's different). It should show
   `{"ok":true,"guides_loaded":true}`.

`SEED_DEMO=true` fills the empty database with the demo patients and doctors (passwords `patient123` /
`doctor123`, listed in the README). That is right for a demo, and wrong for real patients: before real people use
it, set `SEED_DEMO` to `false` and start with a fresh database.

Two optional settings you normally don't need: `SHOW_API_DOCS=true` turns the `/docs` endpoint list back on (it's
off on the server on purpose), and `PUBLIC_API_URL` overrides the address used in emailed summary links (Render
fills it in itself). What's protected and how is in [SECURITY.md](SECURITY.md).

## 4. Streamlit Community Cloud: the frontend

1. On [share.streamlit.io](https://share.streamlit.io) click **Create app**, then deploy a public app from GitHub.
2. Repository `saxenamayank-20/ChronUCare`, branch `main`, main file path `frontend/app.py`. Pick any free
   app address you like.
3. Open **Advanced settings**: Python version **3.12**. In **Secrets**, paste (with your Render address):

   ```toml
   API_URL = "https://chronucare-api.onrender.com"
   ```

   It must start with `https://`: the app refuses to send passwords or health data anywhere else.
4. Click **Deploy**. Streamlit installs `frontend/requirements.txt` (only the frontend's few packages).

## 5. Check it works

1. Open the Streamlit app and log in as a demo patient.
2. Upload a report in **Reports & Prescriptions** and open it.
3. In Render, click **Manual Deploy**, then **Deploy latest commit**. When it's back up, open the same report
   again. It is still there because files are kept in the database, not on Render's disk (which is wiped).

## Changing things later

- **Code:** push to `main`. Render redeploys the API by itself, and Streamlit Cloud picks up frontend changes.
- **Tables:** change `backend/schema.py`, generate a migration (see README, Database). The API applies it on
  its next start.
- **Packages:** `uv add ...`, then refresh `requirements.txt` (see README, Checks). If a frontend package
  changes, update `frontend/requirements.txt` too.

## Troubleshooting

| What you see | Why / what to do |
| --- | --- |
| Render build fails on the Python version | set `PYTHON_VERSION` to a 3.12 release Render's error lists |
| App says "The server isn't answering" | the API is still starting or crashed: check Render, then **Logs** |
| App says "API_URL must start with https://" | fix the address in the Streamlit app's **Settings**, then **Secrets** |
| Render restarts during an upload, "out of memory" | the free plan has 512 MB and reading text from a large photo needs a lot of it: try a smaller file |

## Later, if files outgrow Neon's 0.5 GB

Uploads can move to an S3-style bucket (e.g. Cloudflare R2) by setting `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`,
`R2_SECRET_ACCESS_KEY` and `R2_BUCKET` on Render: see `backend/services/storage.py`. Not needed for the demo.
