# DataGuard

Intelligent Data Quality & Anomaly Monitoring Platform.

See [PRD.md](PRD.md) for product requirements and [PROGRESS.md](PROGRESS.md) for current phase status.

## Current Status
**Phase 1 — Foundation & Authentication**
- Backend: Flask app factory, SQLAlchemy + Alembic migrations, JWT auth with refresh & server-side token revocation, profile management, password reset token workflow, standardized JSON responses and error handling.
- Frontend: React + TypeScript + Vite + Tailwind CSS app shell, Login/Register/Forgot-Password flows, protected routes, live Profile & Password Settings page.

## Local Setup

### 1. Environment
Copy `.env.example` to `backend/.env` and update secrets and `DATABASE_URL` (PostgreSQL 18 locally or via `docker compose up -d postgres redis`).

### 2. Backend
```powershell
cd backend
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
flask --app run.py db upgrade
python run.py
```

### 3. Frontend
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

### 4. Tests
```powershell
# Backend
cd backend
.\.venv\Scripts\pytest.exe

# Frontend
cd frontend
npm.cmd test
```
