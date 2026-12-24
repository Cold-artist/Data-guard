# DataGuard — Progress Log

## Status Summary
- **Current Phase:** Phase 1 complete — awaiting approval for Phase 2
- **Last Completed Step:** Phase 1 (Foundation, setup, DB config, migrations, JWT auth & user isolation, React auth shell)

## Phase Checklist
- [x] Phase 1: Foundation, project setup, DB config, auth & user isolation
- [ ] Phase 2: Dataset management & file storage (CSV, XLSX, JSON)
- [ ] Phase 3: Automated data profiling
- [ ] Phase 4: Data quality scoring (5 dimensions, configurable weights)
- [ ] Phase 5: Rule-based validation engine
- [ ] Phase 6: Statistical anomaly detection (IQR, Z-Score)
- [ ] Phase 7: Dashboard & issue investigation
- [ ] Phase 8: Isolation Forest ML anomaly detection
- [ ] Phase 9: Schema change detection & drift monitoring (PSI, KS, Chi-Square, JS)
- [ ] Phase 10: Dataset versioning & assessment comparison
- [ ] Phase 11: Anomaly feedback & intelligent investigation support
- [ ] Phase 12: Reports, alerts, polish, E2E tests & deployment

## Technical Decisions
- Canonical requirements: `PRD.md` (v1.2).
- Quality dimensions: 5 PRD dimensions (unavailable dimensions excluded, never scored 100).
- Rule templates deferred to Phase 3 (post-MVP) unless requested.
- Password hashing: `werkzeug.security` (built-in `scrypt`/`pbkdf2`).
- JWT auth: `Flask-JWT-Extended` with access + refresh tokens and server-side revocation (`token_blocklist`).
- Password reset: hashed expiring tokens (`password_reset_tokens`) with non-enumerating API response; reports `email_delivery: "not_configured"` when SMTP is absent.
- Environment compatibility: All Phase 1 packages installed cleanly on Python 3.14.0 (`psycopg-binary 3.3.11`, `SQLAlchemy 2.1.10`, `Flask 3.1.3`, `marshmallow 4.4.0`). Frontend uses React 18 + Vite 6 + Tailwind CSS 3 + separate `vitest.config.ts`.

## Test Results (Phase 1)
- Backend (`pytest -c backend/pytest.ini -v`): **13 passed**, 0 warnings.
- Migrations (`flask db init / migrate / upgrade`): **passed** (initial revision `0a82dcc82476` generated & verified against temp SQLite DB).
- Frontend (`vitest run`): **5 passed** (2 React Router v7 future-flag warnings only).
- Frontend build (`tsc -b && vite build`): **passed** cleanly (`dist/` built in 3.36s).

## Known Issues / Next Prerequisites
- PostgreSQL 18 is installed locally (`C:\Program Files\PostgreSQL\18`), but no `.env` / live PostgreSQL database has been connected and migrated yet.
- Verify Python 3.14 wheels for data/ML libraries (`pandas`, `numpy`, `scipy`, `scikit-learn`, `openpyxl`, `pandera`, `evidently`) when starting Phases 2–3.
- `npm audit` reported 10 upstream transitive vulnerabilities (mostly dev dependencies from Vitest/jsdom); worth reviewing before production deployment in Phase 12.
