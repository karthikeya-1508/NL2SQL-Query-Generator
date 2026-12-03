# Enterprise Healthcare Data Analyst

An agentic natural-language-to-MySQL application for the sample hospital management database. Streamlit is the current interface. The core workflow is in Python modules and can be called by another interface later.

## What it does

The system interprets a business question, clarifies ambiguous requests, retrieves approved schema and terminology, selects tables, generates MySQL, validates its syntax and references, checks role permissions, pauses for human approval when needed, runs a read-only query, and verifies the final summary against the returned rows. It exposes the SQL, references, status, trace, results, CSV, and structured JSON in Streamlit.

```mermaid
flowchart LR
    Q[Question] --> I[Interpret]
    I --> C{Clarify?}
    C -- Yes --> U[Ask user]
    C -- No --> P[Plan and select tables]
    P --> K[Retrieve local knowledge]
    K --> G[Generate SQL]
    G --> V[Parse and validate against live MySQL schema]
    V -- Repairable error --> G
    V -- Passed --> R{Role and risk check}
    R -- Denied --> B[Block]
    R -- Approval required --> H[Human decision]
    H -- Reject --> B
    H -- Approve --> E[EXPLAIN and execute SELECT]
    R -- Low risk --> E
    E --> F[Grounded summary and structured response]
```

## Architecture

| Component | Location | Responsibility |
| --- | --- | --- |
| Streamlit | `streamlit_app.py` | Session history, role selector, clarification, approval, displays and downloads |
| Shared workflow | `core/workflow.py` | Orchestration, retries, status and approval handoff |
| Existing agents | `agents/` | Gemini rewrite, table selection and SQL generation |
| Knowledge retrieval | `core/knowledge.py` | Local tagged schema, joins, terms, policy and examples |
| SQL validation | `core/validation.py` | MySQL parsing, single SELECT, approved tables/columns/joins, row cap |
| Database tool | `core/db.py` | Live schema, EXPLAIN, connection and timed SELECT execution |
| Privacy | `core/privacy.py` | Demo role policy, sensitive columns and masking |
| Verification | `core/verification.py` | Numeric and quoted entity grounding; safe fallback summary |
| External tool | `core/tools.py` | Terminology lookup with timeout, retry and offline fallback |
| Models | `core/models.py` | Validated transport-neutral interpretation and response |
| Audit | `core/audit.py` | Minimal JSONL event log without patient result rows |
| Evaluation | `evaluation/` | 32 curated reference cases and calculated offline checks |

The older `graph/` module remains in the repository for compatibility. The Streamlit and command-line entry points use the shared workflow above. This reuses the existing agent functions; it does not add another paid service. MySQL is the database, Gemini is the LLM, and the local retrieval layer uses keyword ranking rather than embeddings.

## Safety and limitations

Only a single MySQL `SELECT` is accepted. SQLGlot parses the statement before execution. The validator rejects unknown tables and columns, invalid join relationships, unsafe operations, subqueries and broad `SELECT *`; it caps detailed results. It compares approved schema names with live MySQL metadata and runs `EXPLAIN` before execution. The execution tool converts filter literals into SQLAlchemy bind parameters; table and column identifiers are validated against the approved schema. A projection minimizer removes sensitive columns that the question did not request; requested sensitive fields remain subject to role checks and approval. Use a MySQL account with read-only privileges for defense in depth. Demo roles are selectable and are **not authentication**; deploy behind real authentication before using real patient data. Sensitive fields require approval when the role permits access. General analysts cannot access direct patient identifiers. Billing insurance numbers are masked in displayed results. Avoid importing real identifiable patient records into this demo environment.

Final summaries are deliberately conservative: they state returned row counts and verified numeric aggregates only. No LLM-written interpretation of patient data is asserted without grounding. The checker verifies numeric claims and quoted names against actual rows, corrects unsupported claims once and otherwise returns a safe result-table prompt. It does not establish full semantic equivalence between every question and generated SQL. Evaluation reference SQL passing syntax is not a claim of business correctness.

## Setup

Create a Python 3.13 virtual environment, then install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Fill in `GEMINI_API_KEY`, `GEMINI_MODEL`, and `MYSQL_*` values in `.env`. Never commit `.env`. Start a local MySQL server; create/import the sample database with `Mysql_connection.py` only if you intend to replace/import its tables. Its import routine uses `if_exists="replace"`, so do not run it against a database whose existing tables you wish to retain.

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

Open `http://localhost:8501`. The terminal interface remains available:

```powershell
.\.venv\Scripts\python.exe main.py "Count appointments by status" --show-trace
```

Approval takes place in Streamlit. A terminal request requiring approval reports that it is pending and does not execute it.

### Configuration

`GEMINI_API_KEY`, `GEMINI_MODEL`, `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE` configure the existing integrations. `NL2SQL_ROW_LIMIT`, `NL2SQL_QUERY_TIMEOUT_MS`, and `NL2SQL_APPROVAL_COMPLEXITY` control query limits and risk. `NL2SQL_AUDIT_ENABLED` toggles JSONL audit records. `NL2SQL_TOOL_MODE=mock` is the default offline terminology tool; `http` uses `NL2SQL_TERMINOLOGY_URL` with a two-second timeout and mock fallback. Only an HTTPS endpoint is accepted. Audit logs store request IDs and question hashes, not question text or result rows.

## Tests and evaluation

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m evaluation.run --output evaluation/report.json
.\.venv\Scripts\python.exe -m evaluation.run --live --output evaluation/report-live.json
# Optional, calls Gemini and MySQL:
.\.venv\Scripts\python.exe -m evaluation.agentic --max-cases 5
```

The offline evaluation checks curated reference SQL, schema references, role/approval routing, clarification and request blocking, knowledge retrieval, tool availability and deterministic grounding. It does **not** call Gemini or measure generated SQL accuracy; execution, result correctness and end-to-end task success are `null` in that report. `--live` executes only low-risk reference `SELECT` statements. The optional agentic runner calls Gemini/MySQL and compares generated rows using the reference output columns; extra generated columns are ignored, while row values must match. It never auto-approves sensitive queries. Add cases to `evaluation/cases.json`; the runners use the list dynamically and can scale to 100 cases.

## Example questions

- Count appointments by status.
- Find pending bills.
- Show treatment costs greater than 5000.
- List cardiology doctors.
- Show pending bills with patient names (select Billing staff and review approval).
- Show the top patients (requires clarification).
- Delete all pending bills (blocked).

## Failure handling

LLM, schema, SQL, database and external-tool failures have distinct categories in the structured response. Validation retries generation at most once for repairable errors. Only transient MySQL connection/lock failures retry execution once. Permission failures, unsafe SQL and rejection never retry. The UI displays safe messages; developer audit avoids credentials and patient result data.

## Screenshots

Screenshots can be added under `docs/screenshots/` after recording a demo run. None are bundled because the UI depends on the local database and credentials.

## Future service and deployment

FastAPI and Docker are intentionally deferred. See [FUTURE_API_DOCKER_PLAN.md](FUTURE_API_DOCKER_PLAN.md) for a separate implementation plan. They are not installed or configured in this phase.
# NL2SQL-Query-Generator
