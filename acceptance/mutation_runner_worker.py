"""Persistent runner-worker adapter for the APS ``gherkin-mutator --runner-worker``.

Protocol (one JSON object per line on stdin, one JSON object per line on
stdout):

    request:  {"id": str, "feature_json": str, "generated_dir": str,
               "work_dir": str, "timeout": str}
    response: {"id": str, "outcome": "test_success" | "test_failure" |
               "infrastructure_error", "output": str, "error": str,
               "duration": int}

``feature_json`` is a path to a file holding the same IR shape
``gherkin-parser`` produces (and ``acceptance/generate_tests.py`` already
consumes), for a single mutated feature. ``work_dir`` is unique per mutation,
but ``generated_dir`` is shared across every concurrent worker, so generated
test modules are written under ``work_dir/generated`` instead (never under
the shared ``generated_dir``) to avoid concurrent workers clobbering each
other's generated modules.

This worker reuses the project's own generator and pytest runner rather than
reimplementing acceptance execution, so a mutated feature is exercised
exactly the way ``acceptance/run_acceptance.sh`` exercises a real one:
test_failure means the mutation was caught (killed); test_success means it
slipped through (survived).
"""

import json
import subprocess
import sys
import time
from pathlib import Path

from acceptance.generate_tests import generate


def handle(request):
    start = time.monotonic_ns()
    req_id = request.get("id", "")
    output = ""
    error = ""
    try:
        feature_path = Path(request["feature_json"])
        work_dir = Path(request["work_dir"])
        work_dir.mkdir(parents=True, exist_ok=True)
        generated_dir = work_dir / "generated"

        generate(str(feature_path.parent), str(generated_dir))

        result = subprocess.run(
            [sys.executable, "-m", "pytest", str(generated_dir), "-q"],
            capture_output=True,
            text=True,
        )
        outcome = "test_success" if result.returncode == 0 else "test_failure"
        output = result.stdout + result.stderr
    except Exception as exc:  # noqa: BLE001 - reported to the mutator, not raised
        outcome = "infrastructure_error"
        error = str(exc)

    duration = time.monotonic_ns() - start
    return {
        "id": req_id,
        "outcome": outcome,
        "output": output,
        "error": error,
        "duration": duration,
    }


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        request = json.loads(line)
        response = handle(request)
        sys.stdout.write(json.dumps(response) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
