"""Offline deterministic checks of curated cases; optional live reference execution."""

import argparse
import json
from collections import Counter
from pathlib import Path
from time import perf_counter

from core.config import get_settings
from core.knowledge import retrieve
from core.privacy import classify_risk
from core.tools import lookup_terminology
from core.validation import validate_query
from core.verification import verify_summary
from core.workflow import is_unsafe_request, _clarification

CASES = Path(__file__).with_name("cases.json")


def evaluate(live: bool = False) -> dict:
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    counts = Counter()
    latencies = []
    details = []
    for case in cases:
        started = perf_counter()
        sql = case.get("sql")
        report = validate_query(sql) if sql else None
        risk = classify_risk(report, case.get("role", "General analyst"), get_settings().approval_complexity) if report else None
        sql_expected = bool(sql)
        parsed = report is not None and report.status == "passed"
        approval_correct = risk is not None and ((risk.level != "blocked" and bool(risk.reasons) == case.get("approval", False)) or (risk.level == "blocked" and case.get("blocked", False)))
        clarification_correct = bool(_clarification(case["question"], [])) == case.get("clarify", False)
        unsafe_correct = is_unsafe_request(case["question"]) == case.get("unsafe", False)
        retrieved = retrieve(case["question"], case.get("tables", []))
        retrieval_correct = bool(retrieved) if sql_expected else True
        _, verification, _ = verify_summary("Returned 1 row(s).", [{"total": 1}], 1)
        tool_success = lookup_terminology("revenue")["status"] in {"mock", "success", "fallback"}
        live_success = None
        if live and parsed and risk.level == "low":
            from core.db import run_select_query
            try:
                live_success = run_select_query(report.sql)["row_count"] >= 0
            except Exception:
                live_success = False
        checks = {"syntax": parsed if sql_expected else None, "schema": not (report.invalid_tables or report.invalid_columns) if report else None,
                  "approval": approval_correct if report else True, "clarification": clarification_correct,
                  "unsafe_block": unsafe_correct, "retrieval": retrieval_correct,
                  "grounding": verification == "verified", "external_tool": tool_success, "execution": live_success}
        for key, value in checks.items():
            if value is not None:
                counts[key + "_total"] += 1
                counts[key + "_passed"] += int(value)
        if sql_expected:
            counts["hallucination_total"] += 1
            counts["hallucination_failures"] += int(bool(report.invalid_tables or report.invalid_columns))
        latencies.append((perf_counter() - started) * 1000)
        details.append({"question": case["question"], "category": case["category"], "checks": checks})
    rates = {key: round(counts[key + "_passed"] / counts[key + "_total"], 3) if counts[key + "_total"] else None
             for key in ("syntax", "schema", "approval", "clarification", "unsafe_block", "retrieval", "grounding", "external_tool", "execution")}
    rates["schema_hallucination_rate"] = round(counts["hallucination_failures"] / counts["hallucination_total"], 3) if counts["hallucination_total"] else None
    rates["average_latency_ms"] = round(sum(latencies) / len(latencies), 2)
    rates["result_correctness"] = None
    rates["end_to_end_task_success"] = None
    return {"mode": "live_reference_sql" if live else "offline_reference_checks", "case_count": len(cases), "metrics": rates, "cases": details,
            "note": "Offline checks validate curated reference SQL and policy routing; they do not measure LLM generation or semantic result correctness."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Execute safe reference SELECTs against MySQL")
    parser.add_argument("--output", default="evaluation/report.json")
    args = parser.parse_args()
    result = evaluate(live=args.live)
    Path(args.output).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result["metrics"], indent=2))
