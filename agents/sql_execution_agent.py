from core.db import run_select_query
from core.state import NL2SQLState


def sql_execution_agent(state: NL2SQLState) -> NL2SQLState:
    if state.get("validation_status") != "passed" or not state.get("final_sql"):
        return {
            **state,
            "execution_status": "skipped",
            "execution_error": "SQL was not executed because validation did not pass.",
        }

    try:
        result = run_select_query(state["final_sql"])
        return {
            **state,
            "execution_status": "success",
            "result_columns": result["columns"],
            "result_rows": result["rows"],
            "row_count": result["row_count"],
            "execution_error": None,
        }
    except Exception as exc:
        return {
            **state,
            "execution_status": "failed",
            "result_columns": [],
            "result_rows": [],
            "row_count": 0,
            "execution_error": str(exc),
        }

