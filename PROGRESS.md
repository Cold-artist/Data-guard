# DataGuard — Progress Log

## Status Summary
- **Current Phase:** Phase 2 complete — awaiting approval for Phase 3
- **Last Completed Step:** Phase 2 (Dataset management, CSV/XLSX/JSON parsing & validation, external `StorageBackend`, dataset preview/download/soft-delete, React Datasets UI)

## Phase Checklist
- [x] Phase 1: Foundation, project setup, DB config, auth & user isolation (`a6aa29d`)
- [x] Phase 2: Dataset management & file storage (CSV, XLSX, JSON)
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
- Raw file storage: `LocalStorageBackend` behind abstract `StorageBackend` using UUID keys under `STORAGE_LOCAL_PATH` with strict path-traversal checks. Raw files never stored in PostgreSQL.
- Soft-delete policy: `DELETE /api/datasets/{id}` marks `deleted_at` and hides from user queries while preserving version metadata/files for future recovery/purge.
- Data parsing: `pandas 3.1.2` + `numpy 2.5.5` + `openpyxl 3.1.5` (native cp314-win_amd64 wheels available). CSV tries `utf-8-sig`/`utf-8`/`latin-1`; JSON supports records and JSONL; empty/header-only/corrupt files rejected cleanly.
- JSON safety: `app/utils/json_utils.py` sanitizes `NaN`, `Infinity`, `NaT`, `Decimal`, numpy scalars, and datetimes.
- Git repo initialized directly inside `Data Guard/` (previously only parent user home had an unrelated `.git`).

## Test Results (Phase 2)
- Backend (`pytest -c backend/pytest.ini -v`): **22 passed**, 0 warnings.
- Migrations (`flask db upgrade` from empty DB): **passed** (`0a82dcc82476` → `ffc68fd39d9a`).
- Frontend (`vitest run`): **7 passed**.
- Frontend build (`tsc -b && vite build`): **passed** cleanly (`6.51s`).

## Known Issues / Next Prerequisites
- Local Git repo has **no remote (`origin`)** yet; provide a GitHub repository URL to push checkpoints remotely.
- Local PostgreSQL 18 is installed (`C:\Program Files\PostgreSQL\18`), not yet wired into `backend/.env`.
- Check Python 3.14 wheel availability for `scipy`, `scikit-learn`, `pandera`, `evidently` ahead of Phases 6/8/9.
