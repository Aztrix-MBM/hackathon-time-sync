# Hackathon Time-Sync

A real-time coordination workspace for hackathon and college project teams (2–5 members).

## Live Demo
- Frontend: https://hackathon-time-sync-web.onrender.com
- Backend health: https://hackathon-time-sync-api.onrender.com/health
- Demo video: (coming soon)

Note: Free tier la backend first request ku 30-50 seconds aagalaam (cold start). Adhu normal.

## Problem
Hackathon and college project teams lose 20–30 minutes across scattered WhatsApp messages trying to figure out when everyone is free, who is working on which task, and how much time is left before the deadline. **Hackathon Time-Sync** brings availability, overlap calculation, live tasks, and the countdown timer into one place to cut coordination time down to 5 minutes.

## Features
- **JWT Authentication:** Signup and login with `bcrypt` password hashing.
- **Team & Invite Codes:** Create a team with a hackathon end time and invite teammates using a short invite code.
- **Availability (IST):** Add, edit, and delete same-day free slots (`end_time > start_time`).
- **Overlap View:** Sweep-line backend calculation highlighting when **all** team members are free (`All Free!`) alongside partial availability counts.
- **Live Task Board:** `Todo / Doing / Done` Kanban board with member assignment and quick-move buttons.
- **Real-Time WebSocket Sync:** Instant (`< 1s`) updates across open browser windows with exponential backoff auto-reconnect (`Live` / `Reconnecting...`).
- **Hackathon Countdown Timer:** Live 1-second IST countdown to `hackathon_end_time`.

## Architecture

```mermaid
flowchart LR
    FE["React + Vite Frontend<br/>(SPA Static Site)"] <-->|"REST API (HTTPS) &<br/>WebSocket (/ws/team/{team_id})"| API["FastAPI Backend<br/>(Uvicorn ASGI)"]
    API <-->|"SQLAlchemy ORM"| DB[("PostgreSQL (prod)<br/>SQLite (dev)")]
```

## Setup

### 1. Local Development

**Backend (FastAPI + SQLite):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```
Swagger API docs: `http://127.0.0.1:8000/docs`

**Frontend (React + Vite):**
```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```
App URL: `http://localhost:5173`

### 2. Cloud Deployment (Render Free Tier)

You can deploy directly using [render.yaml](render.yaml) (Blueprint) or configure manually:

1. **PostgreSQL Database:** Create a free Render PostgreSQL instance and copy its internal connection string.
2. **Backend Web Service:**
   - Root Directory: `backend`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Env Vars: `DATABASE_URL`, `JWT_SECRET` (32+ chars), `CORS_ORIGINS` (your deployed frontend `https://...` URL).
3. **Frontend Static Site:**
   - Root Directory: `frontend`
   - Build Command: `npm install && npm run build`
   - Publish Directory: `dist`
   - Env Vars: `VITE_API_URL=https://<your-backend>.onrender.com`
   - **Important (SPA Fallback Rewrite):** Add a rewrite rule `/*` → `/index.html` so refreshing client-side routes (like `/teams/1` or `/dashboard`) does not return a `404`.

## Known Trade-offs
- **JWT in WebSocket Query Param:** Browsers cannot send custom `Authorization` headers on native `WebSocket` connections, so JWT is passed via `/ws/team/{team_id}?token=JWT`; short-lived tokens are recommended in production.
- **IST Fixed Time Zone:** All availability dates/times and `hackathon_end_time` countdown calculations use **IST (`+05:30`)**.
- **Free Tier Cold Start:** Render free-tier services sleep after inactivity (~30–50s cold-start delay on the first request).
- **Teammate Discovery:** Opt-in users ku skills, available hours, and bio ellaarukkum (logged-in users) theriyum. Email share aagaadhu.
- **ntfy Push Alerts:** ntfy topic public, random long string use pannanum. Alerts throttled per window.
- **Manual Test Note:** Server restart → frontend auto-reconnect (`Reconnecting...` → `Live` with exponential backoff `1s` to `30s`).

## License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
