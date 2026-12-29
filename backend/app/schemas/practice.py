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


class CodingExample(BaseModel):
    input: str = ""
    output: str = ""
    explanation: str = ""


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
    is_ai_generated: bool = False
    generation_source: str = "curated_bank"


class CodingProblemDetail(CodingProblemSummary):
    description: str
    constraints: str = ""
    examples: List[CodingExample] = []
    starter_code: str
    solution_hint: str
    schema_sql: Optional[str] = None
    visible_test_cases: List[CodingTestCasePublic]


class CodingGenerateRequest(BaseModel):
    language: str = Field(default="python", pattern="^(c|cpp|java|python|sql)$")
    topic: str = Field(default="Arrays", min_length=1, max_length=80)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")
    count: int = Field(default=3, ge=1, le=10)
    exclude_titles: List[str] = []


class CodingGenerateResponse(BaseModel):
    problems: List[CodingProblemDetail]
    generation_source: str
    ai_notice: Optional[str] = None


class CodingSubmissionRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=25000)


class CodingTestCaseResult(BaseModel):
    name: str
    passed: bool
    is_hidden: bool = False
    input_display: str
    expected_display: str
    actual_display: str
    error: Optional[str] = None


class CodingRunResponse(BaseModel):
    problem_id: int
    language: str
    passed_tests: int
    total_tests: int
    score: float
    status: str
    compilation_error: Optional[str] = None
    runtime_error: Optional[str] = None
    stdout: str = ""
    results: List[CodingTestCaseResult]


class CodingSubmissionResponse(BaseModel):
    id: int
    problem_id: int
    language: str
    passed_tests: int
    total_tests: int
    score: float
    status: str
    compilation_error: Optional[str] = None
    runtime_error: Optional[str] = None
    stdout: str = ""
    results: List[CodingTestCaseResult]
    created_at: Optional[datetime] = None


class PracticeHistoryItem(BaseModel):
    id: int
    activity_type: str
    topic: str
    score: Optional[float] = None
    summary: str
    created_at: Optional[datetime] = None
