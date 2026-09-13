# MediLink AI

A portable health-record platform: patients own a single EHR ID that follows them across hospitals, hospital staff can pull a patient's full history and add new visits, and admins provision hospitals onto the network.

This project is a **monolith**, by design — one FastAPI backend, one React frontend. No microservices, no message bus, no per-domain databases.

## Architecture

```
medilink/
├── backend/    FastAPI app (single process), SQLite by default
└── frontend/   React (Vite) SPA, Tailwind CSS
```

- **Backend**: one FastAPI app with routers for `auth`, `patients`, `hospital`, `admin`, all sharing one SQLAlchemy `Base`/session and one SQLite (or Postgres, via `DATABASE_URL`) database. Auth is a local JWT (HS256) issued at login — no external identity provider.
- **Frontend**: a single Vite + React app with three portals (Patient / Hospital / Admin), each with its own login route, calling the backend's REST API directly.

## Roles

| Role | Capabilities |
|------|--------------|
| **Patient** | Register (auto-generates an `EHR-YYYY-XXXXXX` ID), log in, view medical overview/timeline/reports, upload reports |
| **Hospital** | Log in with credentials issued by an admin, look up any patient by EHR ID, view their full cross-hospital history, record a new visit |
| **Admin** | Log in, view system-wide stats, provision new hospitals (auto-generates hospital code + staff login), view report/analytics summaries |

## Running locally

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

The first startup creates the SQLite database and seeds an admin account from `.env` (`ADMIN_EMAIL` / `ADMIN_PASSWORD`, default `admin@medilink.com` / `admin123`).

API docs: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open http://localhost:5173 — starts at the Patient login. Hospital and Admin logins are linked at the bottom of each login page.

## Typical flow

1. **Admin** logs in (`admin@medilink.com` / `admin123`) → Hospital Network tab → provisions a hospital, noting the generated staff email/password.
2. **Patient** registers → gets an EHR ID → logs in → uploads a report.
3. **Hospital** staff logs in with the credentials from step 1 → searches the patient's EHR ID → sees their history → records a new visit.
4. The patient's dashboard timeline updates immediately on next load.

## Notes on scope

- Report "processing" stores the uploaded file and its metadata synchronously — there is no async OCR/LLM extraction pipeline. Adding one (e.g. calling Gemini directly from `backend/app/routers/patients.py` on upload) is a natural next step but is out of scope for this monolith baseline.
- Admin's "System Health" panel (API latency / DB load / storage) is illustrative, since there's no multi-node infra to measure in a single-process app; everything else on the admin dashboard (patient/hospital/report counts, growth analytics) is computed from real data.
