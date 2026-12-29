# DataGuard

**Intelligent Data Quality & Anomaly Monitoring Platform**

DataGuard helps analysts, engineers, and data science teams upload datasets, profile distributions, score quality across 5 dimensions, enforce validation rules, detect statistical & ML anomalies, monitor schema and distribution drift, investigate issues with deterministic evidence, and export PDF/CSV/JSON reports.

See [PRD.md](PRD.md) for product requirements and [PROGRESS.md](PROGRESS.md) for the complete phase log.

## Key Features
- **Authentication & Isolation:** Register, login, refresh, logout (server-side token revocation), password reset tokens, profile management, strict per-user data isolation.
- **Dataset Management & Versioning:** CSV/XLSX/JSON upload outside PostgreSQL via `StorageBackend`, inferred schema, paginated preview, version uploads (`v2`, `v3`+), side-by-side comparison.
- **Automated Profiling:** Overview stats, duplicate/missing metrics, memory, type breakdown, numeric histograms, categorical frequencies, datetime timelines.
- **5-Dimension Quality Scoring:** Completeness, Uniqueness, Validity, Consistency, Timeliness (unavailable dimensions excluded — never scored 100), configurable dimension & column weights.
- **Rule-Based Validation:** Not Null, Unique, Min, Max, Range, Regex, Allowed Values, Data Type, Date Format with auto-issue creation & resolution.
- **Anomaly Detection & Feedback:** IQR, Z-Score, Isolation Forest (with full preprocessing & diagnostics), categorical rare-value detection, plus TP/FP/Investigating feedback tracking & false-positive rate.
- **Drift & Schema Monitoring:** Added/removed columns, type changes, nullability shifts, PSI, Kolmogorov-Smirnov, Chi-Square, and Jensen-Shannon Divergence.
- **Dashboard, Investigation & Alerts:** Live KPIs, quality trends, severity charts, issue investigation with deterministic root-cause context & notes, and in-app alerts.
- **Reports:** Downloadable PDF, CSV, and JSON reports with overview, quality, issues, anomalies, drift, and recommendations.

## Sample Datasets (`sample_data/`)
- `sample_numerical_sales.csv` — numerical sales data with injected outlier & rare category.
- `sample_mixed_customers.csv` — mixed types with missing values, duplicate row, casing collisions, invalid email, and outlier age.
- `sample_drifted_sales.csv` — matching schema + added `discount_code` column and shifted distribution for Drift & Versioning demos.

## Local Setup

### 1. Environment
Copy `.env.example` to `backend/.env` and set `SECRET_KEY`, `JWT_SECRET_KEY`, and `DATABASE_URL` (PostgreSQL recommended; defaults to local SQLite dev DB if omitted).

### 2. Backend
```powershell
cd backend
python -m venv .venv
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

Open `http://localhost:5173`.

### 4. Tests & Build
```powershell
# Backend
.\backend\.venv\Scripts\pytest.exe -c backend\pytest.ini -v

# Frontend
npm.cmd test --prefix frontend
npm.cmd run build --prefix frontend
```

## Docker
- Infrastructure (`postgres`, `redis`): `docker compose up -d`
- Container builds included at `backend/Dockerfile` and `frontend/Dockerfile`.

## Core API Groups
`/api/health` · `/api/auth/*` · `/api/datasets/*` · `/api/datasets/{id}/profile` · `/api/datasets/{id}/quality` · `/api/datasets/{id}/rules` · `/api/datasets/{id}/validate` · `/api/datasets/{id}/anomalies` · `/api/anomalies/{id}/feedback` · `/api/drift/compare` · `/api/drift/history` · `/api/datasets/{id}/schema` · `/api/dashboard/summary` · `/api/issues/*` · `/api/reports/{id}` · `/api/notifications/*`
