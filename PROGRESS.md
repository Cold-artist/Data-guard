# DataGuard — Progress Log

## Status Summary
- **Current Phase:** Phase 7 complete (MVP Core Complete!) — awaiting approval for Phase 8
- **Last Completed Step:** Phase 7 (Live cross-dataset monitoring dashboard + Issue Investigation list/detail workflow with status updates, notes, evidence, and deterministic suggested steps)
- **Live Dev Servers:** Backend `http://127.0.0.1:5000` (SQLite dev DB at `3518db78bc3c`), Frontend `http://localhost:5173`
- **GitHub Remote:** `https://github.com/Cold-artist/Data-guard.git` (`origin/main`)

## Phase Checklist
- [x] Phase 1: Foundation, project setup, DB config, auth & user isolation (`a6aa29d`)
- [x] Phase 2: Dataset management & file storage (`e44cd55`)
- [x] Phase 3: Automated data profiling (`6badba5`)
- [x] Phase 4: Data quality scoring (`911aead`)
- [x] Phase 5: Rule-based validation engine + JWT auto-refresh fix (`63478b1`)
- [x] Phase 6: Statistical anomaly detection (IQR, Z-Score) (`1d404a1`)
- [x] Phase 7: Dashboard & issue investigation
- [ ] Phase 8: Isolation Forest ML anomaly detection
- [ ] Phase 9: Schema change detection & drift monitoring (PSI, KS, Chi-Square, JS)
- [ ] Phase 10: Dataset versioning & assessment comparison
- [ ] Phase 11: Anomaly feedback & intelligent investigation support
- [ ] Phase 12: Reports, alerts, polish, E2E tests & deployment

## Technical Decisions
- Dashboard (`/api/dashboard/summary`) aggregates strictly from live DB tables scoped to `current_user.id` with optional `dataset_id` and `days` filters; returns `average_quality_score: null` when no assessments exist (no fabricated numbers).
- Issue Investigation (`/api/issues/*`) supports pagination, search, filtering by dataset/severity/status/category, status updates (`Open`, `Investigating`, `Resolved`, `Ignored`), investigation notes, sample values, evidence JSON, and deterministic `suggested_steps` derived from `rule_type`/`evidence`.
- No new schema migrations required for Phase 7.

## Test Results (Phase 7)
- Backend (`pytest`): **40 passed**, 0 warnings.
- Frontend (`vitest run`): **14 passed** (7 test files).
- Frontend build (`tsc -b && vite build`): **passed** cleanly (`7.98s`).

## Known Issues / Next Prerequisites
- Verify `scikit-learn` / `scipy` Python 3.14 wheel availability ahead of Phases 8–9.
- Vite bundle chunking advisory (>500 KB due to Recharts) queued for Phase 12.
