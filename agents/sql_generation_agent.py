from core.llm import invoke_json_agent
from core.prompt_loader import build_agent_prompt, load_skill
from core.state import NL2SQLState


PROMPT = (
    build_agent_prompt("sql_generation_agent.md")
    + "\n\n"
    + load_skill("sql_generation_playbook.md")
)


def sql_generation_agent(state: NL2SQLState) -> NL2SQLState:
    if not state.get("answerable", True):
        return state

    attempts = state.get("sql_generation_attempts", 0) + 1
    result = invoke_json_agent(
        PROMPT,
        {
            "rewritten_question": state.get("rewritten_question", ""),
            "required_tables": state.get("required_tables", []),
            "required_columns": state.get("required_columns", {}),
            "join_paths": state.get("join_paths", []),
            "filters": state.get("filters", []),
            "aggregation": state.get("aggregation", {}),
            "sorting": state.get("sorting", {}),
            "limit": state.get("limit"),
            "validation_errors": state.get("validation_errors", []),
            "previous_sql": state.get("generated_sql"),
            "retrieved_knowledge": state.get("retrieved_knowledge", []),
            "role": state.get("role", "General analyst"),
            "restricted_output_columns": state.get("restricted_output_columns", []),
        },
    )
    return {
        **state,
        "generated_sql": result.get("sql"),
        "sql_explanation": result.get("explanation"),
        "sql_assumptions": result.get("assumptions", []),
        "uses_tables": result.get("uses_tables", []),
        "sql_generation_attempts": attempts,
    }
