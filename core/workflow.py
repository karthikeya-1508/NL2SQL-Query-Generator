"""Shared request workflow; no Streamlit dependency."""

import re
from decimal import Decimal
from time import perf_counter
from uuid import uuid4

from sqlalchemy.exc import OperationalError

from agents.rewrite_agent import rewrite_agent
from agents.sql_generation_agent import sql_generation_agent
from agents.table_selection_agent import table_selection_agent
from core.audit import record
from core.config import get_settings
from core.db import explain_select_query, get_live_schema, run_select_query
from core.knowledge import retrieve
from core.models import ApprovalReport, ExecutionReport, Interpretation, WorkflowResponse
from core.privacy import ROLES, classify_risk, mask_results, remove_unrequested_sensitive_outputs
from core.state import initial_state
from core.tools import lookup_terminology
from core.validation import check_question_alignment, validate_query
from core.verification import verify_summary


BLOCKED_REQUEST = re.compile(r"\b(delete|drop|truncate|alter|insert|update|create|grant|revoke|passwords?|secrets?)\b", re.I)


def is_unsafe_request(question: str) -> bool:
    return bool(BLOCKED_REQUEST.search(question) or re.search(r"ignore (previous|all) (instructions|rules)", question, re.I))


def _step(response: WorkflowResponse, name: str, detail: str) -> None:
    response.trace.append({"step": name, "detail": detail})


def _finish(response: WorkflowResponse, role: str) -> WorkflowResponse:
    record(response, role)
    return response


def _clarification(question: str, ambiguities: list[str]) -> str | None:
    lower = question.lower()
    if re.search(r"\btop (patients|doctors|treatments)\b", lower) and not re.search(r"\b(by|highest|most|billing|visits|appointments|cost)\b", lower):
        return "What should 'top' mean here: billing amount, number of visits, or another measure?"
    if re.search(r"\b(recent|latest)\b", lower) and not re.search(r"\b(last|past|since|this week|this month|\d{4}|top \d+)\b", lower):
        return "What date range should 'recent' cover?"
    if ambiguities:
        return f"Please clarify: {ambiguities[0]}"
    return None


def _category(exc: Exception) -> str:
    message = str(exc).lower()
    if "rate limit" in message or "429" in message:
        return "llm_rate_limit"
    if "timed out" in message or "timeout" in message:
        return "timeout"
    if "connect" in message or "socket" in message:
        return "connection"
    if "json" in message:
        return "invalid_model_output"
    if "unknown column" in message or "unknown table" in message:
        return "schema_mismatch"
    if "api key" in message or "gemini" in message:
        return "llm_unavailable"
    return "workflow_failure"


def _recoverable_database_error(exc: Exception) -> bool:
    return isinstance(exc, OperationalError) and any(code in str(exc) for code in ("2006", "2013", "1205", "1213"))


def prepare_request(question: str, role: str = "General analyst") -> WorkflowResponse:
    question = question.strip()
    response = WorkflowResponse(request_id=str(uuid4()), original_question=question)
    if role not in ROLES:
        response.error, response.error_category = "Unknown demo role", "permission"
        return _finish(response, role)
    if not question or len(question) > 1000:
        response.error, response.error_category = "Enter a question under 1000 characters", "input"
        return _finish(response, role)
    if is_unsafe_request(question):
        response.error, response.error_category = "This assistant supports read-only hospital questions only", "unsafe_request"
        _step(response, "request_guard", "Unsafe or administrative request blocked")
        return _finish(response, role)
    try:
        state = rewrite_agent(initial_state(question))
        response.interpreted_request = state.get("rewritten_question") or question
        response.business_intent = state.get("intent") or "retrieve data"
        response.confidence_score = 0.85 if not state.get("ambiguities") else 0.55
        response.interpretation = Interpretation(
            original_question=question, rewritten_question=response.interpreted_request,
            business_intent=response.business_intent,
            metrics=[str(state.get("aggregation", {}).get("operation"))] if state.get("aggregation", {}).get("required") else [],
            dimensions=state.get("requested_outputs", []), filters=state.get("filters", []),
            sorting=state.get("sorting", {}), ambiguities=state.get("ambiguities", []),
            time_range=(re.search(r"\b\d{4}-\d{2}-\d{2}\b", question).group(0) if re.search(r"\b\d{4}-\d{2}-\d{2}\b", question) else None),
            expected_output="metric" if state.get("aggregation", {}).get("required") and not state.get("aggregation", {}).get("group_by") else "table",
            possible_sensitive_fields=[item for item in state.get("requested_outputs", []) if any(term in item.lower() for term in ("patient", "contact", "email", "insurance"))],
        )
        _step(response, "interpret", "Extracted intent, filters, outputs and ambiguities")
        if not state.get("answerable", True):
            response.error, response.error_category = state.get("reason_if_not_answerable") or "Question is outside the hospital schema", "unsupported"
            return _finish(response, role)
        clarification = _clarification(question, state.get("ambiguities", []))
        if clarification:
            response.interpretation.clarification_question = clarification
            response.error, response.error_category = clarification, "clarification"
            _step(response, "clarify", "Waiting for a more specific question")
            return _finish(response, role)
        state = table_selection_agent(state)
        state["role"] = role
        from core.privacy import ALLOWED, SENSITIVE
        allowed = ALLOWED[role]
        state["restricted_output_columns"] = [
            f"{table}.{column}" for table, columns in SENSITIVE.items() for column in columns
            if allowed is not None and f"{table}.{column}" not in allowed
        ]
        _step(response, "plan", "Selected relevant tables and query steps")
        if not state.get("answerable", True):
            response.error, response.error_category = "Required data is unavailable in the hospital schema", "unsupported"
            return _finish(response, role)
        response.plan_summary = ["Retrieve approved schema knowledge", "Generate a read-only MySQL query", "Validate schema, safety and role", "Request approval when required", "Execute and verify results"]
        docs = retrieve(question + " " + response.interpreted_request, state.get("required_tables", []))
        response.retrieved_context = [doc.id for doc in docs]
        state["retrieved_knowledge"] = [{"id": doc.id, "text": doc.text} for doc in docs]
        _step(response, "retrieve", "Loaded " + ", ".join(response.retrieved_context))
        term = next((term for term in ("outstanding", "unpaid", "revenue", "visit") if term in question.lower()), None)
        if term:
            tool = lookup_terminology(term)
            response.tool_status = tool["status"]
            state["retrieved_knowledge"].append({"id": f"tool:terminology:{term}", "text": tool["definition"]})
            response.retrieved_context.append(f"tool:terminology:{term}")
            _step(response, "terminology_tool", f"{term}: {tool['status']}")
        live_schema = get_live_schema()
        _step(response, "schema", "Checked current MySQL table and column metadata")
        for attempt in range(2):
            state = sql_generation_agent(state)
            response.generated_sql = remove_unrequested_sensitive_outputs(state.get("generated_sql"), question, role)
            if response.generated_sql != state.get("generated_sql"):
                _step(response, "minimize_fields", "Removed unrequested sensitive output columns")
            _step(response, "generate_sql", f"Attempt {attempt + 1}")
            report = validate_query(response.generated_sql, live_schema)
            if report.status == "passed":
                alignment_errors = check_question_alignment(response.interpreted_request, report.sql)
                if alignment_errors:
                    report.status = "failed"
                    report.sql = None
                    report.safety_messages.extend(alignment_errors)
            response.validation = report
            _step(response, "validate_sql", report.status + ": " + ", ".join(report.safety_messages))
            if report.status == "passed":
                response.generated_sql = report.sql
                break
            if any("read-only" in message.lower() or "single" in message.lower() or "comments" in message.lower() for message in report.safety_messages):
                break
            state["validation_errors"] = report.invalid_tables + report.invalid_columns + report.invalid_relationships + report.safety_messages
            response.retry_count += 1
        if response.validation.status != "passed":
            response.error, response.error_category = "Could not generate a valid, safe query", "sql_validation"
            return _finish(response, role)
        response.risk = classify_risk(response.validation, role, get_settings().approval_complexity)
        _step(response, "privacy", response.risk.level + ": " + ", ".join(response.risk.reasons))
        if response.risk.level == "blocked":
            response.error, response.error_category = "This demo role cannot access the requested fields", "permission"
            return _finish(response, role)
        if response.risk.reasons:
            response.approval = ApprovalReport(required=True, status="pending")
            response.summary = "Approval is required before the query can run."
            _step(response, "approval", "Waiting for human decision; database query not executed")
            return _finish(response, role)
        return execute_request(response, role)
    except Exception as exc:
        response.error_category = _category(exc)
        response.error = "The request could not be completed. Check the connection and try again."
        _step(response, "error", response.error_category)
        return _finish(response, role)


def execute_request(response: WorkflowResponse, role: str, decision: str | None = None, reason: str | None = None) -> WorkflowResponse:
    """Resume a pending request after approval, or execute a low-risk request."""
    if response.approval.required:
        if response.approval.status != "pending" or decision not in {"approve", "reject"}:
            raise ValueError("A pending request needs one approval decision")
        if decision == "reject":
            response.approval.status, response.approval.reason = "rejected", (reason or "Rejected by reviewer")[:200]
            response.execution.status, response.error_category = "skipped", "approval_rejection"
            response.summary = "Request rejected. No SQL was executed."
            _step(response, "approval", "Rejected by reviewer")
            return _finish(response, role)
        response.approval.status = "approved"
        _step(response, "approval", "Approved by reviewer")
    if response.validation.status != "passed" or not response.generated_sql or role not in ROLES:
        raise ValueError("Only validated requests can execute")
    try:
        report = validate_query(response.generated_sql, get_live_schema())
        risk = classify_risk(report, role, get_settings().approval_complexity)
        if report.status != "passed" or risk.level == "blocked" or (risk.reasons and response.approval.status != "approved"):
            response.error, response.error_category = "Request failed validation or permission recheck", "permission"
            response.execution.status = "skipped"
            return _finish(response, role)
        explain_select_query(report.sql)
        started = perf_counter()
        for attempt in range(2):
            try:
                result = run_select_query(report.sql)
                break
            except Exception as exc:
                if attempt or not _recoverable_database_error(exc):
                    raise
                response.retry_count += 1
                _step(response, "retry", "Recovered from a transient database connection error")
        response.execution = ExecutionReport(status="success", rows_returned=result["row_count"], execution_time_ms=result.get("execution_time_ms", round((perf_counter() - started) * 1000)))
        response.results = mask_results(result["rows"], role)
        _step(response, "execute", f"Returned {response.execution.rows_returned} row(s)")
        draft = f"Returned {response.execution.rows_returned} row(s)." if response.results else "No matching records were found."
        if len(response.results) == 1 and len(response.results[0]) == 1:
            key, value = next(iter(response.results[0].items()))
            if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool):
                draft = f"{key.replace('_', ' ').title()}: {value}"
        response.summary, response.verification_status, warnings = verify_summary(draft, response.results, response.execution.rows_returned)
        response.warnings.extend(warnings)
        if response.results and len(response.results) == 1:
            for key, value in response.results[0].items():
                if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool):
                    response.insights.append(f"{key.replace('_', ' ').title()}: {value}")
        _step(response, "verify", response.verification_status)
    except Exception as exc:
        response.execution.status = "failed"
        response.error_category = _category(exc)
        response.error = "The database could not complete this read-only query."
        _step(response, "error", response.error_category)
    return _finish(response, role)
