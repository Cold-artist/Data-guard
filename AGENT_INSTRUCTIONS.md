# DataGuard — Development Instructions

1. Follow the approved architecture and build **one phase at a time**. Do not implement future phases prematurely.
2. For each phase: **Understand → Plan → Implement → Test → Fix → Verify → Report → Wait for approval.**
3. Keep code modular, clean, and maintainable:
   - Thin Flask route handlers; business logic in `services/`; pure data/ML logic in `engine/`.
   - Strict user-level data isolation on every authenticated query.
   - Raw files stored outside PostgreSQL via `StorageBackend`.
   - No hardcoded secrets; all config via environment variables.
   - No fake/placeholder analytics or random dashboard data.
4. Keep communication concise and accurate; never claim a test passed without running it.
5. Update `PROGRESS.md` at the end of every phase.
6. Approved resolution notes:
   - Use the 5 PRD v1.2 quality dimensions (Completeness, Uniqueness, Validity, Consistency, Timeliness). Never invent Accuracy or Timeliness scores without ground-truth/timestamp data.
   - Defer reusable rule templates beyond core Phase 5 rule engine.
   - Keep `docker-compose.yml` for PostgreSQL + Redis parity, while supporting native PostgreSQL 18 locally and isolated SQLite in-memory tests via SQLAlchemy dialect-safe JSON/JSONB variants.
