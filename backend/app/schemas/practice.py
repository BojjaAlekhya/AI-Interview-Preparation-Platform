from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ResumeAnalysisResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    resume_score: float
    jd_match_score: Optional[float] = None
    missing_skills: List[str] = []
    detected_skills: Dict[str, List[str]]
    top_keywords: List[Dict[str, Any]]
    experience_summary: str
    projects_summary: str
    education_summary: str
    suggestions: List[str]
    generated_questions: List[Dict[str, Any]]
    text_preview: str
    created_at: Optional[datetime] = None


class CodingTestCasePublic(BaseModel):
    name: str
    input_display: str
    expected_display: str


class CodingProblemSummary(BaseModel):
    id: int
    title: str
    slug: str
    language: str
    topic: str
    difficulty: str


class CodingProblemDetail(CodingProblemSummary):
    description: str
    starter_code: str
    solution_hint: str
    schema_sql: Optional[str] = None
    visible_test_cases: List[CodingTestCasePublic] = []


class CodingSubmissionRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=20000)


class CodingTestCaseResult(BaseModel):
    name: str
    passed: bool
    is_hidden: bool = False
    input_display: str
    expected_display: str
    actual_display: str
    error: Optional[str] = None


class CodingSubmissionResponse(BaseModel):
    id: int
    problem_id: int
    language: str
    passed_tests: int
    total_tests: int
    score: float
    status: str
    results: List[CodingTestCaseResult]
    created_at: Optional[datetime] = None


class PracticeHistoryItem(BaseModel):
    id: int
    activity_type: str
    topic: str
    score: Optional[float] = None
    summary: str
    created_at: Optional[datetime] = None
