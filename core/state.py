from typing import Any, TypedDict


class NL2SQLState(TypedDict, total=False):
    run_id: str
    user_question: str

    rewritten_question: str
    intent: str
    entities: list[str]
    filters: list[str]
    requested_outputs: list[str]
    aggregation: dict[str, Any]
    sorting: dict[str, Any]
    limit: int | None
    ambiguities: list[str]
    answerable: bool
    reason_if_not_answerable: str | None

    required_tables: list[str]
    primary_table: str | None
    required_columns: dict[str, list[str]]
    join_paths: list[dict[str, Any]]
    table_selection_reason: str
    missing_information: list[str]

    generated_sql: str | None
    sql_explanation: str | None
    sql_assumptions: list[str]
    uses_tables: list[str]

    validation_status: str
    validation_errors: list[str]
    validation_warnings: list[str]
    final_sql: str | None
    sql_generation_attempts: int

    execution_status: str
    result_columns: list[str]
    result_rows: list[dict[str, Any]]
    row_count: int
    execution_error: str | None

    final_answer: str


def initial_state(user_question: str) -> NL2SQLState:
    return {
        "run_id": "",
        "user_question": user_question,
        "rewritten_question": "",
        "intent": "",
        "entities": [],
        "filters": [],
        "requested_outputs": [],
        "aggregation": {"required": False, "operation": None, "group_by": []},
        "sorting": {"required": False, "field": None, "direction": None},
        "limit": None,
        "ambiguities": [],
        "answerable": True,
        "reason_if_not_answerable": None,
        "required_tables": [],
        "primary_table": None,
        "required_columns": {},
        "join_paths": [],
        "table_selection_reason": "",
        "missing_information": [],
        "generated_sql": None,
        "sql_explanation": None,
        "sql_assumptions": [],
        "uses_tables": [],
        "validation_status": "not_started",
        "validation_errors": [],
        "validation_warnings": [],
        "final_sql": None,
        "sql_generation_attempts": 0,
        "execution_status": "not_started",
        "result_columns": [],
        "result_rows": [],
        "row_count": 0,
        "execution_error": None,
        "final_answer": "",
    }
