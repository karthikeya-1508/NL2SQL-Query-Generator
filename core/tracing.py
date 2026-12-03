from datetime import datetime, timezone
from pathlib import Path
import json
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = PROJECT_ROOT / "logs"
TRACE_FILE = LOG_DIR / "agent_trace.jsonl"

SENSITIVE_KEYS = {
    "openai_api_key",
    "api_key",
    "mysql_password",
    "password",
    "token",
    "secret",
    "user_question",
    "rewritten_question",
    "entities",
    "filters",
    "requested_outputs",
    "generated_sql",
    "final_sql",
    "result_rows",
    "final_answer",
    "execution_error",
    "sql_assumptions",
}

AGENT_TRACE_FIELDS = {
    "rewrite": [
        "user_question",
        "rewritten_question",
        "intent",
        "entities",
        "filters",
        "requested_outputs",
        "aggregation",
        "sorting",
        "limit",
        "ambiguities",
        "answerable",
        "reason_if_not_answerable",
    ],
    "select_tables": [
        "rewritten_question",
        "required_tables",
        "primary_table",
        "required_columns",
        "join_paths",
        "table_selection_reason",
        "missing_information",
        "answerable",
    ],
    "generate_sql": [
        "rewritten_question",
        "required_tables",
        "required_columns",
        "join_paths",
        "filters",
        "generated_sql",
        "sql_explanation",
        "sql_assumptions",
        "uses_tables",
        "sql_generation_attempts",
    ],
    "validate_sql": [
        "generated_sql",
        "validation_status",
        "validation_errors",
        "validation_warnings",
        "final_sql",
        "sql_generation_attempts",
    ],
    "execute_sql": [
        "final_sql",
        "execution_status",
        "result_columns",
        "result_rows",
        "row_count",
        "execution_error",
    ],
    "final_response": [
        "user_question",
        "rewritten_question",
        "final_sql",
        "execution_status",
        "row_count",
        "execution_error",
        "final_answer",
    ],
}


def sanitize(value: Any) -> Any:
    if isinstance(value, dict):
        sanitized = {}
        for key, item in value.items():
            if key.lower() in SENSITIVE_KEYS:
                sanitized[key] = "***REDACTED***"
            else:
                sanitized[key] = sanitize(item)
        return sanitized
    if isinstance(value, list):
        return [sanitize(item) for item in value]
    return value


def summarize_state(agent_name: str, state: dict[str, Any]) -> dict[str, Any]:
    fields = AGENT_TRACE_FIELDS.get(agent_name, list(state.keys()))
    return sanitize({field: state.get(field) for field in fields if field in state})


def append_trace_event(
    run_id: str,
    agent_name: str,
    event_type: str,
    state: dict[str, Any],
    log_file: Path = TRACE_FILE,
) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
        "agent": agent_name,
        "event": event_type,
        "state": summarize_state(agent_name, state),
    }
    with log_file.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event, default=str) + "\n")


def append_route_event(
    run_id: str,
    route_name: str,
    decision: str,
    state: dict[str, Any],
    log_file: Path = TRACE_FILE,
) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
        "agent": route_name,
        "event": "route",
        "decision": decision,
        "state": sanitize(
            {
                "answerable": state.get("answerable"),
                "validation_status": state.get("validation_status"),
                "sql_generation_attempts": state.get("sql_generation_attempts"),
            }
        ),
    }
    with log_file.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event, default=str) + "\n")


def load_trace(run_id: str, log_file: Path = TRACE_FILE) -> list[dict[str, Any]]:
    if not log_file.exists():
        return []

    events = []
    with log_file.open("r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            event = json.loads(line)
            if event.get("run_id") == run_id:
                events.append(event)
    return events


def format_trace(events: list[dict[str, Any]]) -> str:
    if not events:
        return "No trace events found."

    sections = []
    for event in events:
        title = f"[{event['event'].upper()}] {event['agent']}"
        if event["event"] == "route":
            title += f" -> {event.get('decision')}"
        sections.append(title)
        sections.append(json.dumps(event.get("state", {}), indent=2, default=str))
    return "\n\n".join(sections)

