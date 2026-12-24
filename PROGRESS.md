# DataGuard — Progress Log

## Status Summary
- **Current Phase:** Phase 3 complete — awaiting approval for Phase 4
- **Last Completed Step:** Phase 3 (Automated data profiling engine, `dataset_profiles` & `dataset_columns` models/migrations, profiling API, Recharts Profiling UI)
- **Live Dev Servers:** Backend running on `http://127.0.0.1:5000` (SQLite dev DB migrated to `d7e35b3606ca`), Frontend running on `http://localhost:5173`

## Phase Checklist
- [x] Phase 1: Foundation, project setup, DB config, auth & user isolation (`a6aa29d`)
- [x] Phase 2: Dataset management & file storage (`e44cd55`)
- [x] Phase 3: Automated data profiling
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
- Profiling engine (`backend/app/engine/profiler.py`) is pure Python/Pandas/NumPy (no Flask imports). Computes overview stats (rows, cols, memory, duplicate rows, missing cells, type breakdown) and column-level metrics (numeric quantiles/IQR/zeros/negatives/skew/histogram, categorical top frequencies/lengths, datetime min/max/span/timeline).
- Constant and all-null columns are flagged explicitly (`constant: true`, `all_null: true`) rather than inventing values.
- `importance_weight` column stored on `dataset_columns` (default `1.0`) and preserved across profile recomputations, ready for Phase 4 configurable scoring weights.
- `GET /api/datasets/{id}/profile` returns `{ computed: false }` cleanly before profiling is run instead of a 404 console error.
- Installed `recharts` for interactive distribution histograms, frequency charts, and column type breakdowns.

## Test Results (Phase 3)
- Backend (`pytest`): **25 passed** (24 passed on first full run; fixed duplicate-row count expectation in `test_profiler.py`, 2/2 passed on rerun).
- Migrations (`flask db upgrade`): **passed** (`ffc68fd39d9a` → `d7e35b3606ca`) and applied to live local dev DB.
- Frontend (`vitest run`): **8 passed**.
- Frontend build (`tsc -b && vite build`): **passed** (`7.99s`; Vite bundle size warning >500 KB due to Recharts — code splitting noted for Phase 12).

## Known Issues / Next Prerequisites
- Local Git repo has no `origin` remote yet; provide a GitHub URL when ready to push.
- Bundle chunking (`manualChunks`) can be added in Phase 12 to silence Vite's 500 KB advisory.
- Check `scipy` and `scikit-learn` Python 3.14 wheel availability ahead of Phases 6/8.
