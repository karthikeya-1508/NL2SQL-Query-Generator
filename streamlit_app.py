"""Streamlit interface for the shared healthcare analyst workflow."""

from datetime import date, datetime
from decimal import Decimal
from html import escape
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from core.db import get_live_schema
from core.models import WorkflowResponse
from core.privacy import ROLES
from core.workflow import execute_request, prepare_request


st.set_page_config(page_title="Healthcare Data Analyst", page_icon="🏥", layout="wide")

EXAMPLES = (
    "Find pending bills",
    "Count appointments by status",
    "Find total billed amount by payment status",
    "Show treatment details with cost greater than 5000",
)


def style() -> None:
    st.markdown("""
    <style>
    .stApp {background: linear-gradient(180deg,#f6fafc,#ffffff)}
    .block-container {max-width:1120px;padding-top:2rem}
    .hero {background:linear-gradient(115deg,#0b3558,#0e8a80);padding:2rem;border-radius:18px;color:#fff;margin-bottom:1.2rem}
    .hero h1 {color:#fff;margin:.1rem 0 .4rem;font-size:2.3rem}
    .hero p {color:#e0f1f0;margin:0}
    .question {background:#fff;border:1px solid #dbe8ee;border-left:4px solid #0e8a80;border-radius:12px;padding:.8rem 1rem;margin:1rem 0}
    .question small {color:#496b78;font-weight:700}
    .question p {color:#123649;margin:.3rem 0 0;font-size:1.08rem}
    [data-testid="stSidebar"] {background:#103c58}
    [data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] p,[data-testid="stSidebar"] label,
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {color:#f4fbff}
    [data-testid="stSidebar"] .stButton button {
        background:#f1f8fb;
        border:1px solid #c8dfe9;
        color:#123649;
        min-height:2.65rem;
        height:auto;
        text-align:left;
        white-space:normal;
    }
    [data-testid="stSidebar"] .stButton button * {color:#123649 !important}
    [data-testid="stSidebar"] .stButton button:hover {background:#d9f0ef;border-color:#75c5bc}
    [data-testid="stSidebar"] .stButton button:focus-visible {outline:3px solid #79d7cc}
    </style>
    """, unsafe_allow_html=True)


@st.cache_data(ttl=30, show_spinner=False)
def database_status() -> bool:
    try:
        return bool(get_live_schema())
    except Exception:
        return False


def queue_example(question: str) -> None:
    st.session_state.question_input = question
    st.session_state.pending_question = question


def prefill_clarification(question: str) -> None:
    st.session_state.question_input = question + " — "


def clear_history() -> None:
    st.session_state.history = []
    st.session_state.pending_question = None


def display_rows(rows: list[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(rows)
    for column in frame.columns:
        frame[column] = frame[column].map(
            lambda value: float(value) if isinstance(value, Decimal)
            else value.isoformat() if isinstance(value, (date, datetime)) else value
        )
    return frame


def show_response(response: WorkflowResponse, index: int) -> None:
    if response.error_category == "clarification":
        st.info(response.error)
        st.button("Add details to question", key=f"clarify-{response.request_id}", on_click=prefill_clarification, args=(response.original_question,))
        return
    if response.error:
        st.error(response.error)
        st.caption(f"Error category: {response.error_category or 'workflow'}")
    if response.approval.status == "pending":
        st.warning("Approval required. No database query has run.")
        st.write("**Interpreted request:**", response.interpreted_request)
        st.write("**Risk:**", response.risk.level.title(), "· **Complexity:**", response.risk.complexity)
        st.write("**Reasons:**", "; ".join(response.risk.reasons))
        if response.risk.sensitive_fields:
            st.write("**Sensitive fields:**", ", ".join(response.risk.sensitive_fields))
        st.code(response.generated_sql or "", language="sql")
        reason = st.text_input("Optional rejection reason", key=f"reason-{response.request_id}")
        approve, reject = st.columns(2)
        if approve.button("Approve and run", key=f"approve-{response.request_id}", type="primary", width="stretch"):
            st.session_state.history[index]["response"] = execute_request(response, st.session_state.role, decision="approve")
            st.rerun()
        if reject.button("Reject", key=f"reject-{response.request_id}", width="stretch"):
            st.session_state.history[index]["response"] = execute_request(response, st.session_state.role, decision="reject", reason=reason)
            st.rerun()
        return
    if response.approval.status == "rejected":
        st.info(response.summary)
        return
    if response.execution.status == "success":
        st.success(response.summary)
        a, b, c = st.columns(3)
        a.metric("Rows returned", response.execution.rows_returned)
        b.metric("Execution", f"{response.execution.execution_time_ms} ms")
        c.metric("Verification", response.verification_status.title())
        if response.results:
            frame = display_rows(response.results)
            st.dataframe(frame, width="stretch", hide_index=True)
            numeric = [column for column in frame if pd.api.types.is_numeric_dtype(frame[column])]
            categories = [column for column in frame if column not in numeric]
            if numeric and categories and 1 < len(frame) <= 30:
                with st.expander("Visualize results"):
                    st.bar_chart(frame.set_index(categories[0])[numeric[0]])
            st.download_button("Download CSV", frame.to_csv(index=False).encode("utf-8"), file_name=f"results-{response.request_id[:8]}.csv", mime="text/csv", key=f"csv-{response.request_id}")
        for insight in response.insights:
            st.write("•", insight)
    for warning in response.warnings:
        st.warning(warning)
    if response.generated_sql:
        with st.expander("Generated SQL"):
            st.code(response.generated_sql, language="sql")
    if response.plan_summary or response.trace:
        with st.expander("Knowledge, safety and agent trace"):
            if response.plan_summary:
                st.write("**Plan:**", " → ".join(response.plan_summary))
            if response.retrieved_context:
                st.write("**Knowledge references:**", ", ".join(response.retrieved_context))
            st.write("**Validation:**", response.validation.status.title(), "· **Risk:**", response.risk.level.title())
            st.write("**Approval:**", response.approval.status.replace("_", " ").title(), "· **Confidence:**", f"{response.confidence_score:.0%}")
            if response.tool_status:
                st.write("**Terminology tool:**", response.tool_status)
            for step in response.trace:
                st.caption(f"{step['step'].replace('_', ' ').title()}: {step['detail']}")
    st.download_button("Download structured response (JSON)", response.model_dump_json(indent=2), file_name=f"response-{response.request_id[:8]}.json", mime="application/json", key=f"json-{response.request_id}")


def main() -> None:
    style()
    st.session_state.setdefault("history", [])
    st.session_state.setdefault("question_input", "")
    st.session_state.setdefault("pending_question", None)
    with st.sidebar:
        st.title("🏥 NL2SQL")
        st.caption("Hospital management database")
        st.caption("● Database connected" if database_status() else "○ Database unavailable")
        st.selectbox("Demo role (not authentication)", ROLES, index=3, key="role")
        st.button("Clear query history", on_click=clear_history, width="stretch")
        st.divider()
        st.write("**Try an example**")
        st.caption("Click to run immediately")
        for index, example in enumerate(EXAMPLES):
            st.button(example, key=f"example-{index}", on_click=queue_example, args=(example,), width="stretch")
        st.caption("Approval demo: select Billing staff first")
        st.button("Show pending bills with patient names", key="sensitive-example", on_click=queue_example, args=("Show pending bills with patient names",), width="stretch")
        st.divider()
        report_file = Path(__file__).parent / "evaluation" / "report.json"
        if report_file.exists():
            with st.expander("Offline evaluation dashboard"):
                report = json.loads(report_file.read_text(encoding="utf-8"))
                st.caption(f"{report['case_count']} curated reference cases; no LLM or live database scoring")
                for metric, value in report["metrics"].items():
                    if value is not None:
                        st.write(metric.replace("_", " ").title(), value)
    example_question = st.session_state.pop("pending_question", None)
    st.markdown('<div class="hero"><h1>Healthcare Data Analyst</h1><p>Ask a hospital business question. Review its evidence, safety checks and results.</p></div>', unsafe_allow_html=True)
    with st.form("question-form", clear_on_submit=True):
        question = st.text_area("What would you like to know?", key="question_input", placeholder="e.g. Count appointments by status", height=95)
        submitted = st.form_submit_button("Ask the database", type="primary", width="stretch")
    requested = example_question or (question if submitted else None)
    if requested is not None:
        if not requested.strip():
            st.warning("Enter a question first.")
        else:
            with st.spinner("Understanding request, retrieving knowledge and validating SQL…"):
                response = prepare_request(requested, st.session_state.role)
            st.session_state.history.append({"question": requested, "response": response})
    for index in range(len(st.session_state.history) - 1, -1, -1):
        item = st.session_state.history[index]
        st.markdown(f'<div class="question"><small>YOUR QUESTION</small><p>{escape(item["question"])}</p></div>', unsafe_allow_html=True)
        show_response(item["response"], index)
        st.divider()


if __name__ == "__main__":
    main()
