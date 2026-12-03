from core.state import NL2SQLState


def _format_rows(rows: list[dict], limit: int = 10) -> str:
    if not rows:
        return "No matching records were found."

    display_rows = rows[:limit]
    lines = []
    for index, row in enumerate(display_rows, start=1):
        values = ", ".join(f"{key}: {value}" for key, value in row.items())
        lines.append(f"{index}. {values}")

    if len(rows) > limit:
        lines.append(f"... showing {limit} of {len(rows)} rows")
    return "\n".join(lines)


def final_response_agent(state: NL2SQLState) -> NL2SQLState:
    if not state.get("answerable", True):
        answer = (
            "I cannot answer this question from the current hospital database schema.\n\n"
            f"Question: {state['user_question']}\n\n"
            f"Reason: {state.get('reason_if_not_answerable') or 'The required data is not available.'}"
        )
        return {**state, "final_answer": answer}

    if state.get("validation_status") == "failed":
        errors = "\n".join(f"- {error}" for error in state.get("validation_errors", []))
        answer = (
            "I could not safely generate a valid SQL query for this question.\n\n"
            f"Rewritten question: {state.get('rewritten_question') or state['user_question']}\n\n"
            f"Validation errors:\n{errors}"
        )
        return {**state, "final_answer": answer}

    if state.get("execution_status") == "failed":
        answer = (
            "The SQL query was generated and validated, but database execution failed.\n\n"
            f"SQL:\n{state.get('final_sql')}\n\n"
            f"Database error:\n{state.get('execution_error')}"
        )
        return {**state, "final_answer": answer}

    answer = (
        f"Rewritten question: {state.get('rewritten_question')}\n\n"
        f"SQL:\n{state.get('final_sql')}\n\n"
        f"Rows returned: {state.get('row_count', 0)}\n\n"
        f"Result:\n{_format_rows(state.get('result_rows', []))}"
    )
    return {**state, "final_answer": answer}
