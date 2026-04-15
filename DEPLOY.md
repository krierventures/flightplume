# FlightPlume v2 — Hosted with Login

## Architecture

```
┌─────────────────────────────────────────────────┐
│  Browser (any user, anywhere)                   │
│  → Login → Save configs → View results          │
└────────────────────┬────────────────────────────┘
                     │ HTTPS
┌────────────────────▼────────────────────────────┐
│  Render — Flask API + SQLite                    │
│  Handles: auth, config storage, result storage  │
└─────────────────────────────────────────────────┘
                     ▲ uploads result JSON
┌────────────────────┴────────────────────────────┐
│  Local Machine (you or Hannah)                  │
│  runner.py — reads local zip files, runs        │
│  analysis, uploads result to Render             │
└─────────────────────────────────────────────────┘
```

---

## Part 1: Deploy the Backend to Render

### 1. Push to GitHub

```bash
cd ~/Desktop/flightplume2
git init
git add .
git commit -m "initial"
# Create a new repo at github.com/krierventures/flightplume
git remote add origin https://github.com/krierventures/flightplume.git
git push -u origin main
```

### 2. Create Render Web Service

1. Go to https://render.com and sign in
2. Click **New → Web Service**
3. Connect your GitHub repo (`krierventures/flightplume`)
4. Configure:
   - **Name**: `flightplume-api`
   - **Root Directory**: `backend`
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2`
5. Under **Environment Variables**, add:
   - `JWT_SECRET` → click "Generate" for a random value
   - `DB_PATH` → `/opt/render/project/src/flightplume.db`
6. Click **Create Web Service**

Render will give you a URL like: `https://flightplume-api.onrender.com`

### 3. Deploy the Frontend to Render (Static Site)

1. Click **New → Static Site**
2. Connect the same GitHub repo
3. Configure:
   - **Name**: `flightplume`
   - **Root Directory**: `frontend`
   - **Build Command**: `npm install && npm run build`
   - **Publish Directory**: `dist`
4. Under **Environment Variables**, add:
   - `VITE_API_URL` → `https://flightplume-api.onrender.com`
5. Click **Create Static Site**

Your app will be live at something like: `https://flightplume.onrender.com`

---

## Part 2: Set Up the Local Runner

The runner is what actually processes your flight data. It runs on your Mac (or Hannah's).

### One-time setup

```bash
cd ~/Desktop/flightplume2/local_runner
pip3 install -r requirements.txt
```

### Running an analysis

```bash
cd ~/Desktop/flightplume2/local_runner
python3 runner.py
```

First run will ask for:
- Your app URL (e.g. `https://flightplume-api.onrender.com`)
- Your email and password

These are saved to `runner_config.json` — you won't be asked again.

Then it will:
1. Show your saved configs
2. Ask which one to run
3. Ask for your local data directory path
4. Run the full analysis on your machine
5. Upload results to the web app automatically

---

## Part 3: Sharing with Hannah

1. Send Hannah the `local_runner/` folder (zip it, email it, AirDrop, etc.)
2. She runs the same setup: `pip3 install -r requirements.txt`
3. You create an account for her in the web app (she registers herself at your app URL)
4. She runs `python3 runner.py`, enters the app URL and her credentials
5. Her results appear in her account on the web app

Each user only sees their own configs and results.

---

## Notes

- **Render free tier**: The API will "spin down" after inactivity and take ~30 seconds to wake up on first request. Upgrade to $7/mo to keep it always on.
- **SQLite**: Fine for a small number of users. If you scale up, migrate to PostgreSQL (Render offers managed Postgres).
- **Data privacy**: Flight data never leaves the local machine — only the result JSON (stats + base64 map images) is uploaded.
