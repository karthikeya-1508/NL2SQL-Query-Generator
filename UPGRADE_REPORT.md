# Repository assessment and implementation checklist

## Starting architecture

Streamlit called `run_nl2sql(initial_state(question))`, which built a six-node LangGraph: rewrite, table selection, SQL generation, regex validation, SQL execution, and final response. The CLI called the same graph. Gemini supplied JSON for the three reasoning nodes. MySQL was reached through SQLAlchemy and `mysql-connector-python`. A static schema registry and shared Markdown prompts described five CSV-backed hospital tables and their joins. The SQL validator used regular expressions for commands, aliases and joins. The graph wrote JSONL agent traces but did not have approval, role policy, result grounding, evaluation, or automated tests. There were no embeddings. `.env.example` incorrectly documented OpenAI variables. The local `.git` directory contains no repository metadata, so Git status/diff cannot be produced in this workspace.

## Architecture decision

LangGraph was already present. The new Streamlit and CLI entry points use reusable `core/workflow.py` to orchestrate existing agent functions with an explicit, resumable approval handoff. The older graph is preserved as historical code. A second LangGraph layer or new paid services would add complexity without improving this local approval checkpoint.

## Completed order

- [x] Inspect source, prompts, schema descriptions, CSV headers, configuration and available tests.
- [x] Add validated interpretation, risk, approval, execution and response models.
- [x] Add clarification, planning summary, local knowledge retrieval and terminology tool with offline fallback.
- [x] Add MySQL AST parsing, live schema checking, approved-table/column/join checks, role policy, query limits and approval routing.
- [x] Bind filter literals, set connection/query timeouts, use EXPLAIN, and retry only transient errors.
- [x] Ground final summaries in returned rows and return structured results.
- [x] Add 32-case curated evaluation, optional live reference execution and optional full agentic comparison.
- [x] Add JSONL audit without patient rows, redact historical trace payloads, and update the Streamlit UI.
- [x] Add automated tests, run live Streamlit and database checks, and document startup/demo steps.
- [x] Write the separate future FastAPI/Docker plan without implementing that phase.

## Remaining deployment work

Real authentication, durable approval storage, schema migrations, dependency locking, FastAPI, Docker, and production operations are deferred. See `FUTURE_API_DOCKER_PLAN.md`. Semantic SQL equivalence is assessed by optional reference-result comparison, not formally proven for arbitrary questions.
