"""One-time redaction of historical agent trace payloads."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from core.tracing import TRACE_FILE, sanitize


def main() -> None:
    if not TRACE_FILE.exists():
        print("No legacy trace exists")
        return
    count = 0
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=TRACE_FILE.parent, prefix="trace-redacted-", suffix=".jsonl", delete=False) as temporary:
        temporary_path = Path(temporary.name)
        try:
            with TRACE_FILE.open("r", encoding="utf-8") as source:
                for line in source:
                    if line.strip():
                        event = json.loads(line)
                        temporary.write(json.dumps(sanitize(event), default=str) + "\n")
                        count += 1
        except Exception:
            temporary_path.unlink(missing_ok=True)
            raise
    os.replace(temporary_path, TRACE_FILE)
    print(f"Redacted sensitive payload fields in {count} legacy trace events")


if __name__ == "__main__":
    main()
