# DataGuard — Progress Log

## Status Summary
- **Current Phase:** Phase 10 complete — awaiting approval for Phase 11
- **Last Completed Step:** Phase 10 (Dataset versioning: upload v2/v3 snapshots, auto schema-diff issue creation, side-by-side version comparison API & UI)
- **GitHub Remote:** `https://github.com/Cold-artist/Data-guard.git` (`origin/main`)

## Phase Checklist
- [x] Phase 1: Foundation, project setup, DB config, auth & user isolation (`a6aa29d`)
- [x] Phase 2: Dataset management & file storage (`e44cd55`)
- [x] Phase 3: Automated data profiling (`6badba5`)
- [x] Phase 4: Data quality scoring (`911aead`)
- [x] Phase 5: Rule-based validation engine + JWT auto-refresh fix (`63478b1`)
- [x] Phase 6: Statistical anomaly detection (IQR, Z-Score) (`1d404a1`)
- [x] Phase 7: Dashboard & issue investigation (`5902b60`)
- [x] Phase 8: Isolation Forest ML & categorical anomaly detection (`9790b69`)
- [x] Phase 9: Schema change detection & drift monitoring (`facc428`)
- [x] Phase 10: Dataset versioning & assessment comparison
- [ ] Phase 11: Anomaly feedback & intelligent investigation support
- [ ] Phase 12: Reports, alerts, polish, E2E tests & deployment

## Technical Decisions
- `POST /api/datasets/{id}/versions` stores new snapshot files outside the DB, increments `version_number`, captures a `SchemaSnapshot`, diffs against the previous version, and automatically logs a `QualityIssue` (`category='schema_change'`) when changes occur (`High` if breaking, `Medium` otherwise).
- `GET /api/datasets/{id}/compare?base_version_id=&target_version_id=` compares row/col/size deltas, latest quality scores & per-dimension deltas, schema diff, new/resolved/persisting issues, and anomaly counts.
- No new DB migrations needed.

## Test Results (Phase 10)
- Backend (`pytest`): **49 passed**, 0 warnings.
- Frontend (`vitest run`): **16 passed** (9 test files).
- Frontend build (`tsc -b && vite build`): **passed** cleanly (`13.35s`).

## Known Issues / Next Prerequisites
- Vite bundle chunking advisory (>500 KB due to Recharts) queued for Phase 12.
