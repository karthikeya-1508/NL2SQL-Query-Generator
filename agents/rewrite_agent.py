from core.llm import invoke_json_agent
from core.prompt_loader import build_agent_prompt
from core.state import NL2SQLState


PROMPT = build_agent_prompt("rewrite_agent.md")


def rewrite_agent(state: NL2SQLState) -> NL2SQLState:
    result = invoke_json_agent(
        PROMPT,
        {
            "user_question": state["user_question"],
        },
    )
    return {
        **state,
        "rewritten_question": result.get("rewritten_question", ""),
        "intent": result.get("intent", ""),
        "entities": result.get("entities", []),
        "filters": result.get("filters", []),
        "requested_outputs": result.get("requested_outputs", []),
        "aggregation": result.get(
            "aggregation",
            {"required": False, "operation": None, "group_by": []},
        ),
        "sorting": result.get(
            "sorting",
            {"required": False, "field": None, "direction": None},
        ),
        "limit": result.get("limit"),
        "ambiguities": result.get("ambiguities", []),
        "answerable": result.get("answerable", True),
        "reason_if_not_answerable": result.get("reason_if_not_answerable"),
    }

