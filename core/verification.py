"""Deterministic grounding checks for generated summaries."""

import re
from decimal import Decimal


def verify_summary(summary: str, rows: list[dict], row_count: int) -> tuple[str, str, list[str]]:
    if not rows:
        return "No matching records were found.", "verified", []
    supported_numbers = {str(row_count)}
    supported_entities = set()
    for row in rows:
        for value in row.values():
            if isinstance(value, (int, float, Decimal)):
                supported_numbers.add(str(value))
                if isinstance(value, Decimal):
                    supported_numbers.add(str(float(value)))
            elif isinstance(value, str):
                supported_entities.add(value.lower())
    claims = re.findall(r"(?<!\w)\d+(?:\.\d+)?(?!\w)", summary)
    unsupported = [number for number in claims if number not in supported_numbers]
    if unsupported:
        return f"Returned {row_count} row(s). See the result table for verified values.", "corrected", ["Unsupported numeric claims were removed"]
    # A conservative deterministic summary avoids introducing uncheckable names or facts.
    if summary and summary != f"Returned {row_count} row(s).":
        for quoted in re.findall(r"'([^']+)'", summary):
            if quoted.lower() not in supported_entities:
                return f"Returned {row_count} row(s). See the result table for verified values.", "corrected", ["Unsupported named entity was removed"]
    return summary, "verified", []
