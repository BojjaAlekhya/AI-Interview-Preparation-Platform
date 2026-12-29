from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.sql import func

from app.core.database import Base


class ResumeRecord(Base):
    __tablename__ = "resume_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(20), nullable=False)
    extracted_text = Column(Text, nullable=False)
    detected_skills_json = Column(Text, nullable=False, default="{}")
    keywords_json = Column(Text, nullable=False, default="[]")
    experience_summary = Column(Text, nullable=False, default="")
    projects_summary = Column(Text, nullable=False, default="")
    education_summary = Column(Text, nullable=False, default="")
    resume_score = Column(Float, nullable=False, default=0.0)
    jd_match_score = Column(Float, nullable=True)
    missing_skills_json = Column(Text, nullable=False, default="[]")
    suggestions_json = Column(Text, nullable=False, default="[]")
    generated_questions_json = Column(Text, nullable=False, default="[]")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class CodingProblem(Base):
    __tablename__ = "coding_problems"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    slug = Column(String(120), unique=True, index=True, nullable=False)
    language = Column(String(20), index=True, nullable=False)  # c | cpp | java | python | sql
    topic = Column(String(80), index=True, nullable=False)
    difficulty = Column(String(20), index=True, nullable=False, default="easy")
    description = Column(Text, nullable=False)
    constraints = Column(Text, nullable=False, default="")
    examples_json = Column(Text, nullable=False, default="[]")
    starter_code = Column(Text, nullable=False)
    solution_hint = Column(Text, nullable=False, default="")
    function_name = Column(String(100), nullable=True)
    schema_sql = Column(Text, nullable=True)
    test_cases_json = Column(Text, nullable=False, default="[]")
    is_ai_generated = Column(Boolean, nullable=False, default=False)
    generation_source = Column(String(40), nullable=False, default="curated_bank")
    created_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class CodingSubmission(Base):
    __tablename__ = "coding_submissions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    problem_id = Column(Integer, ForeignKey("coding_problems.id", ondelete="CASCADE"), index=True, nullable=False)
    language = Column(String(20), nullable=False)
    code = Column(Text, nullable=False)
    passed_tests = Column(Integer, nullable=False, default=0)
    total_tests = Column(Integer, nullable=False, default=0)
    score = Column(Float, nullable=False, default=0.0)
    status = Column(String(30), nullable=False, default="failed")  # passed | partial | failed | error | compilation_error | runtime_error
    compilation_error = Column(Text, nullable=True)
    runtime_error = Column(Text, nullable=True)
    stdout = Column(Text, nullable=True)
    results_json = Column(Text, nullable=False, default="[]")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class PracticeHistory(Base):
    __tablename__ = "practice_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    activity_type = Column(String(40), index=True, nullable=False)  # technical | hr | mock_interview | resume | coding
    topic = Column(String(100), nullable=False, default="General")
    reference_id = Column(Integer, nullable=True)
    score = Column(Float, nullable=True)
    summary = Column(String(255), nullable=False, default="")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
