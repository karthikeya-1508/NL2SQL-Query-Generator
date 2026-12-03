"""Terminology lookup tool with an offline mock and an optional HTTP adapter."""

import os
import time

import requests

from core.config import get_settings


MOCK_TERMS = {
    "outstanding": "Pending billing records",
    "unpaid": "Pending or Failed billing records",
    "revenue": "Total paid billing amount",
    "visit": "Appointment record",
}


def lookup_terminology(term: str) -> dict[str, str]:
    if not term or len(term) > 80 or not term.replace(" ", "").isalpha():
        raise ValueError("Terminology input must be alphabetic and at most 80 characters")
    term = term.strip().lower()
    fallback = {"status": "mock", "term": term, "definition": MOCK_TERMS.get(term, "No approved definition available")}
    if get_settings().tool_mode != "http":
        return fallback
    url = os.getenv("NL2SQL_TERMINOLOGY_URL", "")
    if not url.startswith("https://"):
        return {**fallback, "status": "fallback"}
    for attempt in range(2):
        try:
            response = requests.get(url, params={"term": term}, timeout=2)
            response.raise_for_status()
            definition = response.json().get("definition")
            if isinstance(definition, str) and definition:
                return {"status": "success", "term": term, "definition": definition[:500]}
        except (requests.RequestException, ValueError, TypeError):
            if attempt == 0:
                time.sleep(0.1)
    return {**fallback, "status": "fallback"}
