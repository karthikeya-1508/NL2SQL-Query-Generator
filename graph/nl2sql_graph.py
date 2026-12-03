from langgraph.graph import END, StateGraph
from uuid import uuid4

from agents.final_response_agent import final_response_agent
from agents.rewrite_agent import rewrite_agent
from agents.sql_execution_agent import sql_execution_agent
from agents.sql_generation_agent import sql_generation_agent
from agents.sql_validation_agent import sql_validation_agent
from agents.table_selection_agent import table_selection_agent
from core.state import NL2SQLState
from core.tracing import append_route_event, append_trace_event


MAX_SQL_GENERATION_ATTEMPTS = 2


def traced_node(agent_name: str, agent_function):
    def wrapper(state: NL2SQLState) -> NL2SQLState:
        run_id = state.get("run_id") or str(uuid4())
        state = {**state, "run_id": run_id}
        append_trace_event(run_id, agent_name, "input", state)
        output_state = agent_function(state)
        output_state = {**output_state, "run_id": run_id}
        append_trace_event(run_id, agent_name, "output", output_state)
        return output_state

    return wrapper


def route_after_rewrite(state: NL2SQLState) -> str:
    if not state.get("answerable", True):
        decision = "final_response"
    else:
        decision = "select_tables"
    append_route_event(state.get("run_id", ""), "route_after_rewrite", decision, state)
    return decision


def route_after_table_selection(state: NL2SQLState) -> str:
    if not state.get("answerable", True):
        decision = "final_response"
    else:
        decision = "generate_sql"
    append_route_event(state.get("run_id", ""), "route_after_table_selection", decision, state)
    return decision


def route_after_validation(state: NL2SQLState) -> str:
    if state.get("validation_status") == "passed":
        decision = "execute_sql"
    elif state.get("sql_generation_attempts", 0) < MAX_SQL_GENERATION_ATTEMPTS:
        decision = "generate_sql"
    else:
        decision = "final_response"
    append_route_event(state.get("run_id", ""), "route_after_validation", decision, state)
    return decision


def build_graph():
    workflow = StateGraph(NL2SQLState)

    workflow.add_node("rewrite", traced_node("rewrite", rewrite_agent))
    workflow.add_node("select_tables", traced_node("select_tables", table_selection_agent))
    workflow.add_node("generate_sql", traced_node("generate_sql", sql_generation_agent))
    workflow.add_node("validate_sql", traced_node("validate_sql", sql_validation_agent))
    workflow.add_node("execute_sql", traced_node("execute_sql", sql_execution_agent))
    workflow.add_node("final_response", traced_node("final_response", final_response_agent))

    workflow.set_entry_point("rewrite")

    workflow.add_conditional_edges(
        "rewrite",
        route_after_rewrite,
        {
            "select_tables": "select_tables",
            "final_response": "final_response",
        },
    )
    workflow.add_conditional_edges(
        "select_tables",
        route_after_table_selection,
        {
            "generate_sql": "generate_sql",
            "final_response": "final_response",
        },
    )
    workflow.add_edge("generate_sql", "validate_sql")
    workflow.add_conditional_edges(
        "validate_sql",
        route_after_validation,
        {
            "execute_sql": "execute_sql",
            "generate_sql": "generate_sql",
            "final_response": "final_response",
        },
    )
    workflow.add_edge("execute_sql", "final_response")
    workflow.add_edge("final_response", END)

    return workflow.compile()


def run_nl2sql(state: NL2SQLState) -> NL2SQLState:
    graph = build_graph()
    if not state.get("run_id"):
        state = {**state, "run_id": str(uuid4())}
    return graph.invoke(state)
