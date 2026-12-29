import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.ml.answer_evaluator import answer_evaluator
from app.models.interview import InterviewQuestion, TechnicalMCQ, UserAnswer
from app.models.practice import PracticeHistory
from app.models.user import User
from app.schemas.interview import (
    AnswerEvaluationResponse,
    MCQSubmitRequest,
    MCQSubmitResponse,
    PracticeAnswerSubmit,
    QuestionGenerateRequest,
    QuestionGenerateResponse,
    QuestionResponse,
    TechnicalMCQResponse,
)
from app.services.coding_ai_generator import QuestionGenerationError
from app.services.question_ai_generator import generate_interview_questions

router = APIRouter(prefix="/api/questions", tags=["Interview Questions"])


def _to_question_response(q: InterviewQuestion, include_sample: bool = True) -> QuestionResponse:
    return QuestionResponse(
        id=q.id,
        title=q.title,
        question_text=q.question_text,
        category=q.category,
        topic=q.topic,
        difficulty=q.difficulty,
        key_concepts=json.loads(q.key_concepts or "[]"),
        sample_answer=q.sample_answer if include_sample else None,
        evaluation_rubric=q.evaluation_rubric,
    )


@router.get("", response_model=List[QuestionResponse])
def list_questions(
    category: Optional[str] = Query(default=None),
    topic: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(InterviewQuestion)
    if category and category != "all":
        query = query.filter(InterviewQuestion.category == category.lower())
    if topic and topic != "all":
        query = query.filter(InterviewQuestion.topic == topic)
    if difficulty and difficulty != "all":
        query = query.filter(InterviewQuestion.difficulty == difficulty.lower())
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            InterviewQuestion.title.ilike(pattern)
            | InterviewQuestion.question_text.ilike(pattern)
            | InterviewQuestion.topic.ilike(pattern)
        )
    questions = query.order_by(InterviewQuestion.id.asc()).all()
    return [_to_question_response(q, include_sample=True) for q in questions]


@router.get("/topics")
def list_topics(
    category: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(InterviewQuestion)
    if category and category != "all":
        query = query.filter(InterviewQuestion.category == category.lower())
    rows = query.all()
    counts = {}
    for q in rows:
        counts[q.topic] = counts.get(q.topic, 0) + 1
    return [{"topic": k, "count": v} for k, v in counts.items()]


@router.post("/generate", response_model=QuestionGenerateResponse, status_code=status.HTTP_201_CREATED)
def generate_dynamic_interview_questions(
    payload: QuestionGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing_titles = [
        row[0]
        for row in db.query(InterviewQuestion.title)
        .filter(InterviewQuestion.category == payload.category.lower())
        .all()
    ]
    exclude_titles = list(dict.fromkeys([*existing_titles, *(payload.exclude_titles or [])]))

    try:
        gen_result = generate_interview_questions(
            category=payload.category,
            topic=payload.topic,
            difficulty=payload.difficulty,
            count=payload.count,
            skill=payload.skill,
            exclude_titles=exclude_titles,
        )
    except QuestionGenerationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    saved: List[QuestionResponse] = []
    for item in gen_result["questions"]:
        q = InterviewQuestion(
            title=item["title"],
            question_text=item["question_text"],
            category=item["category"],
            topic=item["topic"],
            difficulty=item["difficulty"],
            sample_answer=item["sample_answer"],
            key_concepts=json.dumps(item["key_concepts"]),
            evaluation_rubric=item.get("evaluation_rubric"),
        )
        db.add(q)
        db.flush()
        saved.append(_to_question_response(q, include_sample=True))

    db.commit()
    return QuestionGenerateResponse(
        questions=saved,
        generation_source=gen_result["generation_source"],
        ai_notice=gen_result.get("ai_notice"),
    )


@router.get("/mcqs", response_model=List[TechnicalMCQResponse])
def list_technical_mcqs(
    topic: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(TechnicalMCQ)
    if topic and topic != "all":
        query = query.filter(TechnicalMCQ.topic == topic)
    if difficulty and difficulty != "all":
        query = query.filter(TechnicalMCQ.difficulty == difficulty.lower())
    mcqs = query.order_by(TechnicalMCQ.id.asc()).all()
    return [
        TechnicalMCQResponse(
            id=m.id,
            title=m.title,
            question_text=m.question_text,
            topic=m.topic,
            difficulty=m.difficulty,
            options=json.loads(m.options_json or "[]"),
        )
        for m in mcqs
    ]


@router.post("/mcqs/submit", response_model=MCQSubmitResponse)
def submit_technical_mcq(
    payload: MCQSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mcq = db.query(TechnicalMCQ).filter(TechnicalMCQ.id == payload.mcq_id).first()
    if not mcq:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="MCQ not found.")

    is_correct = payload.selected_index == mcq.correct_index
    db.add(
        PracticeHistory(
            user_id=current_user.id,
            activity_type="technical_mcq",
            topic=mcq.topic,
            reference_id=mcq.id,
            score=100.0 if is_correct else 0.0,
            summary=f"MCQ ({'Correct' if is_correct else 'Incorrect'}): {mcq.title}",
        )
    )
    db.commit()

    return MCQSubmitResponse(
        mcq_id=mcq.id,
        is_correct=is_correct,
        selected_index=payload.selected_index,
        correct_index=mcq.correct_index,
        explanation=mcq.explanation,
    )


@router.post("/practice/submit", response_model=AnswerEvaluationResponse)
def submit_practice_answer(
    payload: PracticeAnswerSubmit,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    question = db.query(InterviewQuestion).filter(InterviewQuestion.id == payload.question_id).first()
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found.",
        )

    all_questions = db.query(InterviewQuestion).all()
    corpus = [f"{q.question_text} {q.sample_answer}" for q in all_questions]
    key_concepts = json.loads(question.key_concepts or "[]")

    evaluation = answer_evaluator.evaluate(
        question_text=question.question_text,
        sample_answer=question.sample_answer,
        key_concepts=key_concepts,
        user_answer=payload.answer_text,
        category=question.category,
        corpus_texts=corpus,
    )

    record = UserAnswer(
        user_id=current_user.id,
        question_id=question.id,
        answer_text=payload.answer_text.strip(),
        similarity_score=evaluation["similarity_score"],
        keyword_score=evaluation["keyword_score"],
        relevance_score=evaluation["relevance_score"],
        clarity_score=evaluation["clarity_score"],
        overall_score=evaluation["overall_score"],
        matched_keywords_json=json.dumps(evaluation["matched_keywords"]),
        missing_keywords_json=json.dumps(evaluation["missing_keywords"]),
        feedback=evaluation["feedback"],
        time_spent_seconds=payload.time_spent_seconds,
    )
    db.add(record)
    db.flush()

    db.add(
        PracticeHistory(
            user_id=current_user.id,
            activity_type=question.category,
            topic=question.topic,
            reference_id=record.id,
            score=evaluation["overall_score"],
            summary=f"Practiced: {question.title}",
        )
    )
    db.commit()
    db.refresh(record)

    return AnswerEvaluationResponse(
        answer_id=record.id,
        question_id=question.id,
        question_title=question.title,
        topic=question.topic,
        similarity_score=record.similarity_score,
        keyword_score=record.keyword_score,
        relevance_score=record.relevance_score,
        clarity_score=record.clarity_score,
        overall_score=record.overall_score,
        matched_keywords=evaluation["matched_keywords"],
        missing_keywords=evaluation["missing_keywords"],
        feedback=record.feedback,
        sample_answer=question.sample_answer,
        created_at=record.created_at,
    )


@router.get("/practice/history", response_model=List[AnswerEvaluationResponse])
def get_practice_history(
    category: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    answers = (
        db.query(UserAnswer)
        .filter(UserAnswer.user_id == current_user.id)
        .order_by(UserAnswer.created_at.desc())
        .limit(30)
        .all()
    )
    q_map = {q.id: q for q in db.query(InterviewQuestion).all()}
    output: List[AnswerEvaluationResponse] = []
    for ans in answers:
        q = q_map.get(ans.question_id)
        if not q:
            continue
        if category and q.category != category.lower():
            continue
        output.append(
            AnswerEvaluationResponse(
                answer_id=ans.id,
                question_id=q.id,
                question_title=q.title,
                topic=q.topic,
                similarity_score=ans.similarity_score,
                keyword_score=ans.keyword_score,
                relevance_score=ans.relevance_score,
                clarity_score=ans.clarity_score,
                overall_score=ans.overall_score,
                matched_keywords=json.loads(ans.matched_keywords_json or "[]"),
                missing_keywords=json.loads(ans.missing_keywords_json or "[]"),
                feedback=ans.feedback,
                sample_answer=q.sample_answer,
                created_at=ans.created_at,
            )
        )
    return output
