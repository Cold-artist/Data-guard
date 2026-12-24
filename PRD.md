# DataGuard — Product Requirements Document (PRD)

**Version:** 1.2 (Final)
**Date:** December 2026
**Project Category:** Data Science / Machine Learning / Data Engineering / SaaS
**Target Users:** Data Analysts, Data Engineers, Data Scientists, Business Intelligence Teams

## 1. Product Overview

### 1.1 Vision
DataGuard is a web-based intelligent data quality and anomaly monitoring platform that helps organisations identify, investigate, and prevent data-related problems before they impact business operations and decision-making.

Core flow: **Upload dataset → Profile & score quality → Detect problems → Investigate with evidence → Track history & compare versions → Download report.**

### 1.2 Non-Goals (Explicit)
- Real-time streaming data processing at enterprise scale
- Full data lineage or data catalog functionality
- Automated data remediation / self-healing pipelines
- Multi-tenant organisation management in the first release
- Replacement of Great Expectations, Monte Carlo, or Anomalo
- LLM-generated speculative explanations

### 1.3 Objectives
- Evaluate dataset quality across 5 dimensions (Completeness, Uniqueness, Validity, Consistency, Timeliness — marking unavailable dimensions explicitly rather than assigning 100)
- Identify missing, duplicate, and inconsistent records
- Detect statistical (IQR, Z-Score) and ML (Isolation Forest) anomalies with evidence-based explanations
- Detect schema changes (added/removed columns, data type changes, nullability shifts)
- Monitor distribution drift over time (PSI, KS, Chi-Square, Jensen-Shannon Divergence)
- Preserve versioned snapshots and support side-by-side assessment comparison
- Capture anomaly feedback (True Positive / False Positive / Needs Investigation)
- Support configurable rules, alerts, and PDF/CSV/JSON reporting

## 2. Tech Stack (Open Source)
- **Frontend:** React + TypeScript + Tailwind CSS + Recharts
- **Backend:** Python + Flask (Blueprints) + SQLAlchemy + Flask-Migrate
- **Database:** PostgreSQL (metadata, scores, issues, anomalies, versions, JSONB)
- **File Storage:** Local / Object storage interface (raw uploaded files stored outside DB)
- **Background Jobs:** Celery + Redis
- **Data & ML:** Pandas, NumPy, SciPy, Scikit-learn, Statsmodels, Pandera, Evidently AI
- **Auth:** Flask-JWT-Extended (access + refresh tokens, revocation)
- **Testing:** Pytest, Vitest, React Testing Library
- **Deployment:** Docker

## 3. Product Scope
- **Phase 1 (MVP):** Auth, dataset upload (CSV/XLSX/JSON), profiling, 5D quality scoring, rule-based validation, statistical anomalies (IQR + Z-Score), basic schema change detection, dashboard, issue investigation, PDF/CSV/JSON reports.
- **Phase 2 (Intelligent Layer):** Isolation Forest (with proper preprocessing), distribution drift (PSI/KS/Chi-Square/JS), dataset versioning, assessment comparison, anomaly feedback, evidence-based explanations, configurable quality weights, email + in-app alerts, background monitoring jobs.
- **Phase 3 (Future):** PostgreSQL read-only connector, reusable rule templates, team collaboration/RBAC, advanced technical observability, external API access.

## 4. Key Functional Details
- **Quality Scoring:** Overall score = weighted average of available dimensions (equal weights initially). Classification: Excellent (90–100), Good (75–89), Needs Attention (60–74), Poor (<60). Never silently assign a perfect score to an unavailable dimension.
- **Anomaly Detection:** Every anomaly stores row reference, column, detected value, detection method, parameters, anomaly score, severity, and deterministic explanation. Distinguish statistical outliers from rule violations.
- **Isolation Forest Requirements:** Numerical feature selection, proper categorical handling, missing-value treatment, scaling where appropriate, minimum dataset-size checks, false-positive analysis.
- **Schema Change Detection:** Added/removed columns, data type changes, significant nullability shifts across dataset versions.
- **Investigation Support:** Affected columns, magnitude of change, sample affected records, related failed rules, root cause category (missing data / distribution shift / schema change), suggested steps — strictly from measurable evidence.
- **Storage Rule:** Raw files in file/object storage only; metadata, schemas, scores, issues, anomalies, and feedback in PostgreSQL.

## 5. Core Database Tables
`users`, `token_blocklist`, `password_reset_tokens`, `datasets`, `dataset_versions`, `dataset_columns`, `schema_snapshots`, `quality_assessments`, `validation_rules`, `quality_issues`, `anomaly_results`, `anomaly_feedback`, `drift_assessments`, `monitoring_jobs`, `notifications`.

## 6. Main Screens
Login / Register / Password Reset, Overview Dashboard, Datasets (list + upload), Profiling, Quality Results, Anomaly Detection, Drift Analysis, Issues (list + detail investigation), Reports, Settings.

## 7. Security & Performance Targets
- Secure password hashing, strict JWT auth + revocation, strict user-level data isolation
- Upload validation (extension, MIME, parser), size limits (target up to 100 MB / ~500k rows), path traversal protection
- SQL injection prevention via ORM, env-based secrets, no sensitive data in logs
- Dashboard load < 3s, async processing for large datasets, pagination on large result sets

## 8. Acceptance Criteria (MVP)
- Secure register/login/logout and profile management
- Upload and validate CSV/XLSX/JSON; view profiling and 5D quality score
- Rule-based validation detects known issues
- Statistical anomalies detected with explanations
- Schema changes detected across versions
- Issues investigated and status updated
- Reports downloaded (PDF/CSV/JSON)
- Strict user data isolation
- Raw files separated from database metadata
- Tests passing, app deployed and documented
