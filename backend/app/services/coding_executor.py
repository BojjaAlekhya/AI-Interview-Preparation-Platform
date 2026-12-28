import json
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List

FORBIDDEN_PYTHON_PATTERNS = [
    "import os", "from os", "import sys", "from sys", "import subprocess",
    "from subprocess", "import socket", "import shutil", "import pathlib",
    "__import__", "open(", "eval(", "exec(",
]

FORBIDDEN_SQL_KEYWORDS = [
    "drop ", "alter ", "truncate ", "attach ", "detach ", "pragma ",
    "insert ", "update ", "delete ", "create ", "replace ",
]


def execute_python_problem(
    code: str,
    function_name: str,
    test_cases: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Execute user Python function in an isolated subprocess with timeout and test validation."""
    lowered = code.lower()
    for pattern in FORBIDDEN_PYTHON_PATTERNS:
        if pattern in lowered:
            return {
                "passed_tests": 0,
                "total_tests": len(test_cases),
                "score": 0.0,
                "status": "error",
                "results": [
                    {
                        "name": "Security Check",
                        "passed": False,
                        "is_hidden": False,
                        "input_display": "-",
                        "expected_display": "Safe pure-Python solution",
                        "actual_display": f"Disallowed statement detected: {pattern}",
                        "error": f"Use of '{pattern}' is restricted in the coding sandbox.",
                    }
                ],
            }

    runner_script = """
import json
import sys

payload = json.loads(sys.stdin.read())
user_code = payload["code"]
func_name = payload["function_name"]
test_cases = payload["test_cases"]

namespace = {}
try:
    exec(compile(user_code, "<solution>", "exec"), namespace)
except Exception as exc:
    print(json.dumps({"compile_error": f"{type(exc).__name__}: {exc}"}))
    sys.exit(0)

if func_name not in namespace or not callable(namespace[func_name]):
    print(json.dumps({"compile_error": f"Function '{func_name}' not defined."}))
    sys.exit(0)

fn = namespace[func_name]
results = []
for tc in test_cases:
    args = tc.get("input_args", [])
    expected = tc.get("expected")
    is_hidden = bool(tc.get("is_hidden", False))
    name = tc.get("name", "Test Case")
    try:
        actual = fn(*args)
        passed = actual == expected
        results.append({
            "name": name,
            "passed": bool(passed),
            "is_hidden": is_hidden,
            "input_display": "Hidden" if is_hidden else json.dumps(args),
            "expected_display": "Hidden" if is_hidden else json.dumps(expected),
            "actual_display": ("Passed" if passed else "Failed") if is_hidden else json.dumps(actual),
            "error": None,
        })
    except Exception as exc:
        results.append({
            "name": name,
            "passed": False,
            "is_hidden": is_hidden,
            "input_display": "Hidden" if is_hidden else json.dumps(args),
            "expected_display": "Hidden" if is_hidden else json.dumps(expected),
            "actual_display": "Runtime Error",
            "error": f"{type(exc).__name__}: {exc}",
        })

print(json.dumps({"results": results}))
"""

    payload = json.dumps(
        {
            "code": code,
            "function_name": function_name,
            "test_cases": test_cases,
        }
    )

    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tmp:
        tmp.write(runner_script)
        tmp_path = Path(tmp.name)

    try:
        proc = subprocess.run(
            [sys.executable, "-I", str(tmp_path)],
            input=payload,
            capture_output=True,
            text=True,
            timeout=4,
        )
        if proc.returncode != 0:
            err_msg = (proc.stderr or "Execution failed").strip()
            return {
                "passed_tests": 0,
                "total_tests": len(test_cases),
                "score": 0.0,
                "status": "error",
                "results": [
                    {
                        "name": "Execution",
                        "passed": False,
                        "is_hidden": False,
                        "input_display": "-",
                        "expected_display": "-",
                        "actual_display": "Execution Error",
                        "error": err_msg[:400],
                    }
                ],
            }
        data = json.loads(proc.stdout.strip() or "{}")
    except subprocess.TimeoutExpired:
        return {
            "passed_tests": 0,
            "total_tests": len(test_cases),
            "score": 0.0,
            "status": "error",
            "results": [
                {
                    "name": "Timeout",
                    "passed": False,
                    "is_hidden": False,
                    "input_display": "-",
                    "expected_display": "Execution under 4s",
                    "actual_display": "Time Limit Exceeded",
                    "error": "Your code exceeded the 4-second execution limit.",
                }
            ],
        }
    finally:
        try:
            tmp_path.unlink()
        except Exception:
            pass

    if "compile_error" in data:
        return {
            "passed_tests": 0,
            "total_tests": len(test_cases),
            "score": 0.0,
            "status": "error",
            "results": [
                {
                    "name": "Syntax / Definition Check",
                    "passed": False,
                    "is_hidden": False,
                    "input_display": "-",
                    "expected_display": f"Valid function {function_name}",
                    "actual_display": data["compile_error"],
                    "error": data["compile_error"],
                }
            ],
        }

    results = data.get("results", [])
    total = len(results)
    passed = sum(1 for r in results if r.get("passed"))
    score = round((passed / max(1, total)) * 100.0, 2)
    status = "passed" if passed == total and total > 0 else ("partial" if passed > 0 else "failed")
    return {
        "passed_tests": passed,
        "total_tests": total,
        "score": score,
        "status": status,
        "results": results,
    }


def execute_sql_problem(
    query: str,
    schema_sql: str,
    test_cases: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Execute user SQL SELECT query against an isolated in-memory SQLite schema."""
    cleaned = query.strip().rstrip(";")
    lowered = f" {cleaned.lower()} "
    if not (cleaned.lower().startswith("select") or cleaned.lower().startswith("with")):
        return {
            "passed_tests": 0,
            "total_tests": len(test_cases),
            "score": 0.0,
            "status": "error",
            "results": [
                {
                    "name": "SQL Validation",
                    "passed": False,
                    "is_hidden": False,
                    "input_display": "SQL Query",
                    "expected_display": "Read-only SELECT / WITH query",
                    "actual_display": "Invalid query type",
                    "error": "Only SELECT or WITH queries are permitted in SQL practice.",
                }
            ],
        }

    for kw in FORBIDDEN_SQL_KEYWORDS:
        if kw in lowered:
            return {
                "passed_tests": 0,
                "total_tests": len(test_cases),
                "score": 0.0,
                "status": "error",
                "results": [
                    {
                        "name": "SQL Security Check",
                        "passed": False,
                        "is_hidden": False,
                        "input_display": "SQL Query",
                        "expected_display": "Read-only query",
                        "actual_display": f"Disallowed keyword: {kw.strip()}",
                        "error": f"Keyword '{kw.strip().upper()}' is not allowed.",
                    }
                ],
            }

    results: List[Dict[str, Any]] = []
    for tc in test_cases:
        name = tc.get("name", "SQL Verification")
        tc_schema = tc.get("schema_sql") or schema_sql
        expected_rows = tc.get("expected_rows", [])
        order_matters = bool(tc.get("order_matters", False))
        is_hidden = bool(tc.get("is_hidden", False))

        conn = sqlite3.connect(":memory:")
        try:
            conn.executescript(tc_schema)
            cursor = conn.execute(cleaned)
            actual_rows = [list(row) for row in cursor.fetchall()]

            if order_matters:
                passed = actual_rows == expected_rows
            else:
                passed = sorted(actual_rows, key=lambda r: [str(x) for x in r]) == sorted(
                    expected_rows, key=lambda r: [str(x) for x in r]
                )

            results.append(
                {
                    "name": name,
                    "passed": passed,
                    "is_hidden": is_hidden,
                    "input_display": "Hidden Dataset" if is_hidden else "Seeded Tables",
                    "expected_display": "Hidden" if is_hidden else json.dumps(expected_rows),
                    "actual_display": ("Matched" if passed else "Mismatch") if is_hidden else json.dumps(actual_rows),
                    "error": None,
                }
            )
        except Exception as exc:
            results.append(
                {
                    "name": name,
                    "passed": False,
                    "is_hidden": is_hidden,
                    "input_display": "Hidden Dataset" if is_hidden else "Seeded Tables",
                    "expected_display": "Hidden" if is_hidden else json.dumps(expected_rows),
                    "actual_display": "SQL Error",
                    "error": str(exc),
                }
            )
        finally:
            conn.close()

    total = len(results)
    passed = sum(1 for r in results if r.get("passed"))
    score = round((passed / max(1, total)) * 100.0, 2)
    status = "passed" if passed == total and total > 0 else ("partial" if passed > 0 else "failed")
    return {
        "passed_tests": passed,
        "total_tests": total,
        "score": score,
        "status": status,
        "results": results,
    }
