import ast
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import textwrap
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import (
    CODE_SANDBOX_PROVIDER,
    JUDGE0_API_KEY,
    JUDGE0_API_URL,
    PISTON_API_URL,
    SANDBOX_TIMEOUT_SECONDS,
)

FORBIDDEN_PYTHON_PATTERNS = [
    r"\bimport\s+os\b",
    r"\bimport\s+subprocess\b",
    r"\bimport\s+socket\b",
    r"\bimport\s+shutil\b",
    r"\bimport\s+pathlib\b",
    r"\bimport\s+ctypes\b",
    r"\bfrom\s+os\b",
    r"\bfrom\s+subprocess\b",
    r"\b__import__\b",
    r"\bopen\s*\(",
    r"\beval\s*\(",
    r"\bexec\s*\(",
]

FORBIDDEN_SYSTEM_PATTERNS: Dict[str, List[str]] = {
    "c": [r"\bsystem\s*\(", r"\bpopen\s*\(", r"\bfork\s*\(", r"\bexecv", r"<sys/socket\.h>"],
    "cpp": [r"\bsystem\s*\(", r"\bpopen\s*\(", r"\bfork\s*\(", r"\bexecv", r"<sys/socket\.h>"],
    "java": [r"Runtime\.getRuntime\(\)\.exec", r"\bProcessBuilder\b", r"\bSocket\b", r"\bServerSocket\b"],
}

JUDGE0_LANGUAGE_IDS = {
    "c": 50,       # C (GCC 9.2.0)
    "cpp": 54,     # C++ (GCC 9.2.0)
    "java": 62,    # Java (OpenJDK 13.0.1)
    "python": 71,  # Python (3.8.1)
}

PISTON_RUNTIMES = {
    "c": ("c", "10.2.0", "main.c"),
    "cpp": ("c++", "10.2.0", "main.cpp"),
    "java": ("java", "15.0.2", "Main.java"),
    "python": ("python", "3.10.0", "main.py"),
}


def _static_security_check(language: str, code: str) -> Optional[str]:
    lang = language.lower()
    if lang == "python":
        for pattern in FORBIDDEN_PYTHON_PATTERNS:
            if re.search(pattern, code):
                return "Security policy: unsafe Python module or file/eval call is not permitted inside the sandbox."
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name.split(".")[0] in {"os", "subprocess", "socket", "shutil", "pathlib", "ctypes", "urllib", "http"}:
                            return f"Security policy: module '{alias.name}' is restricted in the sandbox."
                elif isinstance(node, ast.ImportFrom) and node.module:
                    if node.module.split(".")[0] in {"os", "subprocess", "socket", "shutil", "pathlib", "ctypes", "urllib", "http"}:
                        return f"Security policy: module '{node.module}' is restricted in the sandbox."
        except SyntaxError as exc:
            return f"SyntaxError (line {exc.lineno}): {exc.msg}"
    else:
        for pattern in FORBIDDEN_SYSTEM_PATTERNS.get(lang, []):
            if re.search(pattern, code):
                return f"Security policy: restricted system/network call detected for {lang.upper()} sandbox."
    return None


def _normalize_stdout(text_val: str) -> str:
    lines = [ln.rstrip() for ln in (text_val or "").replace("\r\n", "\n").split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines).strip()


def _execute_judge0(
    language: str,
    code: str,
    stdin_data: str,
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not JUDGE0_API_URL:
        return None, "JUDGE0_API_URL not configured"

    lang_id = JUDGE0_LANGUAGE_IDS.get(language.lower())
    if not lang_id:
        return None, f"Unsupported Judge0 language: {language}"

    url = JUDGE0_API_URL.rstrip("/")
    if "/submissions" not in url:
        url = f"{url}/submissions?base64_encoded=false&wait=true"

    payload = json.dumps(
        {
            "source_code": code,
            "language_id": lang_id,
            "stdin": stdin_data,
            "cpu_time_limit": float(SANDBOX_TIMEOUT_SECONDS),
            "memory_limit": 128000,
            "enable_network": False,
        }
    ).encode("utf-8")

    headers = {"Content-Type": "application/json", "User-Agent": "PrepPulseAI-Sandbox"}
    if JUDGE0_API_KEY:
        headers["X-Auth-Token"] = JUDGE0_API_KEY
        headers["X-RapidAPI-Key"] = JUDGE0_API_KEY

    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=SANDBOX_TIMEOUT_SECONDS + 10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        status_info = data.get("status") or {}
        status_id = status_info.get("id", 0)
        compile_err = (data.get("compile_output") or "").strip()
        stderr = (data.get("stderr") or "").strip()
        stdout = (data.get("stdout") or "").rstrip("\r\n")
        if status_id == 6 or compile_err:
            return {"stdout": "", "stderr": "", "compile_error": compile_err or "Compilation failed", "runtime_error": ""}, None
        if status_id in (5, 7, 8, 9, 10, 11, 12, 13, 14) or stderr:
            msg = stderr or status_info.get("description") or "Runtime error"
            return {"stdout": stdout, "stderr": stderr, "compile_error": "", "runtime_error": msg}, None
        return {"stdout": stdout, "stderr": "", "compile_error": "", "runtime_error": ""}, None
    except Exception as exc:
        return None, f"Judge0 sandbox error: {exc}"


def _execute_piston(
    language: str,
    code: str,
    stdin_data: str,
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not PISTON_API_URL:
        return None, "PISTON_API_URL not configured"

    rt = PISTON_RUNTIMES.get(language.lower())
    if not rt:
        return None, f"Unsupported Piston language: {language}"
    rt_lang, rt_ver, filename = rt

    payload = json.dumps(
        {
            "language": rt_lang,
            "version": rt_ver,
            "files": [{"name": filename, "content": code}],
            "stdin": stdin_data,
            "compile_timeout": 10000,
            "run_timeout": SANDBOX_TIMEOUT_SECONDS * 1000,
            "compile_memory_limit": 256000000,
            "run_memory_limit": 128000000,
        }
    ).encode("utf-8")

    headers = {"Content-Type": "application/json", "User-Agent": "PrepPulseAI-Sandbox"}
    piston_key = os.getenv("PISTON_API_KEY", "").strip()
    if piston_key:
        headers["Authorization"] = f"Bearer {piston_key}"

    req = urllib.request.Request(PISTON_API_URL, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=SANDBOX_TIMEOUT_SECONDS + 10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        comp = data.get("compile") or {}
        run = data.get("run") or {}
        if comp and comp.get("code", 0) != 0:
            comp_err = (comp.get("stderr") or comp.get("output") or "Compilation error").strip()
            return {"stdout": "", "stderr": "", "compile_error": comp_err, "runtime_error": ""}, None
        stderr = (run.get("stderr") or "").strip()
        stdout = (run.get("stdout") or "").rstrip("\r\n")
        if run.get("code", 0) != 0:
            return {"stdout": stdout, "stderr": stderr, "compile_error": "", "runtime_error": stderr or f"Exited with code {run.get('code')}"}, None
        return {"stdout": stdout, "stderr": stderr, "compile_error": "", "runtime_error": ""}, None
    except urllib.error.HTTPError as exc:
        return None, f"Piston API HTTP {exc.code}"
    except Exception as exc:
        return None, f"Piston sandbox error: {exc}"


def _safe_subprocess_env(tmpdir: str) -> Dict[str, str]:
    """Minimal sandbox environment without host secrets while keeping Windows SystemRoot for runtime DLLs."""
    safe_env = {
        "PATH": os.environ.get("PATH", ""),
        "PYTHONIOENCODING": "utf-8",
        "TEMP": tmpdir,
        "TMP": tmpdir,
    }
    if os.name == "nt":
        for key in ("SYSTEMROOT", "WINDIR"):
            if key in os.environ:
                safe_env[key] = os.environ[key]
    return safe_env


def _execute_local_compiler(
    language: str,
    code: str,
    stdin_data: str,
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Run compiled/interpreted code inside an ephemeral isolated tempdir when compilers are installed."""
    lang = language.lower()

    with tempfile.TemporaryDirectory(prefix="preppulse_sandbox_") as tmpdir:
        clean_env = _safe_subprocess_env(tmpdir)
        try:
            if lang == "python":
                script_path = os.path.join(tmpdir, "main.py")
                with open(script_path, "w", encoding="utf-8") as fh:
                    fh.write(code)
                run_proc = subprocess.run(
                    [sys.executable, "-I", script_path],
                    input=stdin_data,
                    capture_output=True,
                    text=True,
                    timeout=SANDBOX_TIMEOUT_SECONDS,
                    cwd=tmpdir,
                    env=clean_env,
                )
                if run_proc.returncode != 0:
                    err = (run_proc.stderr or f"Exited with code {run_proc.returncode}").strip()
                    return {"stdout": run_proc.stdout.strip(), "stderr": err, "compile_error": "", "runtime_error": err}, None
                return {"stdout": run_proc.stdout, "stderr": run_proc.stderr.strip(), "compile_error": "", "runtime_error": ""}, None

            if lang in ("c", "cpp"):
                compiler = shutil.which("gcc" if lang == "c" else "g++")
                if not compiler:
                    return None, f"Local compiler for {lang.upper()} is not installed on this server."
                src_name = "main.c" if lang == "c" else "main.cpp"
                bin_name = "main.exe" if os.name == "nt" else "main"
                src_path = os.path.join(tmpdir, src_name)
                bin_path = os.path.join(tmpdir, bin_name)
                with open(src_path, "w", encoding="utf-8") as fh:
                    fh.write(code)
                comp_cmd = [compiler, src_path, "-O2", "-std=c11" if lang == "c" else "-std=c++17", "-o", bin_path]
                comp_proc = subprocess.run(comp_cmd, capture_output=True, text=True, timeout=10, cwd=tmpdir, env=clean_env)
                if comp_proc.returncode != 0:
                    return {"stdout": "", "stderr": "", "compile_error": (comp_proc.stderr or comp_proc.stdout).strip(), "runtime_error": ""}, None
                run_proc = subprocess.run(
                    [bin_path],
                    input=stdin_data,
                    capture_output=True,
                    text=True,
                    timeout=SANDBOX_TIMEOUT_SECONDS,
                    cwd=tmpdir,
                    env=clean_env,
                )
                if run_proc.returncode != 0:
                    err = (run_proc.stderr or f"Runtime exited with code {run_proc.returncode}").strip()
                    return {"stdout": run_proc.stdout, "stderr": err, "compile_error": "", "runtime_error": err}, None
                return {"stdout": run_proc.stdout, "stderr": run_proc.stderr.strip(), "compile_error": "", "runtime_error": ""}, None

            if lang == "java":
                javac = shutil.which("javac")
                java_bin = shutil.which("java")
                if not javac or not java_bin:
                    return None, "Local JDK (javac/java) is not installed on this server."
                src_path = os.path.join(tmpdir, "Main.java")
                with open(src_path, "w", encoding="utf-8") as fh:
                    fh.write(code)
                comp_proc = subprocess.run([javac, src_path], capture_output=True, text=True, timeout=12, cwd=tmpdir, env=clean_env)
                if comp_proc.returncode != 0:
                    return {"stdout": "", "stderr": "", "compile_error": (comp_proc.stderr or comp_proc.stdout).strip(), "runtime_error": ""}, None
                run_proc = subprocess.run(
                    [java_bin, "-Xmx128m", "-cp", tmpdir, "Main"],
                    input=stdin_data,
                    capture_output=True,
                    text=True,
                    timeout=SANDBOX_TIMEOUT_SECONDS,
                    cwd=tmpdir,
                    env=clean_env,
                )
                if run_proc.returncode != 0:
                    err = (run_proc.stderr or f"Java runtime exited with code {run_proc.returncode}").strip()
                    return {"stdout": run_proc.stdout, "stderr": err, "compile_error": "", "runtime_error": err}, None
                return {"stdout": run_proc.stdout, "stderr": run_proc.stderr.strip(), "compile_error": "", "runtime_error": ""}, None

            return None, f"Unsupported language: {language}"
        except subprocess.TimeoutExpired:
            return {"stdout": "", "stderr": "", "compile_error": "", "runtime_error": f"Time Limit Exceeded ({SANDBOX_TIMEOUT_SECONDS}s)."}, None


def _run_in_sandbox(language: str, code: str, stdin_data: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Route code execution through configured secure sandbox providers with honest fallback."""
    lang = language.lower()
    provider = CODE_SANDBOX_PROVIDER
    errors: List[str] = []

    if provider == "judge0" or (provider == "auto" and JUDGE0_API_URL):
        res, err = _execute_judge0(lang, code, stdin_data)
        if res is not None:
            return res, None
        if err:
            errors.append(err)

    if provider == "local":
        res, err = _execute_local_compiler(lang, code, stdin_data)
        if res is not None:
            return res, None
        if err:
            errors.append(err)

    if provider == "piston" or (provider == "auto" and lang != "python"):
        # Prefer local isolated compiler binary when available in Docker/Render, else Piston API
        res, err = _execute_local_compiler(lang, code, stdin_data)
        if res is not None:
            return res, None
        if err:
            errors.append(err)
        p_res, p_err = _execute_piston(lang, code, stdin_data)
        if p_res is not None:
            return p_res, None
        if p_err:
            errors.append(p_err)

    if provider == "auto" and lang == "python":
        res, err = _execute_local_compiler("python", code, stdin_data)
        if res is not None:
            return res, None
        if err:
            errors.append(err)

    if lang in ("c", "cpp", "java"):
        hint = (
            f"{lang.upper()} sandbox execution unavailable on this host ({'; '.join(errors)}). "
            "Configure JUDGE0_API_URL (e.g., Judge0 CE) or self-hosted PISTON_API_URL in backend/.env, or install gcc/g++/jdk."
        )
        return None, hint
    return None, "; ".join(errors) or "Sandbox execution failed."


def execute_python_problem(code: str, function_name: str, test_cases: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Safely evaluate legacy Python function-signature test cases in an isolated subprocess."""
    security_error = _static_security_check("python", code)
    if security_error:
        is_compile = security_error.startswith("SyntaxError")
        return {
            "passed_tests": 0,
            "total_tests": len(test_cases),
            "score": 0.0,
            "status": "compilation_error" if is_compile else "error",
            "compilation_error": security_error if is_compile else None,
            "runtime_error": None if is_compile else security_error,
            "stdout": "",
            "results": [
                {
                    "name": tc.get("name", f"Case {i + 1}"),
                    "passed": False,
                    "is_hidden": bool(tc.get("is_hidden", False)),
                    "input_display": json.dumps(tc.get("input_args", [])),
                    "expected_display": json.dumps(tc.get("expected")),
                    "actual_display": "Syntax/Security Error" if is_compile else "Blocked",
                    "error": security_error,
                }
                for i, tc in enumerate(test_cases)
            ],
        }

    runner_script = textwrap.dedent(
        """
        import json, sys, traceback

        user_code = sys.stdin.read()
        payload = json.loads(sys.argv[1])
        fn_name = payload["function_name"]
        cases = payload["test_cases"]
        namespace = {}
        try:
            exec(compile(user_code, "<solution>", "exec"), namespace)
        except Exception as exc:
            print(json.dumps({"fatal_error": f"{type(exc).__name__}: {exc}", "results": []}))
            sys.exit(0)

        fn = namespace.get(fn_name)
        if not callable(fn):
            print(json.dumps({"fatal_error": f"Function '{fn_name}' is not defined.", "results": []}))
            sys.exit(0)

        results = []
        for idx, tc in enumerate(cases):
            args = tc.get("input_args", [])
            expected = tc.get("expected")
            try:
                actual = fn(*args)
                passed = actual == expected
                results.append({
                    "name": tc.get("name", f"Case {idx + 1}"),
                    "passed": bool(passed),
                    "is_hidden": bool(tc.get("is_hidden", False)),
                    "input_display": json.dumps(args),
                    "expected_display": json.dumps(expected),
                    "actual_display": json.dumps(actual),
                    "error": None if passed else "Output did not match expected value.",
                })
            except Exception as exc:
                results.append({
                    "name": tc.get("name", f"Case {idx + 1}"),
                    "passed": False,
                    "is_hidden": bool(tc.get("is_hidden", False)),
                    "input_display": json.dumps(args),
                    "expected_display": json.dumps(expected),
                    "actual_display": "Runtime Error",
                    "error": f"{type(exc).__name__}: {exc}",
                })
        print(json.dumps({"fatal_error": None, "results": results}))
        """
    )

    payload_json = json.dumps({"function_name": function_name, "test_cases": test_cases})
    with tempfile.TemporaryDirectory(prefix="preppulse_py_") as tmpdir:
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", runner_script, payload_json],
                input=code,
                capture_output=True,
                text=True,
                timeout=SANDBOX_TIMEOUT_SECONDS,
                cwd=tmpdir,
                env=_safe_subprocess_env(tmpdir),
            )
        except subprocess.TimeoutExpired:
            err = f"Time Limit Exceeded ({SANDBOX_TIMEOUT_SECONDS} seconds)."
            return {
                "passed_tests": 0,
                "total_tests": len(test_cases),
                "score": 0.0,
                "status": "runtime_error",
                "compilation_error": None,
                "runtime_error": err,
                "stdout": "",
                "results": [
                    {
                        "name": tc.get("name", f"Case {i + 1}"),
                        "passed": False,
                        "is_hidden": bool(tc.get("is_hidden", False)),
                        "input_display": json.dumps(tc.get("input_args", [])),
                        "expected_display": json.dumps(tc.get("expected")),
                        "actual_display": "Timeout",
                        "error": err,
                    }
                    for i, tc in enumerate(test_cases)
                ],
            }

    if proc.returncode != 0 or not proc.stdout.strip():
        err = (proc.stderr or "Python execution failed cleanly.").strip()
        return {
            "passed_tests": 0,
            "total_tests": len(test_cases),
            "score": 0.0,
            "status": "runtime_error",
            "compilation_error": None,
            "runtime_error": err,
            "stdout": proc.stdout.strip(),
            "results": [
                {
                    "name": tc.get("name", f"Case {i + 1}"),
                    "passed": False,
                    "is_hidden": bool(tc.get("is_hidden", False)),
                    "input_display": json.dumps(tc.get("input_args", [])),
                    "expected_display": json.dumps(tc.get("expected")),
                    "actual_display": "Execution Error",
                    "error": err,
                }
                for i, tc in enumerate(test_cases)
            ],
        }

    data = json.loads(proc.stdout.strip())
    if data.get("fatal_error"):
        err = data["fatal_error"]
        return {
            "passed_tests": 0,
            "total_tests": len(test_cases),
            "score": 0.0,
            "status": "runtime_error",
            "compilation_error": None,
            "runtime_error": err,
            "stdout": "",
            "results": [
                {
                    "name": tc.get("name", f"Case {i + 1}"),
                    "passed": False,
                    "is_hidden": bool(tc.get("is_hidden", False)),
                    "input_display": json.dumps(tc.get("input_args", [])),
                    "expected_display": json.dumps(tc.get("expected")),
                    "actual_display": "Error",
                    "error": err,
                }
                for i, tc in enumerate(test_cases)
            ],
        }

    results = data.get("results", [])
    passed_count = sum(1 for r in results if r["passed"])
    total = len(results)
    score = round((passed_count / total) * 100, 1) if total else 0.0
    status_label = "passed" if total and passed_count == total else ("partial" if passed_count > 0 else "failed")
    return {
        "passed_tests": passed_count,
        "total_tests": total,
        "score": score,
        "status": status_label,
        "compilation_error": None,
        "runtime_error": None,
        "stdout": "",
        "results": results,
    }


def execute_programming_problem(
    language: str,
    code: str,
    test_cases: List[Dict[str, Any]],
    function_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Execute C, C++, Java, or Python solutions inside isolated sandboxes."""
    lang = language.lower().strip()
    if lang == "python" and function_name and test_cases and "input_args" in test_cases[0]:
        return execute_python_problem(code, function_name, test_cases)

    sec_err = _static_security_check(lang, code)
    if sec_err:
        is_comp = sec_err.startswith("SyntaxError")
        return {
            "passed_tests": 0,
            "total_tests": len(test_cases),
            "score": 0.0,
            "status": "compilation_error" if is_comp else "error",
            "compilation_error": sec_err if is_comp else None,
            "runtime_error": None if is_comp else sec_err,
            "stdout": "",
            "results": [
                {
                    "name": tc.get("name", f"Case {i + 1}"),
                    "passed": False,
                    "is_hidden": bool(tc.get("is_hidden", False)),
                    "input_display": str(tc.get("stdin", "")).strip(),
                    "expected_display": str(tc.get("expected_stdout", "")).strip(),
                    "actual_display": "Syntax Error" if is_comp else "Blocked",
                    "error": sec_err,
                }
                for i, tc in enumerate(test_cases)
            ],
        }

    results: List[Dict[str, Any]] = []
    compilation_error: Optional[str] = None
    runtime_error: Optional[str] = None
    last_stdout = ""

    for idx, tc in enumerate(test_cases):
        stdin_val = str(tc.get("stdin", ""))
        expected_val = _normalize_stdout(str(tc.get("expected_stdout", "")))
        case_name = tc.get("name", f"Case {idx + 1}")
        is_hidden = bool(tc.get("is_hidden", False))

        exec_res, infra_err = _run_in_sandbox(lang, code, stdin_val)
        if infra_err or exec_res is None:
            return {
                "passed_tests": 0,
                "total_tests": len(test_cases),
                "score": 0.0,
                "status": "error",
                "compilation_error": None,
                "runtime_error": infra_err or "Sandbox unavailable",
                "stdout": "",
                "results": [
                    {
                        "name": c.get("name", f"Case {i + 1}"),
                        "passed": False,
                        "is_hidden": bool(c.get("is_hidden", False)),
                        "input_display": str(c.get("stdin", "")).strip(),
                        "expected_display": str(c.get("expected_stdout", "")).strip(),
                        "actual_display": "Sandbox Unavailable",
                        "error": infra_err,
                    }
                    for i, c in enumerate(test_cases)
                ],
            }

        if exec_res.get("compile_error"):
            compilation_error = exec_res["compile_error"]
            return {
                "passed_tests": 0,
                "total_tests": len(test_cases),
                "score": 0.0,
                "status": "compilation_error",
                "compilation_error": compilation_error,
                "runtime_error": None,
                "stdout": "",
                "results": [
                    {
                        "name": c.get("name", f"Case {i + 1}"),
                        "passed": False,
                        "is_hidden": bool(c.get("is_hidden", False)),
                        "input_display": str(c.get("stdin", "")).strip(),
                        "expected_display": str(c.get("expected_stdout", "")).strip(),
                        "actual_display": "Compilation Error",
                        "error": compilation_error,
                    }
                    for i, c in enumerate(test_cases)
                ],
            }

        actual_stdout = _normalize_stdout(exec_res.get("stdout", ""))
        if not last_stdout and actual_stdout:
            last_stdout = actual_stdout
        case_runtime_err = exec_res.get("runtime_error") or None
        if case_runtime_err:
            runtime_error = runtime_error or case_runtime_err
            results.append(
                {
                    "name": case_name,
                    "passed": False,
                    "is_hidden": is_hidden,
                    "input_display": stdin_val.strip(),
                    "expected_display": expected_val,
                    "actual_display": actual_stdout or "Runtime Error",
                    "error": case_runtime_err,
                }
            )
            continue

        passed = actual_stdout == expected_val
        results.append(
            {
                "name": case_name,
                "passed": passed,
                "is_hidden": is_hidden,
                "input_display": stdin_val.strip(),
                "expected_display": expected_val,
                "actual_display": actual_stdout,
                "error": None if passed else "Stdout did not match expected output.",
            }
        )

    passed_count = sum(1 for r in results if r["passed"])
    total = len(results)
    score = round((passed_count / total) * 100, 1) if total else 0.0
    if runtime_error and passed_count == 0:
        status_label = "runtime_error"
    elif total and passed_count == total:
        status_label = "passed"
    elif passed_count > 0:
        status_label = "partial"
    else:
        status_label = "failed"

    return {
        "passed_tests": passed_count,
        "total_tests": total,
        "score": score,
        "status": status_label,
        "compilation_error": compilation_error,
        "runtime_error": runtime_error,
        "stdout": last_stdout,
        "results": results,
    }


def _normalize_sql_rows(rows: List[Tuple[Any, ...]]) -> List[List[Any]]:
    normalized: List[List[Any]] = []
    for row in rows:
        item = []
        for val in row:
            if isinstance(val, float):
                item.append(round(val, 2))
            else:
                item.append(val)
        normalized.append(item)
    return normalized


def execute_sql_problem(query: str, schema_sql: str, test_cases: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Execute read-only SELECT queries against an isolated in-memory SQLite database."""
    cleaned_query = query.strip().rstrip(";").strip()
    lowered = cleaned_query.lower()

    if not (lowered.startswith("select") or lowered.startswith("with")):
        msg = "Only read-only SELECT or WITH queries are allowed in SQL practice."
        return {
            "passed_tests": 0,
            "total_tests": len(test_cases),
            "score": 0.0,
            "status": "error",
            "compilation_error": None,
            "runtime_error": msg,
            "stdout": "",
            "results": [
                {
                    "name": tc.get("name", f"Case {i + 1}"),
                    "passed": False,
                    "is_hidden": bool(tc.get("is_hidden", False)),
                    "input_display": "Read-only SQL query",
                    "expected_display": json.dumps(tc.get("expected_rows", [])),
                    "actual_display": "Rejected",
                    "error": msg,
                }
                for i, tc in enumerate(test_cases)
            ],
        }

    for banned in ("insert ", "update ", "delete ", "drop ", "alter ", "attach ", "pragma "):
        if banned in lowered:
            msg = f"Disallowed SQL keyword detected: {banned.strip().upper()}"
            return {
                "passed_tests": 0,
                "total_tests": len(test_cases),
                "score": 0.0,
                "status": "error",
                "compilation_error": None,
                "runtime_error": msg,
                "stdout": "",
                "results": [
                    {
                        "name": tc.get("name", f"Case {i + 1}"),
                        "passed": False,
                        "is_hidden": bool(tc.get("is_hidden", False)),
                        "input_display": "Read-only SQL query",
                        "expected_display": json.dumps(tc.get("expected_rows", [])),
                        "actual_display": "Rejected",
                        "error": msg,
                    }
                    for i, tc in enumerate(test_cases)
                ],
            }

    results = []
    last_stdout = ""
    sql_error: Optional[str] = None
    for idx, tc in enumerate(test_cases):
        conn = sqlite3.connect(":memory:")
        try:
            case_schema = tc.get("schema_sql") or schema_sql or ""
            conn.executescript(case_schema)
            cursor = conn.execute(cleaned_query)
            actual_rows = _normalize_sql_rows(cursor.fetchall())
            if not last_stdout:
                last_stdout = json.dumps(actual_rows)
            expected_rows = tc.get("expected_rows", [])
            order_matters = bool(tc.get("order_matters", True))
            if order_matters:
                passed = actual_rows == expected_rows
            else:
                passed = sorted(map(json.dumps, actual_rows)) == sorted(map(json.dumps, expected_rows))
            results.append(
                {
                    "name": tc.get("name", f"Case {idx + 1}"),
                    "passed": passed,
                    "is_hidden": bool(tc.get("is_hidden", False)),
                    "input_display": "In-memory SQLite table(s)",
                    "expected_display": json.dumps(expected_rows),
                    "actual_display": json.dumps(actual_rows),
                    "error": None if passed else "Query rows did not match expected output.",
                }
            )
        except sqlite3.Error as exc:
            sql_error = sql_error or f"SQL Error: {exc}"
            results.append(
                {
                    "name": tc.get("name", f"Case {idx + 1}"),
                    "passed": False,
                    "is_hidden": bool(tc.get("is_hidden", False)),
                    "input_display": "In-memory SQLite table(s)",
                    "expected_display": json.dumps(tc.get("expected_rows", [])),
                    "actual_display": "SQL Error",
                    "error": f"SQL Error: {exc}",
                }
            )
        finally:
            conn.close()

    passed_count = sum(1 for r in results if r["passed"])
    total = len(results)
    score = round((passed_count / total) * 100, 1) if total else 0.0
    status_label = (
        "passed"
        if total and passed_count == total
        else ("runtime_error" if sql_error and passed_count == 0 else ("partial" if passed_count > 0 else "failed"))
    )
    return {
        "passed_tests": passed_count,
        "total_tests": total,
        "score": score,
        "status": status_label,
        "compilation_error": None,
        "runtime_error": sql_error,
        "stdout": last_stdout,
        "results": results,
    }
