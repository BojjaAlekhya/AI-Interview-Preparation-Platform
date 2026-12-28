import io
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import docx

BACKEND_DIR = Path(__file__).resolve().parents[1]
TEST_DB = BACKEND_DIR / "test_verify.db"


def request_json(method, path, body=None, token=None, headers=None):
    url = "http://127.0.0.1:8012" + path
    h = dict(headers or {})
    data = None
    if body is not None and not isinstance(body, (bytes, bytearray)):
        data = json.dumps(body).encode("utf-8")
        h["Content-Type"] = "application/json"
    elif body is not None:
        data = body
    if token:
        h["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def run_verification():
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"

    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8012"],
        cwd=str(BACKEND_DIR),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        for _ in range(40):
            try:
                st, health = request_json("GET", "/health")
                if st == 200:
                    break
            except Exception:
                time.sleep(0.3)
        else:
            stderr = proc.stderr.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Server failed to start: {stderr}")

        assert health == {"status": "ok", "database": "connected"}, health
        print("1. Health check OK:", health)

        with urllib.request.urlopen("http://127.0.0.1:8012/docs", timeout=10) as docs_resp:
            assert docs_resp.status == 200
        print("1b. /docs endpoint OK")

        # Registration & duplicate email prevention
        st, reg = request_json(
            "POST",
            "/api/auth/register",
            {
                "full_name": "Test Candidate",
                "email": "candidate@example.com",
                "password": "Password123",
                "target_role": "ML Engineer",
                "experience_level": "Entry Level",
            },
        )
        assert st == 201, reg
        st_dup, _ = request_json(
            "POST",
            "/api/auth/register",
            {
                "full_name": "Duplicate",
                "email": "candidate@example.com",
                "password": "Password123",
            },
        )
        assert st_dup == 409, st_dup

        # Invalid password rejected (missing digit / short)
        st_bad_pw, _ = request_json(
            "POST",
            "/api/auth/register",
            {"full_name": "Bad Pw", "email": "badpw@example.com", "password": "onlyletters"},
        )
        assert st_bad_pw == 422, st_bad_pw

        # Invalid login rejected
        st_bad_login, _ = request_json(
            "POST",
            "/api/auth/login",
            {"email": "candidate@example.com", "password": "WrongPassword99"},
        )
        assert st_bad_login == 401, st_bad_login

        # Protected route rejects unauthenticated access
        st_unauth, _ = request_json("GET", "/api/analytics/dashboard")
        assert st_unauth == 401, st_unauth

        st, login = request_json(
            "POST",
            "/api/auth/login",
            {"email": "candidate@example.com", "password": "Password123"},
        )
        assert st == 200, login
        token = login["access_token"]

        st, prof = request_json("PUT", "/api/auth/profile", {"bio": "Python & ML builder"}, token=token)
        assert st == 200 and prof["bio"] == "Python & ML builder", prof
        print("2. Auth (register, duplicate check, login, profile) OK")

        # Technical question + ML evaluation
        st, qs = request_json("GET", "/api/questions?category=technical", token=token)
        assert st == 200 and len(qs) >= 25, len(qs)
        q0 = qs[0]
        st, ev = request_json(
            "POST",
            "/api/questions/practice/submit",
            {
                "question_id": q0["id"],
                "answer_text": (
                    "A Python list is mutable so we can append or remove elements dynamically, whereas a tuple is "
                    "immutable, uses less memory, and can serve as a dictionary key if its elements are hashable."
                ),
                "time_spent_seconds": 45,
            },
            token=token,
        )
        assert st == 200 and ev["overall_score"] > 50, ev
        print("3. Technical evaluation OK -> score:", ev["overall_score"])

        # HR question + STAR evaluation
        st, hr_qs = request_json("GET", "/api/questions?category=hr", token=token)
        assert st == 200 and len(hr_qs) >= 12, len(hr_qs)
        st, hr_ev = request_json(
            "POST",
            "/api/questions/practice/submit",
            {
                "question_id": hr_qs[0]["id"],
                "answer_text": (
                    "In my background as a Python backend developer, I built a FastAPI and scikit-learn interview "
                    "preparation project that improved readiness by 40 percent, and I am motivated by this role."
                ),
                "time_spent_seconds": 35,
            },
            token=token,
        )
        assert st == 200 and hr_ev["overall_score"] > 40, hr_ev
        print("4. HR evaluation OK -> score:", hr_ev["overall_score"])

        # Technical MCQs
        st, mcqs = request_json("GET", "/api/questions/mcqs", token=token)
        assert st == 200 and len(mcqs) >= 10, len(mcqs)
        st, mcq_res = request_json(
            "POST",
            "/api/questions/mcqs/submit",
            {"mcq_id": mcqs[0]["id"], "selected_index": 0},
            token=token,
        )
        assert st == 200 and "is_correct" in mcq_res and mcq_res["explanation"], mcq_res
        print("4b. Technical MCQs OK -> count:", len(mcqs))

        # Adaptive Voice Mock Interview flow (Role + Follow-up + Report + History)
        st, mock = request_json(
            "POST",
            "/api/mock-interviews/start",
            {
                "session_type": "technical",
                "job_role": "Python Developer",
                "experience_level": "Fresher",
                "topic": "Mixed",
                "difficulty": "easy",
                "num_questions": 3,
                "duration_minutes": 15,
            },
            token=token,
        )
        assert st == 201 and len(mock["turns"]) == 1, mock
        turn1 = mock["turns"][0]
        # Submit brief answer -> expect intelligent follow-up
        st, step1 = request_json(
            "POST",
            f"/api/mock-interviews/{mock['id']}/turn",
            {
                "turn_id": turn1["id"],
                "transcript": "Python is a programming language.",
                "answer_source": "voice",
                "time_spent_seconds": 18,
            },
            token=token,
        )
        assert st == 200 and step1["next_turn"] is not None and step1["next_turn"]["is_follow_up"] is True, step1
        turn2 = step1["next_turn"]
        st, step2 = request_json(
            "POST",
            f"/api/mock-interviews/{mock['id']}/turn",
            {
                "turn_id": turn2["id"],
                "transcript": (
                    "Python uses dynamic typing, automatic garbage collection, and an extensive standard library, "
                    "which makes it ideal for building FastAPI backends and scikit-learn machine learning services."
                ),
                "answer_source": "edited_voice",
                "time_spent_seconds": 42,
            },
            token=token,
        )
        assert st == 200 and step2["next_turn"] is not None, step2
        turn3 = step2["next_turn"]
        st, step3 = request_json(
            "POST",
            f"/api/mock-interviews/{mock['id']}/turn",
            {
                "turn_id": turn3["id"],
                "transcript": "A good engineering solution balances time complexity, memory overhead, and clear modular design.",
                "answer_source": "voice",
                "time_spent_seconds": 25,
            },
            token=token,
        )
        assert st == 200 and step3["interview_completed"] is True, step3

        st, mres = request_json(
            "POST",
            f"/api/mock-interviews/{mock['id']}/complete",
            {"time_taken_seconds": 95},
            token=token,
        )
        assert st == 200 and mres["readiness_assessment"] and len(mres["turns"]) == 3, mres

        st, hist = request_json("GET", "/api/mock-interviews/history", token=token)
        assert st == 200 and len(hist) >= 1 and hist[0]["job_role"] == "Python Developer", hist
        st, reopened = request_json("GET", f"/api/mock-interviews/{mock['id']}/result", token=token)
        assert st == 200 and reopened["session_id"] == mock["id"], reopened
        print(
            "5. Adaptive AI Mock Interview + Follow-up + Report + History OK -> tier:",
            mres["performance_tier"],
            "score:",
            mres["overall_score"],
            "follow-up:",
            turn2["question_title"],
        )

        # Coding sandbox (Python + SQL)
        st, probs = request_json("GET", "/api/coding/problems", token=token)
        assert st == 200 and len(probs) >= 8, len(probs)
        py_prob = next(p for p in probs if p["slug"] == "two-sum")
        st, py_sub = request_json(
            "POST",
            f"/api/coding/problems/{py_prob['id']}/submit",
            {
                "code": (
                    "def two_sum(nums, target):\n"
                    "    seen = {}\n"
                    "    for i, n in enumerate(nums):\n"
                    "        if target - n in seen:\n"
                    "            return [seen[target - n], i]\n"
                    "        seen[n] = i\n"
                )
            },
            token=token,
        )
        assert st == 200 and py_sub["score"] == 100.0, py_sub

        sql_prob = next(p for p in probs if p["slug"] == "sql-customers-no-orders")
        st, sql_sub = request_json(
            "POST",
            f"/api/coding/problems/{sql_prob['id']}/submit",
            {
                "code": (
                    "SELECT c.name FROM customers c "
                    "LEFT JOIN orders o ON c.id = o.customer_id "
                    "WHERE o.id IS NULL ORDER BY c.name ASC"
                )
            },
            token=token,
        )
        assert st == 200 and sql_sub["score"] == 100.0, sql_sub
        print("6. Python & SQL coding sandbox OK -> both 100%")

        # Resume upload (DOCX)
        doc = docx.Document()
        doc.add_paragraph("Jane Doe - Backend & ML Engineer")
        doc.add_paragraph("Experience")
        doc.add_paragraph("Built FastAPI microservices and PostgreSQL pipelines, reducing latency by 35% for 10000 users.")
        doc.add_paragraph("Projects")
        doc.add_paragraph("Developed an NLP resume matcher using Python, scikit-learn, TF-IDF, Pandas, and React.")
        doc.add_paragraph("Education")
        doc.add_paragraph("B.Tech in Computer Science")
        buf = io.BytesIO()
        doc.save(buf)

        boundary = "----TestBoundary7MA4YWxkTrZu0gW"
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="job_description"\r\n\r\n'
            f"Looking for Python, FastAPI, Docker, Kubernetes, and PostgreSQL experience.\r\n"
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="resume.docx"\r\n'
            f"Content-Type: application/vnd.openxmlformats-officedocument.wordprocessingml.document\r\n\r\n"
        ).encode("utf-8") + buf.getvalue() + f"\r\n--{boundary}--\r\n".encode("utf-8")

        st, res_resp = request_json(
            "POST",
            "/api/resume/upload",
            body=body,
            token=token,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        assert st == 201 and res_resp["resume_score"] > 40 and res_resp["jd_match_score"] is not None and len(res_resp["generated_questions"]) > 0, res_resp
        print("7. Resume + JD match OK -> score:", res_resp["resume_score"], "jd_match:", res_resp["jd_match_score"], "missing:", res_resp["missing_skills"])

        # Dashboard & Performance Analytics
        st, dash = request_json("GET", "/api/analytics/dashboard", token=token)
        assert st == 200 and dash["stats"]["questions_answered"] >= 3, dash
        st, perf = request_json("GET", "/api/analytics/performance", token=token)
        assert st == 200 and len(perf["topic_breakdown"]) >= 1, perf
        print("8. Analytics dashboard & performance OK -> readiness:", dash["stats"]["readiness_score"])

        # Logout & token revocation
        st, _ = request_json("POST", "/api/auth/logout", token=token)
        assert st == 200
        st_rev, _ = request_json("GET", "/api/auth/me", token=token)
        assert st_rev == 401
        print("9. Logout & token revocation OK")
        print("ALL BACKEND TESTS PASSED!")
    finally:
        proc.terminate()
        proc.wait(timeout=5)
        if TEST_DB.exists():
            TEST_DB.unlink()


if __name__ == "__main__":
    run_verification()
