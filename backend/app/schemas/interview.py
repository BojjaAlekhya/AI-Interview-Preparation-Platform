from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class QuestionResponse(BaseModel):
    id: int
    title: str
    question_text: str
    category: str
    topic: str
    technical_skills: List[str] = []
    use_ai_generation: bool = True
    difficulty: str
    key_concepts: List[str]
    sample_answer: Optional[str] = None
    evaluation_rubric: Optional[str] = None

    class Config:
        from_attributes = True


class QuestionGenerateRequest(BaseModel):
    category: str = Field(..., pattern="^(technical|hr)$")
    topic: str = Field(default="all", min_length=1, max_length=80)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|hard)$")
    skill: Optional[str] = Field(default=None, max_length=80)
    count: int = Field(default=2, ge=1, le=6)
    exclude_titles: List[str] = []


class QuestionGenerateResponse(BaseModel):
    questions: List[QuestionResponse]
    generation_source: str
    ai_notice: Optional[str] = None


class TechnicalMCQResponse(BaseModel):
    id: int
    title: str
    question_text: str
    topic: str
    technical_skills: List[str] = []
    use_ai_generation: bool = True
    difficulty: str
    options: List[str]


class MCQSubmitRequest(BaseModel):
    mcq_id: int
    selected_index: int = Field(..., ge=0, le=3)


class MCQSubmitResponse(BaseModel):
    mcq_id: int
    is_correct: bool
    selected_index: int
    correct_index: int
    explanation: str


class PracticeAnswerSubmit(BaseModel):
    question_id: int
    answer_text: str = Field(..., min_length=5, max_length=8000)
    time_spent_seconds: int = Field(default=0, ge=0, le=7200)


class AnswerEvaluationResponse(BaseModel):
    answer_id: int
    question_id: int
    question_title: str
    topic: str
    similarity_score: float
    keyword_score: float
    relevance_score: float
    clarity_score: float
    technical_correctness_score: Optional[float] = None
    completeness_score: Optional[float] = None
    communication_score: Optional[float] = None
    logic_score: Optional[float] = None
    overall_score: float
    matched_keywords: List[str]
    missing_keywords: List[str]
    feedback: str
    sample_answer: str
    candidate_transcript: Optional[str] = None
    is_follow_up: bool = False
    created_at: Optional[datetime] = None


class MockStartRequest(BaseModel):
    session_type: str = Field(default="mixed", pattern="^(mixed|mock|technical|hr)$")
    job_role: str = Field(default="Software Engineer", max_length=100)
    experience_level: str = Field(default="Fresher", pattern="^(Fresher|Intermediate|Experienced)$")
    topic: str = Field(default="Mixed", max_length=80)
    technical_skills: List[str] = []
    use_ai_generation: bool = True
    difficulty: str = Field(default="medium", pattern="^(all|easy|medium|hard)$")
    num_questions: int = Field(default=5, ge=2, le=12)
    duration_minutes: int = Field(default=15, ge=5, le=60)
    voice_preference: Optional[str] = Field(default=None, max_length=120)


class InterviewTurnResponse(BaseModel):
    id: int
    turn_number: int
    base_question_id: Optional[int] = None
    is_follow_up: bool
    question_title: str
    question_text: str
    category: str
    topic: str
    technical_skills: List[str] = []
    use_ai_generation: bool = True
    difficulty: str
    expected_concepts: List[str] = []
    candidate_transcript: Optional[str] = None
    answer_source: str = "voice"
    similarity_score: Optional[float] = None
    keyword_score: Optional[float] = None
    relevance_score: Optional[float] = None
    technical_correctness_score: Optional[float] = None
    completeness_score: Optional[float] = None
    clarity_score: Optional[float] = None
    communication_score: Optional[float] = None
    logic_score: Optional[float] = None
    overall_score: Optional[float] = None
    matched_keywords: List[str] = []
    missing_keywords: List[str] = []
    feedback: str = ""
    reference_answer: Optional[str] = None
    generation_source: str = "local_question_bank"
    time_spent_seconds: int = 0
    answered_at: Optional[datetime] = None


class MockTurnSubmitRequest(BaseModel):
    turn_id: int
    transcript: str = Field(..., min_length=1, max_length=10000)
    answer_source: str = Field(default="voice", pattern="^(voice|text|edited_voice)$")
    time_spent_seconds: int = Field(default=0, ge=0, le=3600)


class MockTurnSubmitResponse(BaseModel):
    evaluated_turn: InterviewTurnResponse
    next_turn: Optional[InterviewTurnResponse] = None
    interview_completed: bool = False
    current_difficulty: str
    ai_notice: Optional[str] = None


class MockAnswerSubmit(BaseModel):
    question_id: int
    answer_text: str = Field(..., min_length=1, max_length=8000)
    time_spent_seconds: int = Field(default=0, ge=0, le=3600)


class MockCompleteRequest(BaseModel):
    time_taken_seconds: int = Field(default=0, ge=0, le=7200)


class MockSessionResponse(BaseModel):
    id: int
    session_type: str
    job_role: str = "Software Engineer"
    experience_level: str = "Fresher"
    topic: str
    technical_skills: List[str] = []
    use_ai_generation: bool = True
    difficulty: str
    current_difficulty: str = "medium"
    voice_preference: Optional[str] = None
    generation_mode: str = "local_adaptive"
    total_questions: int
    duration_seconds: int
    time_taken_seconds: int
    status: str
    overall_score: float
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    questions: List[QuestionResponse] = []
    turns: List[InterviewTurnResponse] = []
    answered_question_ids: List[int] = []
    ai_notice: Optional[str] = None


class StrongWeakAnswerItem(BaseModel):
    turn_number: int
    question_title: str
    topic: str
    overall_score: float
    candidate_transcript: str
    feedback: str
    suggested_answer: str


class MockResultResponse(BaseModel):
    session_id: int
    session_type: str = "mixed"
    job_role: str = "Software Engineer"
    experience_level: str = "Fresher"
    difficulty: str = "medium"
    duration_seconds: int = 900
    time_taken_seconds: int = 0
    total_questions: int = 0
    answered_questions: int = 0
    overall_score: float
    technical_accuracy: float
    relevance_score: float
    communication_score: float
    performance_tier: str
    readiness_assessment: str = ""
    strengths: List[str]
    weaknesses: List[str]
    recommendations: List[str]
    study_topics: List[str] = []
    strong_answers: List[StrongWeakAnswerItem] = []
    weak_answers: List[StrongWeakAnswerItem] = []
    turns: List[InterviewTurnResponse] = []
    answers: List[AnswerEvaluationResponse] = []
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
