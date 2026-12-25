# DataGuard — Progress Log

## Status Summary
- **Current Phase:** Phase 11 complete — awaiting approval for Phase 12 (Final Phase!)
- **Last Completed Step:** Phase 11 (Anomaly feedback TP/FP/Investigating with false-positive rate tracking + evidence-based root-cause investigation context)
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
- [x] Phase 10: Dataset versioning & assessment comparison (`7aba33c`)
- [x] Phase 11: Anomaly feedback & intelligent investigation support
- [ ] Phase 12: Reports (PDF/CSV/JSON), alerts, sample datasets, polish, E2E docs & deployment

## Technical Decisions
- `anomaly_feedback` enforces one active label per `(anomaly_id, user_id)` with upsert semantics via `POST /api/anomalies/{id}/feedback`; `GET /api/datasets/{id}/anomalies` attaches each user's feedback and computes `false_positive_rate` across reviewed TP/FP items.
- Issue detail (`GET /api/issues/{id}`) now computes deterministic `investigation` context from live DB records: `root_cause_category` (`missing_data`, `schema_change`, `distribution_shift`, `duplicate_records`, `format_or_domain_violation`), `magnitude`, correlated `drift_signal` (if latest drift assessment flagged the column), and `related_failed_rules` on the same column.

## Test Results (Phase 11)
- Backend (`pytest`): **51 passed**, 0 warnings.
- Migrations (`flask db upgrade`): **passed** (`5b16157ef61f` → `e8d3c6750bbf`), applied to live local dev DB.
- Frontend (`vitest run`): **17 passed** across 10 test files (added `{ timeout: 3000 }` in `validation.test.tsx`; confirmed 2/2 passed in 672ms).
- Frontend build (`tsc -b && vite build`): **passed** cleanly (`27.95s`).
