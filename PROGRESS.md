# DataGuard — Progress Log

## Status Summary
- **Current Phase:** Phase 8 complete — awaiting approval for Phase 9
- **Last Completed Step:** Phase 8 (Isolation Forest ML anomaly detection with full preprocessing & diagnostics + categorical rare-category detection)
- **Live Dev Servers:** Backend `http://127.0.0.1:5000` (SQLite dev DB at `3518db78bc3c`), Frontend `http://localhost:5173`
- **GitHub Remote:** `https://github.com/Cold-artist/Data-guard.git` (`origin/main`)

## Phase Checklist
- [x] Phase 1: Foundation, project setup, DB config, auth & user isolation (`a6aa29d`)
- [x] Phase 2: Dataset management & file storage (`e44cd55`)
- [x] Phase 3: Automated data profiling (`6badba5`)
- [x] Phase 4: Data quality scoring (`911aead`)
- [x] Phase 5: Rule-based validation engine + JWT auto-refresh fix (`63478b1`)
- [x] Phase 6: Statistical anomaly detection (IQR, Z-Score) (`1d404a1`)
- [x] Phase 7: Dashboard & issue investigation (`5902b60`)
- [x] Phase 8: Isolation Forest ML anomaly detection (+ categorical rare-value detection)
- [ ] Phase 9: Schema change detection & drift monitoring (PSI, KS, Chi-Square, JS)
- [ ] Phase 10: Dataset versioning & assessment comparison
- [ ] Phase 11: Anomaly feedback & intelligent investigation support
- [ ] Phase 12: Reports, alerts, polish, E2E tests & deployment

## Technical Decisions
- Installed `scipy 1.18.1` and `scikit-learn 1.10.0` (native cp314-win_amd64 wheels available).
- Isolation Forest preprocessing pipeline: drops constant columns and `>50%` missing columns, imputes numeric medians (after replacing infinities) & scales with `StandardScaler`, optionally one-hot encodes low-cardinality categorical columns (`2..15` unique), requires `>= 30` rows, `random_state=42`, deterministic top-feature attribution via robust deviation from median, and returns full `ml_diagnostics` (expected vs actual flagged, features used, dropped features, preprocessing steps).
- Categorical detector skips ID-like high-cardinality columns and flags categories below configurable `rare_threshold` (default 2%).
- Zero DB schema migrations needed for Phase 8 (`anomaly_results` already supports all methods).

## Test Results (Phase 8)
- Backend (`pytest`): **44 passed**, 0 warnings (incl. synthetic anomaly-injection Precision/Recall/F1 ≥ 0.8 & FPR ≤ 0.05 test).
- Frontend (`vitest run`): **14 passed** (7 test files).
- Frontend build (`tsc -b && vite build`): **passed** cleanly (`6.31s`).

## Known Issues / Next Prerequisites
- Vite bundle chunking advisory (>500 KB due to Recharts) queued for Phase 12.
