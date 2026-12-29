from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.sql import func

from app.core.database import Base


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), unique=True, nullable=False)
    question_text = Column(Text, nullable=False)
    category = Column(String(30), index=True, nullable=False)  # technical | hr
    topic = Column(String(80), index=True, nullable=False)
    difficulty = Column(String(20), index=True, nullable=False, default="medium")
    sample_answer = Column(Text, nullable=False)
    key_concepts = Column(Text, nullable=False)  # JSON array of keywords/concepts
    evaluation_rubric = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class TechnicalMCQ(Base):
    __tablename__ = "technical_mcqs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), unique=True, nullable=False)
    question_text = Column(Text, nullable=False)
    topic = Column(String(80), index=True, nullable=False)
    difficulty = Column(String(20), index=True, nullable=False, default="medium")
    options_json = Column(Text, nullable=False)  # JSON list of 4 options
    correct_index = Column(Integer, nullable=False)
    explanation = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    session_type = Column(String(30), nullable=False, default="mixed")  # mixed | technical | hr
    job_role = Column(String(100), nullable=False, default="Software Engineer")
    experience_level = Column(String(50), nullable=False, default="Fresher")
    topic = Column(String(80), nullable=False, default="Mixed")
    technical_skills = Column(Text, nullable=False, default="[]")
    use_ai_generation = Column(Boolean, nullable=False, default=True)
    difficulty = Column(String(20), nullable=False, default="medium")
    current_difficulty = Column(String(20), nullable=False, default="medium")
    voice_preference = Column(String(120), nullable=True)
    generation_mode = Column(String(40), nullable=False, default="local_adaptive")
    total_questions = Column(Integer, nullable=False, default=5)
    duration_seconds = Column(Integer, nullable=False, default=900)
    time_taken_seconds = Column(Integer, nullable=False, default=0)
    status = Column(String(20), nullable=False, default="in_progress")  # in_progress | completed
    question_ids_json = Column(Text, nullable=False, default="[]")
    overall_score = Column(Float, nullable=False, default=0.0)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)


class InterviewTurn(Base):
    __tablename__ = "interview_turns"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("interview_sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    turn_number = Column(Integer, nullable=False)
    base_question_id = Column(Integer, ForeignKey("interview_questions.id", ondelete="SET NULL"), nullable=True)
    is_follow_up = Column(Boolean, nullable=False, default=False)
    parent_turn_id = Column(Integer, nullable=True)
    question_title = Column(String(200), nullable=False)
    question_text = Column(Text, nullable=False)
    category = Column(String(30), nullable=False, default="technical")
    topic = Column(String(80), nullable=False, default="General")
    difficulty = Column(String(20), nullable=False, default="medium")
    expected_concepts_json = Column(Text, nullable=False, default="[]")
    reference_answer = Column(Text, nullable=False, default="")
    candidate_transcript = Column(Text, nullable=True)
    answer_source = Column(String(20), nullable=False, default="voice")  # voice | text | edited_voice
    time_spent_seconds = Column(Integer, nullable=False, default=0)
    similarity_score = Column(Float, nullable=True)
    keyword_score = Column(Float, nullable=True)
    relevance_score = Column(Float, nullable=True)
    technical_correctness_score = Column(Float, nullable=True)
    completeness_score = Column(Float, nullable=True)
    clarity_score = Column(Float, nullable=True)
    communication_score = Column(Float, nullable=True)
    logic_score = Column(Float, nullable=True)
    overall_score = Column(Float, nullable=True)
    matched_keywords_json = Column(Text, nullable=False, default="[]")
    missing_keywords_json = Column(Text, nullable=False, default="[]")
    feedback = Column(Text, nullable=False, default="")
    generation_source = Column(String(40), nullable=False, default="local_question_bank")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    answered_at = Column(DateTime(timezone=True), nullable=True)


class UserAnswer(Base):
    __tablename__ = "user_answers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    session_id = Column(Integer, ForeignKey("interview_sessions.id", ondelete="SET NULL"), index=True, nullable=True)
    question_id = Column(Integer, ForeignKey("interview_questions.id", ondelete="CASCADE"), index=True, nullable=False)
    answer_text = Column(Text, nullable=False)
    similarity_score = Column(Float, nullable=False, default=0.0)
    keyword_score = Column(Float, nullable=False, default=0.0)
    relevance_score = Column(Float, nullable=False, default=0.0)
    clarity_score = Column(Float, nullable=False, default=0.0)
    overall_score = Column(Float, nullable=False, default=0.0)
    matched_keywords_json = Column(Text, nullable=False, default="[]")
    missing_keywords_json = Column(Text, nullable=False, default="[]")
    feedback = Column(Text, nullable=False, default="")
    time_spent_seconds = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class InterviewResult(Base):
    __tablename__ = "interview_results"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("interview_sessions.id", ondelete="CASCADE"), unique=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    overall_score = Column(Float, nullable=False, default=0.0)
    technical_accuracy = Column(Float, nullable=False, default=0.0)
    relevance_score = Column(Float, nullable=False, default=0.0)
    communication_score = Column(Float, nullable=False, default=0.0)
    strengths_json = Column(Text, nullable=False, default="[]")
    weaknesses_json = Column(Text, nullable=False, default="[]")
    recommendations_json = Column(Text, nullable=False, default="[]")
    strong_answers_json = Column(Text, nullable=False, default="[]")
    weak_answers_json = Column(Text, nullable=False, default="[]")
    study_topics_json = Column(Text, nullable=False, default="[]")
    readiness_assessment = Column(Text, nullable=False, default="")
    performance_tier = Column(String(40), nullable=False, default="Needs Practice")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
