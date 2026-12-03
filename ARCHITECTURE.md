# NL2SQL Architecture Specification

> Historical design document. The current Streamlit workflow, Gemini settings,
> approval checkpoint, privacy policy, evaluation, and future deployment plan
> are documented in `README.md` and `FUTURE_API_DOCKER_PLAN.md`.

## Project Goal

Build a multi-agent NL2SQL system for a hospital management database.

The user will ask a question in natural language. The system will rewrite the
question, identify the required table or tables, generate a safe MySQL query,
validate the query, execute it, and return the result.

## High-Level Workflow

```text
User Question
    ↓
Rewrite Agent
    ↓
Table Selection Agent
    ↓
SQL Generation Agent
    ↓
SQL Validation Agent
    ↓
SQL Execution Agent
    ↓
Final Response Agent
```

## Recommended Framework

Use:

```text
LangGraph + LangChain + SQLAlchemy + MySQL
```

LangChain will handle model calls, prompts, structured outputs, and tool
integration.

LangGraph will control the multi-agent workflow, shared state, validation
loops, retries, and conditional routing.

SQLAlchemy will handle MySQL database connections and query execution.

## Project Structure

```text
NL2SQL/
├── agent_skills/
│   ├── README.md
│   ├── shared_context.md
│   ├── rewrite_agent.md
│   ├── table_selection_agent.md
│   ├── sql_generation_agent.md
│   ├── sql_validation_agent.md
│   ├── sql_execution_agent.md
│   └── final_response_agent.md
├── agents/
│   ├── rewrite_agent.py
│   ├── table_selection_agent.py
│   ├── sql_generation_agent.py
│   ├── sql_validation_agent.py
│   ├── sql_execution_agent.py
│   └── final_response_agent.py
├── core/
│   ├── config.py
│   ├── db.py
│   ├── prompt_loader.py
│   ├── schema_registry.py
│   ├── state.py
│   └── sql_safety.py
├── graph/
│   └── nl2sql_graph.py
├── main.py
├── requirements.txt
├── Mysql_connection.py
├── Table_Description.md
└── ARCHITECTURE.md
```

## Database

Database name:

```sql
hospital_management
```

Available tables:

```text
patients
doctors
appointments
treatments
billing
```

## Table Relationships

Use only these valid relationships:

```sql
patients.patient_id = appointments.patient_id
doctors.doctor_id = appointments.doctor_id
appointments.appointment_id = treatments.appointment_id
treatments.treatment_id = billing.treatment_id
patients.patient_id = billing.patient_id
```

Do not invent joins.

## Shared State

LangGraph will pass one state object through all agents.

```python
class NL2SQLState(TypedDict):
    user_question: str

    rewritten_question: str
    intent: str
    entities: list[str]
    filters: list[str]
    requested_outputs: list[str]
    aggregation: dict
    sorting: dict
    limit: int | None
    ambiguities: list[str]
    answerable: bool
    reason_if_not_answerable: str | None

    required_tables: list[str]
    primary_table: str | None
    required_columns: dict[str, list[str]]
    join_paths: list[dict]
    table_selection_reason: str
    missing_information: list[str]

    generated_sql: str | None
    sql_explanation: str | None
    sql_assumptions: list[str]

    validation_status: str
    validation_errors: list[str]
    validation_warnings: list[str]
    final_sql: str | None
    sql_generation_attempts: int

    execution_status: str
    result_columns: list[str]
    result_rows: list[dict]
    row_count: int
    execution_error: str | None

    final_answer: str
```

## Agent Responsibilities

### Rewrite Agent

Input:

```text
Original user question
```

Output:

```text
Clear rewritten question, intent, entities, filters, requested output fields,
aggregation details, sorting details, limit, ambiguity information, and
answerability.
```

Responsibilities:

- Rewrite the user question clearly.
- Preserve the user's original meaning.
- Extract filters and requested outputs.
- Detect aggregation needs such as count, sum, average, minimum, and maximum.
- Detect sorting needs such as highest, lowest, latest, earliest, top, or bottom.
- Detect if the question cannot be answered from the available schema.

This agent must not select tables, generate SQL, or execute SQL.

### Table Selection Agent

Input:

```text
Rewritten question, entities, filters, requested outputs, aggregation, sorting
```

Output:

```text
Required tables, primary table, required columns, join paths, selection reason,
missing information, and answerability.
```

Responsibilities:

- Identify all tables needed to answer the question.
- Identify columns needed for output, filters, grouping, sorting, and joins.
- Add bridge tables when needed for valid joins.
- Use the smallest complete table set.
- Reject questions that require tables or columns outside the schema.

This agent must not generate or execute SQL.

### SQL Generation Agent

Input:

```text
Rewritten question, selected tables, required columns, join paths, filters,
aggregation, sorting, validation errors if retrying
```

Output:

```text
One MySQL SELECT query, SQL explanation, assumptions, and used tables.
```

Responsibilities:

- Generate one read-only MySQL query.
- Use only known tables and columns.
- Use only valid joins.
- Prefer explicit columns instead of `SELECT *`.
- Add `LIMIT 100` to broad listing queries when the user did not request a limit.
- Correct previous validation errors during retry.

This agent must not execute SQL.

### SQL Validation Agent

Input:

```text
Generated SQL, rewritten question, selected tables, schema context
```

Output:

```text
Validation status, safety status, schema validity, question match status,
errors, warnings, and final SQL if valid.
```

Responsibilities:

- Ensure the SQL is read-only.
- Ensure the SQL contains one statement only.
- Reject forbidden commands.
- Validate table names.
- Validate column names.
- Validate join relationships.
- Validate aggregation and grouping.
- Check whether the SQL matches the user question.
- Decide whether the workflow can proceed to execution.

This agent must not execute SQL.

### SQL Execution Agent

Input:

```text
Validated SQL
```

Output:

```text
Execution status, SQL, columns, rows, row count, and error if execution failed.
```

Responsibilities:

- Execute only validated read-only SQL.
- Return structured rows and columns.
- Never execute SQL if validation failed.
- Never modify the database.
- Return database errors honestly.

### Final Response Agent

Input:

```text
Original question, rewritten question, final SQL, execution result
```

Output:

```text
Final user-facing answer, SQL query, row count, and display rows.
```

Responsibilities:

- Present the generated SQL clearly.
- Summarize the result.
- Show rows when available.
- Explain when no matching records are found.
- Explain errors when validation or execution failed.

## Graph Flow

Basic flow:

```text
START
  ↓
rewrite
  ↓
select_tables
  ↓
generate_sql
  ↓
validate_sql
  ↓
execute_sql
  ↓
final_response
  ↓
END
```

Conditional validation flow:

```text
validate_sql
  ├── passed → execute_sql
  └── failed → generate_sql
```

Retry rule:

```text
Maximum SQL generation attempts: 2
```

If validation still fails after the maximum attempts, route to
`final_response` with the validation errors.

## Agent Tracing And Logs

Every agent node writes trace events to:

```text
logs/agent_trace.jsonl
```

The log format is JSON Lines. Each line contains one trace event.

Events include:

- Run ID
- Timestamp
- Agent name
- Event type: `input`, `output`, or `route`
- Agent-specific state fields
- Route decisions after conditional graph steps

Sensitive fields such as passwords, tokens, and API keys are redacted before
logging.

The command-line app prints the trace file path after every run.

To show the full agent-wise trace in the terminal, run:

```powershell
python main.py "show pending bills with patient names" --show-trace
```

This is useful for debugging and for explaining how each agent contributed to
the final SQL query.

## Prompt Loading

Each LLM-based agent receives:

```text
shared_context.md
specific_agent_skill.md
current_state_json
```

Example:

```text
Rewrite Agent prompt =
agent_skills/shared_context.md
+ agent_skills/rewrite_agent.md
+ current state
```

The prompt loader will live in:

```text
core/prompt_loader.py
```

## Database Layer

Database code will live in:

```text
core/db.py
```

Required functions:

```python
get_engine()
run_select_query(sql: str) -> dict
get_table_names() -> list[str]
get_table_schema(table_name: str) -> list[dict]
```

Agents must not create raw database connections directly.

Only the SQL Execution Agent should call the database execution function.

## SQL Safety Layer

SQL safety code will live in:

```text
core/sql_safety.py
```

Required checks:

- Query must be read-only.
- Query must contain only one statement.
- Query must not contain forbidden SQL commands.
- Query must reference only valid tables.
- Query must reference only valid columns.
- Query must use only known join paths.

Forbidden SQL commands:

```text
INSERT
UPDATE
DELETE
DROP
ALTER
TRUNCATE
CREATE
REPLACE
MERGE
GRANT
REVOKE
CALL
EXECUTE
```

## Configuration

Configuration will live in:

```text
core/config.py
```

Use a `.env` file for credentials:

```env
OPENAI_API_KEY=your_openai_api_key
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DATABASE=hospital_management
```

Do not hard-code passwords in source code.

## Requirements

Expected Python packages:

```text
pandas
sqlalchemy
mysql-connector-python
python-dotenv
langchain
langchain-openai
langgraph
```

Optional later:

```text
streamlit
```

## First Milestone

The first working milestone should support this example:

Input:

```text
show pending bills with patient names
```

Expected system behavior:

```text
Rewrite Agent:
Show patient names and billing details where payment status is Pending.

Table Selection Agent:
required_tables = ["patients", "billing"]

SQL Generation Agent:
SELECT CONCAT(p.first_name, ' ', p.last_name) AS patient_name,
       b.amount,
       b.payment_status,
       b.bill_date
FROM billing b
JOIN patients p ON b.patient_id = p.patient_id
WHERE b.payment_status = 'Pending'
LIMIT 100;

SQL Validation Agent:
passed

SQL Execution Agent:
returns rows from MySQL

Final Response Agent:
shows SQL and result summary
```

## Implementation Phases

1. Create folder structure.
2. Update `requirements.txt`.
3. Create `core/config.py`.
4. Create `core/state.py`.
5. Create `core/schema_registry.py`.
6. Create `core/prompt_loader.py`.
7. Create `core/db.py`.
8. Create `core/sql_safety.py`.
9. Create individual agent files.
10. Create LangGraph workflow.
11. Create command-line `main.py`.
12. Test with sample questions.
13. Add Streamlit UI later.

## Sample Test Questions

```text
Show all patients.
List doctors who specialize in cardiology.
Show all completed appointments.
Find pending bills.
Show treatment details with cost greater than 5000.
List patients with their appointment dates.
Show doctors and the patients they attended.
Find total billing amount for each patient.
Show treatments done for cancelled appointments.
List unpaid bills with patient names.
```
