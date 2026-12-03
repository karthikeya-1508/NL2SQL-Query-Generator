"""Minimal structured audit without patient result data or credentials."""

import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path

from core.config import get_settings
from core.models import WorkflowResponse

AUDIT_FILE = Path(__file__).resolve().parents[1] / "logs" / "workflow_audit.jsonl"


def record(response: WorkflowResponse, role: str) -> None:
    if not get_settings().audit_enabled:
        return
    AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "request_id": response.request_id,
        "role": role,
        "question_sha256": hashlib.sha256(response.original_question.encode("utf-8")).hexdigest(),
        "steps": [step["step"] for step in response.trace],
        "retrieved_context": response.retrieved_context,
        "sql": response.generated_sql if not response.risk.sensitive_fields else "[REDACTED: sensitive query]",
        "validation": response.validation.status,
        "risk": response.risk.level,
        "approval": response.approval.status,
        "execution": response.execution.status,
        "execution_time_ms": response.execution.execution_time_ms,
        "row_count": response.execution.rows_returned,
        "retry_count": response.retry_count,
        "verification": response.verification_status,
        "error_category": response.error_category,
        "tool_status": response.tool_status,
    }
    with AUDIT_FILE.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(event) + "\n")
