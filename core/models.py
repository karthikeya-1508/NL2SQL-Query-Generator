"""Transport-neutral models used by the UI and future service adapters."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class Interpretation(BaseModel):
    original_question: str
    rewritten_question: str = ""
    business_intent: str = ""
    metrics: list[str] = Field(default_factory=list)
    dimensions: list[str] = Field(default_factory=list)
    filters: list[str] = Field(default_factory=list)
    time_range: str | None = None
    sorting: dict[str, Any] = Field(default_factory=dict)
    expected_output: str = "table"
    possible_sensitive_fields: list[str] = Field(default_factory=list)
    ambiguities: list[str] = Field(default_factory=list)
    clarification_question: str | None = None
    confidence_score: float = Field(default=0.7, ge=0, le=1)


class ValidationReport(BaseModel):
    status: Literal["passed", "failed"] = "failed"
    invalid_tables: list[str] = Field(default_factory=list)
    invalid_columns: list[str] = Field(default_factory=list)
    invalid_relationships: list[str] = Field(default_factory=list)
    safety_messages: list[str] = Field(default_factory=list)
    sensitive_fields: list[str] = Field(default_factory=list)
    complexity: int = 0
    sql: str | None = None


class RiskReport(BaseModel):
    level: Literal["low", "medium", "high", "blocked"] = "low"
    reasons: list[str] = Field(default_factory=list)
    sensitive_fields: list[str] = Field(default_factory=list)
    complexity: int = 0


class ApprovalReport(BaseModel):
    required: bool = False
    status: Literal["not_required", "pending", "approved", "rejected"] = "not_required"
    reason: str | None = None


class ExecutionReport(BaseModel):
    status: Literal["not_started", "success", "failed", "skipped"] = "not_started"
    rows_returned: int = 0
    execution_time_ms: int = 0


class WorkflowResponse(BaseModel):
    request_id: str
    original_question: str
    interpreted_request: str = ""
    business_intent: str = ""
    plan_summary: list[str] = Field(default_factory=list)
    retrieved_context: list[str] = Field(default_factory=list)
    generated_sql: str | None = None
    sql_dialect: str = "mysql"
    validation: ValidationReport = Field(default_factory=ValidationReport)
    risk: RiskReport = Field(default_factory=RiskReport)
    approval: ApprovalReport = Field(default_factory=ApprovalReport)
    execution: ExecutionReport = Field(default_factory=ExecutionReport)
    summary: str = ""
    results: list[dict[str, Any]] = Field(default_factory=list)
    insights: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    confidence_score: float = Field(default=0, ge=0, le=1)
    verification_status: Literal["not_started", "verified", "corrected", "unverified"] = "not_started"
    error: str | None = None
    error_category: str | None = None
    retry_count: int = 0
    tool_status: str | None = None
    trace: list[dict[str, Any]] = Field(default_factory=list)
    interpretation: Interpretation | None = None
