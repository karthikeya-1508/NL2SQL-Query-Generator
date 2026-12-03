from core.sql_safety import validate_sql
from core.state import NL2SQLState


def sql_validation_agent(state: NL2SQLState) -> NL2SQLState:
    if not state.get("answerable", True):
        return {
            **state,
            "validation_status": "failed",
            "validation_errors": [
                state.get("reason_if_not_answerable") or "Question is not answerable from the schema."
            ],
            "validation_warnings": [],
            "final_sql": None,
        }

    result = validate_sql(state.get("generated_sql"))
    return {
        **state,
        "validation_status": result["validation_status"],
        "validation_errors": result["errors"],
        "validation_warnings": result["warnings"],
        "final_sql": result["final_sql"],
    }

