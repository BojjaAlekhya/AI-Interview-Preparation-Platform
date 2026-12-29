import json
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.practice import CodingProblem, CodingSubmission, PracticeHistory
from app.models.user import User
from app.schemas.practice import (
    CodingExample,
    CodingGenerateRequest,
    CodingGenerateResponse,
    CodingProblemDetail,
    CodingProblemSummary,
    CodingRunResponse,
    CodingSubmissionRequest,
    CodingSubmissionResponse,
    CodingTestCasePublic,
)
from app.services.coding_ai_generator import (
    ALL_CODING_TOPICS,
    CODING_TOPICS_BY_CATEGORY,
    QuestionGenerationError,
    SUPPORTED_LANGUAGES,
    generate_coding_problems,
)
from app.services.coding_executor import (
    execute_programming_problem,
    execute_sql_problem,
)

router = APIRouter(prefix="/api/coding", tags=["Coding Practice"])


def _extract_visible_cases(problem: CodingProblem) -> List[CodingTestCasePublic]:
    raw_cases = json.loads(problem.test_cases_json or "[]")
    visible_cases: List[CodingTestCasePublic] = []
    for idx, tc in enumerate(raw_cases):
        if tc.get("is_hidden"):
            continue
        if problem.language == "sql":
            input_disp = "SQLite schema dataset"
            expected_disp = json.dumps(tc.get("expected_rows", []))
        elif "input_args" in tc:
            input_disp = json.dumps(tc.get("input_args", []))
            expected_disp = json.dumps(tc.get("expected"))
        else:
            input_disp = str(tc.get("stdin", "")).strip() or "(empty stdin)"
            expected_disp = str(tc.get("expected_stdout", "")).strip()
        visible_cases.append(
            CodingTestCasePublic(
                name=tc.get("name", f"Sample Case {idx + 1}"),
                input_display=input_disp,
                expected_display=expected_disp,
            )
        )
    return visible_cases


def _to_problem_detail(problem: CodingProblem) -> CodingProblemDetail:
    raw_examples = json.loads(problem.examples_json or "[]")
    examples = [
        CodingExample(
            input=str(ex.get("input", "")),
            output=str(ex.get("output", "")),
            explanation=str(ex.get("explanation", "")),
        )
        for ex in raw_examples
        if isinstance(ex, dict)
    ]
    return CodingProblemDetail(
        id=problem.id,
        title=problem.title,
        slug=problem.slug,
        language=problem.language,
        topic=problem.topic,
        difficulty=problem.difficulty,
        is_ai_generated=bool(problem.is_ai_generated),
        generation_source=problem.generation_source or "curated_bank",
        description=problem.description,
        constraints=problem.constraints or "",
        examples=examples,
        starter_code=problem.starter_code,
        solution_hint=problem.solution_hint,
        schema_sql=problem.schema_sql,
        visible_test_cases=_extract_visible_cases(problem),
    )


def _execute_problem_cases(
    problem: CodingProblem,
    code: str,
    test_cases: List[Dict[str, Any]],
) -> Dict[str, Any]:
    if problem.language == "sql":
        return execute_sql_problem(
            query=code,
            schema_sql=problem.schema_sql or "",
            test_cases=test_cases,
        )
    return execute_programming_problem(
        language=problem.language,
        code=code,
        test_cases=test_cases,
        function_name=problem.function_name,
    )


@router.get("/topics")
def get_coding_metadata(current_user: User = Depends(get_current_user)):
    return {
        "languages": [
            {"id": "c", "label": "C"},
            {"id": "cpp", "label": "C++"},
            {"id": "java", "label": "Java"},
            {"id": "python", "label": "Python"},
            {"id": "sql", "label": "SQL"},
        ],
        "topics_by_category": CODING_TOPICS_BY_CATEGORY,
        "all_topics": ALL_CODING_TOPICS,
        "difficulties": ["easy", "medium", "hard"],
    }


@router.get("/problems", response_model=List[CodingProblemSummary])
def list_coding_problems(
    language: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    topic: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(CodingProblem)
    if language and language.lower() in SUPPORTED_LANGUAGES:
        query = query.filter(CodingProblem.language == language.lower())
    if difficulty and difficulty.lower() in ("easy", "medium", "hard"):
        query = query.filter(CodingProblem.difficulty == difficulty.lower())
    if topic and topic.lower() != "all":
        query = query.filter(CodingProblem.topic.ilike(f"%{topic.strip()}%"))

    problems = query.order_by(CodingProblem.id.asc()).all()
    return [
        CodingProblemSummary(
            id=p.id,
            title=p.title,
            slug=p.slug,
            language=p.language,
            topic=p.topic,
            difficulty=p.difficulty,
            is_ai_generated=bool(p.is_ai_generated),
            generation_source=p.generation_source or "curated_bank",
        )
        for p in problems
    ]


@router.post("/generate", response_model=CodingGenerateResponse, status_code=status.HTTP_201_CREATED)
def generate_dynamic_problems(
    payload: CodingGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing_titles = [
        row[0]
        for row in db.query(CodingProblem.title)
        .filter(CodingProblem.language == payload.language)
        .all()
    ]
    exclude_titles = list(dict.fromkeys([*existing_titles, *(payload.exclude_titles or [])]))

    try:
        gen_result = generate_coding_problems(
            language=payload.language,
            topic=payload.topic,
            difficulty=payload.difficulty,
            count=payload.count,
            exclude_titles=exclude_titles,
        )
    except QuestionGenerationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    saved_details: List[CodingProblemDetail] = []
    for item in gen_result["problems"]:
        prob = CodingProblem(
            title=item["title"],
            slug=item["slug"],
            language=item["language"],
            topic=item["topic"],
            difficulty=item["difficulty"],
            description=item["description"],
            constraints=item.get("constraints", ""),
            examples_json=json.dumps(item.get("examples", [])),
            starter_code=item["starter_code"],
            solution_hint=item.get("solution_hint", ""),
            function_name=item.get("function_name"),
            schema_sql=item.get("schema_sql"),
            test_cases_json=json.dumps(item.get("test_cases", [])),
            is_ai_generated=bool(item.get("is_ai_generated", False)),
            generation_source=item.get("generation_source", "local_fallback"),
            created_by_user_id=current_user.id,
        )
        db.add(prob)
        db.flush()
        saved_details.append(_to_problem_detail(prob))

    db.commit()
    return CodingGenerateResponse(
        problems=saved_details,
        generation_source=gen_result["generation_source"],
        ai_notice=gen_result.get("ai_notice"),
    )


@router.get("/problems/{problem_id}", response_model=CodingProblemDetail)
def get_coding_problem_detail(
    problem_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    problem = db.query(CodingProblem).filter(CodingProblem.id == problem_id).first()
    if not problem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coding problem not found.")
    return _to_problem_detail(problem)


@router.post("/problems/{problem_id}/run", response_model=CodingRunResponse)
def run_coding_problem_sample(
    problem_id: int,
    payload: CodingSubmissionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    problem = db.query(CodingProblem).filter(CodingProblem.id == problem_id).first()
    if not problem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coding problem not found.")

    all_cases = json.loads(problem.test_cases_json or "[]")
    sample_cases = [tc for tc in all_cases if not tc.get("is_hidden")] or all_cases[:2]
    if not sample_cases:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No test cases configured.")

    execution = _execute_problem_cases(problem, payload.code, sample_cases)
    return CodingRunResponse(
        problem_id=problem.id,
        language=problem.language,
        passed_tests=execution["passed_tests"],
        total_tests=execution["total_tests"],
        score=execution["score"],
        status=execution["status"],
        compilation_error=execution.get("compilation_error"),
        runtime_error=execution.get("runtime_error"),
        stdout=execution.get("stdout", ""),
        results=execution["results"],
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
    if not test_cases:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No test cases configured.")

    execution = _execute_problem_cases(problem, payload.code, test_cases)

    submission = CodingSubmission(
        user_id=current_user.id,
        problem_id=problem.id,
        language=problem.language,
        code=payload.code,
        passed_tests=execution["passed_tests"],
        total_tests=execution["total_tests"],
        score=execution["score"],
        status=execution["status"],
        compilation_error=execution.get("compilation_error"),
        runtime_error=execution.get("runtime_error"),
        stdout=execution.get("stdout", ""),
        results_json=json.dumps(execution["results"]),
    )
    db.add(submission)

    db.add(
        PracticeHistory(
            user_id=current_user.id,
            activity_type="coding",
            topic=f"{problem.language.upper()} - {problem.topic}",
            reference_id=problem.id,
            score=execution["score"],
            summary=f"{problem.title} ({problem.language.upper()}): {execution['passed_tests']}/{execution['total_tests']} passed",
        )
    )

    db.commit()
    db.refresh(submission)

    # Mask expected/actual details for hidden cases unless overall run hit compilation/runtime block
    masked_results = []
    for item in execution["results"]:
        if item.get("is_hidden") and not item.get("passed"):
            masked_results.append(
                {
                    **item,
                    "input_display": "Hidden test case",
                    "expected_display": "Hidden",
                }
            )
        else:
            masked_results.append(item)

    return CodingSubmissionResponse(
        id=submission.id,
        problem_id=problem.id,
        language=problem.language,
        passed_tests=submission.passed_tests,
        total_tests=submission.total_tests,
        score=submission.score,
        status=submission.status,
        compilation_error=submission.compilation_error,
        runtime_error=submission.runtime_error,
        stdout=submission.stdout or "",
        results=masked_results,
        created_at=submission.created_at,
    )


@router.get("/submissions")
def list_coding_submissions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(CodingSubmission, CodingProblem)
        .join(CodingProblem, CodingSubmission.problem_id == CodingProblem.id)
        .filter(CodingSubmission.user_id == current_user.id)
        .order_by(CodingSubmission.created_at.desc())
        .limit(30)
        .all()
    )
    return [
        {
            "id": sub.id,
            "problem_id": sub.problem_id,
            "problem_title": prob.title,
            "language": sub.language,
            "passed_tests": sub.passed_tests,
            "total_tests": sub.total_tests,
            "score": sub.score,
            "status": sub.status,
            "created_at": sub.created_at,
        }
        for sub, prob in rows
    ]
