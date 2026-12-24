# DataGuard — Progress Log

## Status Summary
- **Current Phase:** Phase 4 complete — awaiting approval for Phase 5
- **Last Completed Step:** Phase 4 (5-dimension quality scoring engine, configurable dimension & column importance weights, `quality_assessments` history table/migration, Quality API, live Quality UI)
- **Live Dev Servers:** Backend `http://127.0.0.1:5000` (SQLite dev DB migrated to `b75943c42e11`), Frontend `http://localhost:5173`

## Phase Checklist
- [x] Phase 1: Foundation, project setup, DB config, auth & user isolation (`a6aa29d`)
- [x] Phase 2: Dataset management & file storage (`e44cd55`)
- [x] Phase 3: Automated data profiling (`6badba5`)
- [x] Phase 4: Data quality scoring (5 dimensions, configurable weights)
- [ ] Phase 5: Rule-based validation engine
- [ ] Phase 6: Statistical anomaly detection (IQR, Z-Score)
- [ ] Phase 7: Dashboard & issue investigation
- [ ] Phase 8: Isolation Forest ML anomaly detection
- [ ] Phase 9: Schema change detection & drift monitoring (PSI, KS, Chi-Square, JS)
- [ ] Phase 10: Dataset versioning & assessment comparison
- [ ] Phase 11: Anomaly feedback & intelligent investigation support
- [ ] Phase 12: Reports, alerts, polish, E2E tests & deployment

## Technical Decisions
- 5 PRD quality dimensions: Completeness, Uniqueness (row-level duplicates), Validity (baseline finite numeric / parseable datetime / non-blank string checks before Phase 5 rules), Consistency (mixed Python types, extra whitespace, casing collisions), Timeliness (requires datetime column + configurable `max_age_days`; excludes stale & future-dated rows).
- Unavailable dimensions (e.g., Timeliness without a datetime column) are explicitly returned as `available: false, score: null` and excluded from the weighted average — never silently assigned 100.
- Accuracy is explicitly documented as unmeasured because no trusted external reference dataset is provided.
- Overall score bands match PRD: Excellent (90–100), Good (75–89), Needs Attention (60–74), Poor (<60).
- Supports configurable dimension weights (`weights`) and persistent column importance weights (`PATCH /api/datasets/{id}/quality/column-weights`).

## Test Results (Phase 4)
- Backend (`pytest`): **31 passed**, 0 warnings.
- Migrations (`flask db upgrade`): **passed** (`d7e35b3606ca` → `b75943c42e11`), applied to live local dev DB.
- Frontend (`vitest run`): **9 passed** (4 test files).
- Frontend build (`tsc -b && vite build`): **passed** cleanly (`6.29s`).

## Known Issues / Next Prerequisites
- Local Git repo has no `origin` remote yet; provide a GitHub URL whenever ready to push remotely.
- Vite bundle chunking advisory (>500 KB due to Recharts) queued for Phase 12.
