# DataGuard — Progress Log

## Status Summary
- **Current Phase:** Phase 5 complete — awaiting approval for Phase 6
- **Last Completed Step:** Fixed JWT auto-refresh bug in `datasets.ts` + completed Phase 5 (Rule-based validation engine, `validation_rules` & `quality_issues` models/migrations, validation API, Validation Rules tab in Quality UI)
- **Live Dev Servers:** Backend `http://127.0.0.1:5000` (SQLite dev DB migrated to `0907b7812b89`), Frontend `http://localhost:5173`

## Phase Checklist
- [x] Phase 1: Foundation, project setup, DB config, auth & user isolation (`a6aa29d`)
- [x] Phase 2: Dataset management & file storage (`e44cd55`)
- [x] Phase 3: Automated data profiling (`6badba5`)
- [x] Phase 4: Data quality scoring (`911aead`)
- [x] Phase 5: Rule-based validation engine (+ JWT auto-refresh bugfix)
- [ ] Phase 6: Statistical anomaly detection (IQR, Z-Score)
- [ ] Phase 7: Dashboard & issue investigation
- [ ] Phase 8: Isolation Forest ML anomaly detection
- [ ] Phase 9: Schema change detection & drift monitoring (PSI, KS, Chi-Square, JS)
- [ ] Phase 10: Dataset versioning & assessment comparison
- [ ] Phase 11: Anomaly feedback & intelligent investigation support
- [ ] Phase 12: Reports, alerts, polish, E2E tests & deployment

## Technical Decisions
- **Bugfix:** `datasetsApi.list()` and `datasetsApi.download()` previously used raw `fetch()` and skipped the 401 refresh flow in `client.ts`, causing `"Token has expired."` after 15 minutes. Added `apiRequestEnvelope()` and `apiDownloadBlob()` + `onSessionExpired` callback in `AuthContext` so every endpoint auto-refreshes transparently (and logs out cleanly if refresh fails).
- **Validation engine (`backend/app/engine/validator.py`):** Supports all 8 PRD rule types (`not_null`, `unique`, `min`, `max`, `range`, `regex`, `allowed_values`, `data_type`, `date_format`), records sample offending values + 1-based row references, handles missing columns cleanly, and auto-resolves previously Open rule issues when re-validation passes.
- `quality_issues` schema is already ready for Phase 7 Issue Investigation (status `Open`/`Investigating`/`Resolved`/`Ignored`, severity, evidence JSONB, notes).

## Test Results (Phase 5)
- Backend (`pytest`): **36 passed**, 0 warnings.
- Migrations (`flask db upgrade`): **passed** (`b75943c42e11` → `0907b7812b89`), applied to live local dev DB.
- Frontend (`vitest run`): **11 passed** (5 test files, incl. expired-JWT refresh test).
- Frontend build (`tsc -b && vite build`): **passed** cleanly (`6.80s`).

## Known Issues / Next Prerequisites
- Local Git repo has no `origin` remote yet; provide a GitHub URL whenever ready to push remotely.
- Vite bundle chunking advisory (>500 KB due to Recharts) queued for Phase 12.
