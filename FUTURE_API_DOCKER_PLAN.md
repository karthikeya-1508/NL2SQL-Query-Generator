# Future FastAPI and Docker implementation plan

This plan is intentionally **not implemented** until requested.

1. Add a FastAPI adapter that imports `prepare_request` and `execute_request` from `core/workflow.py`. Define request/response contracts with `core/models.py`; do not duplicate the workflow. Add durable pending-request storage with expiration so approval can resume across service restarts and workers.
2. Expose `POST /query`, `POST /approve/{request_id}`, `POST /reject/{request_id}`, `GET /trace/{request_id}`, and `GET /metrics`. Replace the demo role selector with authenticated identity and server-side role authorization before exposing patient data.
3. Change Streamlit to call the API through a small client module with timeouts, retries for idempotent reads, and user-friendly error handling. Keep the UI components and approval panel, but remove direct database/LLM imports from Streamlit.
4. Add `GET /health` for process liveness and `GET /ready` for configuration, MySQL and optional Gemini reachability checks with bounded timeouts. Keep secrets out of responses.
5. Add pinned dependency locks, separate development/production settings, Dockerfiles for FastAPI and Streamlit, a `.dockerignore`, and a Compose file with service networking, environment injection, health checks and volumes for audit logs. Containerize MySQL only for local/demo use; for production use a managed database or an existing secured MySQL service. Validate the image builds, migrations/import path, readiness, approval persistence and cross-container connectivity.
