import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.practice import CodingProblem, CodingSubmission, PracticeHistory
from app.models.user import User
from app.schemas.practice import (
    CodingProblemDetail,
    CodingProblemSummary,
    CodingSubmissionRequest,
    CodingSubmissionResponse,
    CodingTestCasePublic,
    CodingTestCaseResult,
)
from app.services.coding_executor import execute_python_problem, execute_sql_problem

router = APIRouter(prefix="/api/coding", tags=["Coding Practice"])


@router.get("/problems", response_model=List[CodingProblemSummary])
def list_coding_problems(
    language: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(CodingProblem)
    if language and language != "all":
        query = query.filter(CodingProblem.language == language.lower())
    if difficulty and difficulty != "all":
        query = query.filter(CodingProblem.difficulty == difficulty.lower())
    problems = query.order_by(CodingProblem.id.asc()).all()
    return [
        CodingProblemSummary(
            id=p.id,
            title=p.title,
            slug=p.slug,
            language=p.language,
            topic=p.topic,
            difficulty=p.difficulty,
        )
        for p in problems
    ]


@router.get("/problems/{problem_id}", response_model=CodingProblemDetail)
def get_coding_problem(
    problem_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    problem = db.query(CodingProblem).filter(CodingProblem.id == problem_id).first()
    if not problem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coding problem not found.")

    raw_cases = json.loads(problem.test_cases_json or "[]")
    visible_cases: List[CodingTestCasePublic] = []
    for tc in raw_cases:
        if tc.get("is_hidden"):
            continue
        if problem.language == "python":
            visible_cases.append(
                CodingTestCasePublic(
                    name=tc.get("name", "Sample"),
                    input_display=json.dumps(tc.get("input_args", [])),
                    expected_display=json.dumps(tc.get("expected")),
                )
            )
        else:
            visible_cases.append(
                CodingTestCasePublic(
                    name=tc.get("name", "Sample"),
                    input_display="Provided SQL Schema",
                    expected_display=json.dumps(tc.get("expected_rows", [])),
                )
            )

    return CodingProblemDetail(
        id=problem.id,
        title=problem.title,
        slug=problem.slug,
        language=problem.language,
        topic=problem.topic,
        difficulty=problem.difficulty,
        description=problem.description,
        starter_code=problem.starter_code,
        solution_hint=problem.solution_hint,
        schema_sql=problem.schema_sql,
        visible_test_cases=visible_cases,
    )


@router.post("/problems/{problem_id}/submit", response_model=CodingSubmissionResponse)
def submit_coding_solution(
    problem_id: int,
    payload: CodingSubmissionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    problem = db.query(CodingProblem).filter(CodingProblem.id == problem_id).first()
    if not problem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coding problem not found.")

    test_cases = json.loads(problem.test_cases_json or "[]")
    if problem.language == "python":
        execution = execute_python_problem(
            code=payload.code,
            function_name=problem.function_name or "solution",
            test_cases=test_cases,
        )
    else:
        execution = execute_sql_problem(
            query=payload.code,
            schema_sql=problem.schema_sql or "",
            test_cases=test_cases,
        )

    submission = CodingSubmission(
        user_id=current_user.id,
        problem_id=problem.id,
        language=problem.language,
        code=payload.code,
        passed_tests=execution["passed_tests"],
        total_tests=execution["total_tests"],
        score=execution["score"],
        status=execution["status"],
        results_json=json.dumps(execution["results"]),
    )
    db.add(submission)
    db.flush()

    db.add(
        PracticeHistory(
            user_id=current_user.id,
            activity_type="coding",
            topic=f"{problem.language.upper()} - {problem.topic}",
            reference_id=submission.id,
            score=execution["score"],
            summary=f"Solved {problem.title} ({execution['passed_tests']}/{execution['total_tests']} tests)",
        )
    )
    db.commit()
    db.refresh(submission)

    return CodingSubmissionResponse(
        id=submission.id,
        problem_id=problem.id,
        language=problem.language,
        passed_tests=submission.passed_tests,
        total_tests=submission.total_tests,
        score=submission.score,
        status=submission.status,
        results=[CodingTestCaseResult(**r) for r in execution["results"]],
        created_at=submission.created_at,
    )


@router.get("/submissions")
def list_coding_submissions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    subs = (
        db.query(CodingSubmission)
        .filter(CodingSubmission.user_id == current_user.id)
        .order_by(CodingSubmission.created_at.desc())
        .limit(20)
        .all()
    )
    prob_map = {p.id: p.title for p in db.query(CodingProblem).all()}
    return [
        {
            "id": s.id,
            "problem_id": s.problem_id,
            "problem_title": prob_map.get(s.problem_id, f"Problem #{s.problem_id}"),
            "language": s.language,
            "passed_tests": s.passed_tests,
            "total_tests": s.total_tests,
            "score": s.score,
            "status": s.status,
            "created_at": s.created_at,
        }
        for s in subs
    ]
