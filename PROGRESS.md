# DataGuard — Progress Log

## Status Summary
- **Current Phase:** Phase 6 complete — awaiting approval for Phase 7
- **Last Completed Step:** Phase 6 (Statistical anomaly detection: IQR & Z-Score, `anomaly_results` model/migration, evidence-based explanations, Anomalies API & Recharts UI)
- **Live Dev Servers:** Backend `http://127.0.0.1:5000` (SQLite dev DB migrated to `3518db78bc3c`), Frontend `http://localhost:5173`

## Phase Checklist
- [x] Phase 1: Foundation, project setup, DB config, auth & user isolation (`a6aa29d`)
- [x] Phase 2: Dataset management & file storage (`e44cd55`)
- [x] Phase 3: Automated data profiling (`6badba5`)
- [x] Phase 4: Data quality scoring (`911aead`)
- [x] Phase 5: Rule-based validation engine + JWT auto-refresh fix (`63478b1`)
- [x] Phase 6: Statistical anomaly detection (IQR, Z-Score)
- [ ] Phase 7: Dashboard & issue investigation
- [ ] Phase 8: Isolation Forest ML anomaly detection
- [ ] Phase 9: Schema change detection & drift monitoring (PSI, KS, Chi-Square, JS)
- [ ] Phase 10: Dataset versioning & assessment comparison
- [ ] Phase 11: Anomaly feedback & intelligent investigation support
- [ ] Phase 12: Reports, alerts, polish, E2E tests & deployment

## Technical Decisions
- Statistical engine (`backend/app/engine/anomalies.py`) skips columns with `< 10` finite numeric values, `IQR == 0`, or `std == 0` with explicit skip reasons instead of dividing by zero or producing false positives.
- Every anomaly stores `is_rule_violation = False`, `row_ref` (1-based), `detected_value`, `method`, `params`, `score`, `severity`, deterministic evidence-based `explanation`, and `evidence_json`.
- Re-running a method replaces prior detections for that `(dataset_id, version_id, method)` so tuned thresholds never duplicate stale rows.
- Caps stored detections at top 200 per column/method and reports truncation explicitly.

## Test Results (Phase 6)
- Backend (`pytest`): **39 passed**, 0 warnings.
- Migrations (`flask db upgrade`): **passed** (`0907b7812b89` → `3518db78bc3c`), applied to live local dev DB.
- Frontend (`vitest run`): **12 passed** (6 test files).
- Frontend build (`tsc -b && vite build`): **passed** cleanly (`6.05s`).

## Known Issues / Next Prerequisites
- Local Git repo has no `origin` remote yet; provide a GitHub URL whenever ready to push remotely.
- Verify `scikit-learn` / `scipy` Python 3.14 wheel availability ahead of Phases 8–9.
- Vite bundle chunking advisory (>500 KB due to Recharts) queued for Phase 12.
