from core.llm import invoke_json_agent
from core.prompt_loader import build_agent_prompt
from core.state import NL2SQLState


PROMPT = build_agent_prompt("table_selection_agent.md")


def table_selection_agent(state: NL2SQLState) -> NL2SQLState:
    if not state.get("answerable", True):
        return state

    result = invoke_json_agent(
        PROMPT,
        {
            "user_question": state["user_question"],
            "rewritten_question": state.get("rewritten_question", ""),
            "entities": state.get("entities", []),
            "filters": state.get("filters", []),
            "requested_outputs": state.get("requested_outputs", []),
            "aggregation": state.get("aggregation", {}),
            "sorting": state.get("sorting", {}),
            "limit": state.get("limit"),
        },
    )
    return {
        **state,
        "required_tables": result.get("required_tables", []),
        "primary_table": result.get("primary_table"),
        "required_columns": result.get("required_columns", {}),
        "join_paths": result.get("join_paths", []),
        "table_selection_reason": result.get("table_selection_reason", ""),
        "missing_information": result.get("missing_information", []),
        "answerable": result.get("answerable", True),
    }

