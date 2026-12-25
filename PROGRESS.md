# DataGuard — Progress Log

## Status Summary
- **Current Phase:** Phase 9 complete — awaiting approval for Phase 10
- **Last Completed Step:** Phase 9 (Schema change detection + data drift monitoring: PSI, KS, Chi-Square, JS Divergence, `schema_snapshots` & `drift_assessments` models/migrations, Drift API & Recharts UI)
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
- [x] Phase 9: Schema change detection & drift monitoring (PSI, KS, Chi-Square, JS)
- [ ] Phase 10: Dataset versioning & assessment comparison
- [ ] Phase 11: Anomaly feedback & intelligent investigation support
- [ ] Phase 12: Reports, alerts, polish, E2E tests & deployment

## Technical Decisions
- Schema diff (`backend/app/engine/schema_diff.py`): captures `schema_snapshots` per version and detects added/removed columns, type changes, and nullability shifts (`>= 10%` default threshold), flagging breaking changes explicitly.
- Drift engine (`backend/app/engine/drift.py`): numeric features evaluated via PSI, KS two-sample test, and JS Divergence (quantile bins); categorical features evaluated via PSI, Chi-Square, and JS Divergence. Type mismatches, high-cardinality columns, and small samples (`< 10`) are flagged explicitly rather than forced.
- `POST /api/drift/compare` supports comparing any two user-owned datasets or two versions of the same dataset (ready for Phase 10 multi-version uploads).

## Test Results (Phase 9)
- Backend (`pytest`): **48 passed**, 0 warnings.
- Migrations (`flask db upgrade`): **passed** (`3518db78bc3c` → `5b16157ef61f`), applied to live local dev DB.
- Frontend (`vitest run`): **15 passed** across 8 test files (1 timed out during heavy concurrent CPU load and passed 2/2 in 474ms standalone).
- Frontend build (`tsc -b && vite build`): **passed** cleanly (`13.00s`).

## Known Issues / Next Prerequisites
- Vite bundle chunking advisory (>500 KB due to Recharts) queued for Phase 12.
