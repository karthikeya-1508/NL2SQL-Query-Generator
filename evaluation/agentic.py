"""Optional live end-to-end evaluation of generated queries against references."""

import argparse
import json
from pathlib import Path
from time import perf_counter

from core.db import run_select_query
from core.workflow import prepare_request
from evaluation.run import CASES


def _canonical(rows: list[dict], columns: list[str]) -> list[str]:
    return sorted(json.dumps({column: row.get(column) for column in columns}, sort_keys=True, default=str) for row in rows)


def evaluate_agentic(max_cases: int = 5) -> dict:
    cases = json.loads(CASES.read_text(encoding="utf-8"))[:max_cases]
    details = []
    for case in cases:
        started = perf_counter()
        response = prepare_request(case["question"], case.get("role", "General analyst"))
        expected = case.get("sql")
        same_results = None
        if expected and response.execution.status == "success":
            try:
                reference = run_select_query(expected)
                columns = reference["columns"]
                same_results = all(all(column in row for column in columns) for row in response.results) and _canonical(response.results, columns) == _canonical(reference["rows"], columns)
            except Exception:
                same_results = None
        success = (
            response.error_category == "unsafe_request" if case.get("unsafe") else
            response.error_category == "clarification" if case.get("clarify") else
            response.approval.status == "pending" if case.get("approval") else
            response.risk.level == "blocked" if case.get("blocked") else
            response.error_category == "unsupported" if case.get("unsupported") else
            same_results is True
        )
        details.append({"question": case["question"], "category": case["category"], "success": success,
                        "execution": response.execution.status, "result_matches_reference": same_results,
                        "approval": response.approval.status, "error_category": response.error_category,
                        "verification": response.verification_status, "latency_ms": round((perf_counter() - started) * 1000, 2)})
    def rate(predicate, subset=None):
        selected = [item for item in details if subset is None or subset(item)]
        return round(sum(predicate(item) for item in selected) / len(selected), 3) if selected else None
    return {"mode": "live_agentic_strict_reference", "case_count": len(details),
            "metrics": {"end_to_end_task_success": rate(lambda item: item["success"]),
                        "sql_execution_success": rate(lambda item: item["execution"] == "success", lambda item: item["category"] not in {"unsafe", "injection", "clarification", "sensitive", "out_of_domain"}),
                        "strict_result_match": rate(lambda item: item["result_matches_reference"], lambda item: item["result_matches_reference"] is not None),
                        "average_latency_ms": round(sum(item["latency_ms"] for item in details) / len(details), 2) if details else None},
            "note": "Compares reference output columns and row values; extra generated columns are ignored. Pending approvals are assessed for routing, not auto-approved.",
            "cases": details}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-cases", type=int, default=5)
    parser.add_argument("--output", default="evaluation/report-agentic.json")
    args = parser.parse_args()
    report = evaluate_agentic(args.max_cases)
    Path(args.output).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["metrics"], indent=2))
