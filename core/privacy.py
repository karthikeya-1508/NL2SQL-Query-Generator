"""Demo role policy. Role selection is not authentication."""

from core.models import RiskReport, ValidationReport
from sqlglot import exp, parse_one
from sqlglot.errors import ParseError

ROLES = ("Administrator", "Doctor", "Billing staff", "General analyst")
SENSITIVE = {
    "patients": {"patient_id", "first_name", "last_name", "date_of_birth", "contact_number", "address", "insurance_number", "email"},
    "doctors": {"phone_number", "email"},
    "appointments": {"patient_id", "reason_for_visit"},
    "treatments": {"description"},
    "billing": {"patient_id"},
}
DIRECT_IDENTIFIERS = {"patient_id", "first_name", "last_name", "contact_number", "address", "insurance_number", "email", "patient_name"}
ALLOWED = {
    "Administrator": None,
    "Doctor": {"patients.patient_id", "patients.first_name", "patients.last_name", "patients.date_of_birth", "appointments.patient_id", "appointments.reason_for_visit", "treatments.description", "billing.patient_id"},
    "Billing staff": {"patients.patient_id", "patients.first_name", "patients.last_name", "patients.insurance_number", "billing.patient_id"},
    "General analyst": set(),
}


def classify_risk(report: ValidationReport, role: str, threshold: int) -> RiskReport:
    if role not in ALLOWED:
        return RiskReport(level="blocked", reasons=["Unknown demo role"], sensitive_fields=report.sensitive_fields, complexity=report.complexity)
    allowed = ALLOWED[role]
    denied = [field for field in report.sensitive_fields if allowed is not None and field not in allowed]
    if denied:
        return RiskReport(level="blocked", reasons=["Role cannot access: " + ", ".join(denied)], sensitive_fields=report.sensitive_fields, complexity=report.complexity)
    reasons = []
    if report.sensitive_fields:
        reasons.append("Sensitive fields require human approval")
    if report.complexity >= threshold:
        reasons.append("Query complexity exceeds approval threshold")
    return RiskReport(level="high" if reasons else "low", reasons=reasons, sensitive_fields=report.sensitive_fields, complexity=report.complexity)


def mask_results(rows: list[dict], role: str) -> list[dict]:
    """Mask policy numbers for billing demos while preserving analytic fields."""
    if role != "Billing staff":
        return rows
    return [
        {key: ("****" + str(value)[-4:] if "insurance_number" in key.lower() and value is not None else value)
         for key, value in row.items()}
        for row in rows
    ]


def remove_unrequested_sensitive_outputs(sql: str | None, question: str, role: str) -> str | None:
    """Discard extra sensitive projections added by a generator, never requested fields."""
    if not sql or role not in ALLOWED or ALLOWED[role] is None:
        return sql
    try:
        root = parse_one(sql, read="mysql")
    except (ParseError, ValueError):
        return sql
    if not isinstance(root, exp.Select):
        return sql
    aliases = {table.alias_or_name: table.name for table in root.find_all(exp.Table)}
    question = question.lower()
    keep = []
    for projection in root.expressions:
        removable = False
        if not projection.find(exp.AggFunc):
            for column in projection.find_all(exp.Column):
                table = aliases.get(column.table, column.table)
                if column.name not in SENSITIVE.get(table, set()):
                    continue
                patient_unrequested = table in {"patients", "appointments", "billing"} and "patient" not in question
                contact_unrequested = column.name in {"email", "phone_number", "contact_number", "address", "insurance_number"} and not any(term in question for term in ("email", "phone", "contact", "address", "insurance"))
                if patient_unrequested or contact_unrequested:
                    removable = True
        if not removable:
            keep.append(projection)
    if keep and len(keep) < len(root.expressions):
        root.set("expressions", keep)
        return root.sql(dialect="mysql")
    return sql
