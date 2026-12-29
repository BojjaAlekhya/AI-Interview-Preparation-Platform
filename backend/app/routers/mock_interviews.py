from datetime import datetime, timezone
import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import OPENAI_API_KEY
from app.core.database import get_db
from app.core.security import get_current_user
from app.ml.answer_evaluator import answer_evaluator
from app.models.interview import (
    InterviewQuestion,
    InterviewResult,
    InterviewSession,
    InterviewTurn,
    UserAnswer,
)
from app.models.practice import PracticeHistory
from app.models.user import User
from app.schemas.interview import (
    AnswerEvaluationResponse,
    InterviewTurnResponse,
    MockAnswerSubmit,
    MockCompleteRequest,
    MockResultResponse,
    MockSessionResponse,
    MockStartRequest,
    MockTurnSubmitRequest,
    MockTurnSubmitResponse,
    QuestionResponse,
    StrongWeakAnswerItem,
)
from app.services.ai_interviewer import ai_interviewer_service
from app.services.interview_question_generator import pick_next_interview_question

router = APIRouter(prefix="/api/mock-interviews", tags=["Mock Interviews"])


def _turn_to_response(turn: InterviewTurn, reveal_reference: bool = False) -> InterviewTurnResponse:
    return InterviewTurnResponse(
        id=turn.id,
        turn_number=turn.turn_number,
        base_question_id=turn.base_question_id,
        is_follow_up=turn.is_follow_up,
        question_title=turn.question_title,
        question_text=turn.question_text,
        category=turn.category,
        topic=turn.topic,
        difficulty=turn.difficulty,
        expected_concepts=json.loads(turn.expected_concepts_json or "[]"),
        candidate_transcript=turn.candidate_transcript,
        answer_source=turn.answer_source,
        similarity_score=turn.similarity_score,
        keyword_score=turn.keyword_score,
        relevance_score=turn.relevance_score,
        technical_correctness_score=turn.technical_correctness_score,
        completeness_score=turn.completeness_score,
        clarity_score=turn.clarity_score,
        communication_score=turn.communication_score,
        logic_score=turn.logic_score,
        overall_score=turn.overall_score,
        matched_keywords=json.loads(turn.matched_keywords_json or "[]"),
        missing_keywords=json.loads(turn.missing_keywords_json or "[]"),
        feedback=turn.feedback or "",
        reference_answer=turn.reference_answer if (reveal_reference or turn.answered_at is not None) else None,
        generation_source=turn.generation_source,
        time_spent_seconds=turn.time_spent_seconds,
        answered_at=turn.answered_at,
    )


def _build_session_response(
    session: InterviewSession,
    turns: List[InterviewTurn],
    questions: List[InterviewQuestion],
    answered_ids: List[int],
    ai_notice: Optional[str] = None,
) -> MockSessionResponse:
    hide_sample = session.status != "completed"
    return MockSessionResponse(
        id=session.id,
        session_type=session.session_type,
        job_role=session.job_role,
        experience_level=session.experience_level,
        topic=session.topic,
        technical_skills=json.loads(getattr(session, "technical_skills", "[]") or "[]"),
        use_ai_generation=bool(getattr(session, "use_ai_generation", True)),
        difficulty=session.difficulty,
        current_difficulty=session.current_difficulty,
        voice_preference=session.voice_preference,
        generation_mode=session.generation_mode,
        total_questions=session.total_questions,
        duration_seconds=session.duration_seconds,
        time_taken_seconds=session.time_taken_seconds,
        status=session.status,
        overall_score=session.overall_score,
        started_at=session.started_at,
        completed_at=session.completed_at,
        questions=[
            QuestionResponse(
                id=q.id,
                title=q.title,
                question_text=q.question_text,
                category=q.category,
                topic=q.topic,
                difficulty=q.difficulty,
                key_concepts=json.loads(q.key_concepts or "[]"),
                sample_answer=None if hide_sample else q.sample_answer,
            )
            for q in questions
        ],
        turns=[_turn_to_response(t, reveal_reference=not hide_sample) for t in turns],
        answered_question_ids=answered_ids,
        ai_notice=ai_notice,
    )


def _normalized_track(session_type: str) -> str:
    return "mixed" if session_type in ("mock", "mixed") else session_type


@router.post("/start", response_model=MockSessionResponse, status_code=status.HTTP_201_CREATED)
def start_mock_interview(
    payload: MockStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    track = _normalized_track(payload.session_type)
    initial_diff = "medium" if payload.difficulty == "all" else payload.difficulty

    query = db.query(InterviewQuestion)
    if track in ("technical", "hr"):
        query = query.filter(InterviewQuestion.category == track)
    if payload.topic and payload.topic.lower() not in ("mixed", "all"):
        query = query.filter(InterviewQuestion.topic == payload.topic)

    pool = query.all()
    if not pool:
        fallback_q = db.query(InterviewQuestion)
        if track in ("technical", "hr"):
            fallback_q = fallback_q.filter(InterviewQuestion.category == track)
        pool = fallback_q.all()

    if not pool:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No questions available for the selected configuration.",
        )

    skills_list = [s.strip() for s in (payload.technical_skills or []) if s and s.strip()]
    dynamic_spec, ai_notice = pick_next_interview_question(
        pool=pool,
        session_type=track,
        job_role=payload.job_role,
        experience_level=payload.experience_level,
        technical_skills=skills_list,
        target_difficulty=initial_diff,
        asked_question_ids=[],
        asked_titles=[],
        turn_number=1,
        use_ai_generation=payload.use_ai_generation,
    )

    first_q = None
    if dynamic_spec and dynamic_spec.get("base_question_id"):
        first_q = next((q for q in pool if q.id == dynamic_spec["base_question_id"]), None)
    elif not dynamic_spec:
        first_q = ai_interviewer_service.select_question(
            pool=pool,
            session_type=track,
            job_role=payload.job_role,
            target_difficulty=initial_diff,
            asked_question_ids=[],
            turn_number=1,
        )
        if first_q:
            dynamic_spec = {
                "base_question_id": first_q.id,
                "title": first_q.title,
                "question_text": first_q.question_text,
                "category": first_q.category,
                "topic": first_q.topic,
                "difficulty": first_q.difficulty,
                "expected_concepts": json.loads(first_q.key_concepts or "[]"),
                "reference_answer": first_q.sample_answer,
                "generation_source": "local_question_bank",
            }

    if not dynamic_spec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Could not select opening question.")

    generation_mode = "openai_adaptive" if (payload.use_ai_generation and OPENAI_API_KEY) else "local_adaptive"
    session = InterviewSession(
        user_id=current_user.id,
        session_type=track,
        job_role=payload.job_role,
        experience_level=payload.experience_level,
        topic=payload.topic,
        technical_skills=json.dumps(skills_list),
        use_ai_generation=payload.use_ai_generation,
        difficulty=payload.difficulty,
        current_difficulty=initial_diff,
        voice_preference=payload.voice_preference,
        generation_mode=generation_mode,
        total_questions=payload.num_questions,
        duration_seconds=payload.duration_minutes * 60,
        status="in_progress",
        question_ids_json=json.dumps([first_q.id] if first_q else []),
    )
    db.add(session)
    db.flush()

    opening_turn = InterviewTurn(
        session_id=session.id,
        user_id=current_user.id,
        turn_number=1,
        base_question_id=dynamic_spec.get("base_question_id"),
        is_follow_up=False,
        question_title=dynamic_spec["title"],
        question_text=dynamic_spec["question_text"],
        category=dynamic_spec["category"],
        topic=dynamic_spec["topic"],
        difficulty=dynamic_spec["difficulty"],
        expected_concepts_json=json.dumps(dynamic_spec.get("expected_concepts") or []),
        reference_answer=dynamic_spec.get("reference_answer") or "",
        generation_source=dynamic_spec.get("generation_source", "local_question_bank"),
    )
    db.add(opening_turn)
    db.commit()
    db.refresh(session)
    db.refresh(opening_turn)

    return _build_session_response(
        session,
        [opening_turn],
        [first_q] if first_q else [],
        [],
        ai_notice=ai_notice,
    )


@router.get("/history")
def get_mock_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == current_user.id)
        .order_by(InterviewSession.started_at.desc())
        .limit(40)
        .all()
    )
    results_map = {
        r.session_id: r
        for r in db.query(InterviewResult).filter(InterviewResult.user_id == current_user.id).all()
    }
    turns_counts = {}
    for t in db.query(InterviewTurn).filter(InterviewTurn.user_id == current_user.id).all():
        if t.answered_at is not None:
            turns_counts[t.session_id] = turns_counts.get(t.session_id, 0) + 1

    history = []
    for s in sessions:
        res = results_map.get(s.id)
        history.append(
            {
                "id": s.id,
                "session_type": s.session_type,
                "job_role": s.job_role,
                "experience_level": s.experience_level,
                "topic": s.topic,
                "difficulty": s.difficulty,
                "total_questions": s.total_questions,
                "answered_questions": turns_counts.get(s.id, 0),
                "duration_seconds": s.duration_seconds,
                "time_taken_seconds": s.time_taken_seconds,
                "status": s.status,
                "overall_score": s.overall_score,
                "technical_accuracy": res.technical_accuracy if res else 0.0,
                "communication_score": res.communication_score if res else 0.0,
                "relevance_score": res.relevance_score if res else 0.0,
                "performance_tier": res.performance_tier if res else ("In Progress" if s.status == "in_progress" else "Completed"),
                "started_at": s.started_at,
                "completed_at": s.completed_at,
            }
        )
    return history


@router.get("/{session_id}", response_model=MockSessionResponse)
def get_mock_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mock session not found.")

    turns = (
        db.query(InterviewTurn)
        .filter(InterviewTurn.session_id == session.id, InterviewTurn.user_id == current_user.id)
        .order_by(InterviewTurn.turn_number.asc())
        .all()
    )
    q_ids = json.loads(session.question_ids_json or "[]")
    q_map = (
        {q.id: q for q in db.query(InterviewQuestion).filter(InterviewQuestion.id.in_(q_ids)).all()}
        if q_ids
        else {}
    )
    ordered_questions = [q_map[qid] for qid in q_ids if qid in q_map]
    answered_ids = [t.base_question_id for t in turns if t.answered_at is not None and t.base_question_id]
    return _build_session_response(session, turns, ordered_questions, answered_ids)


@router.post("/{session_id}/turn", response_model=MockTurnSubmitResponse)
def submit_interview_turn(
    session_id: int,
    payload: MockTurnSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview session not found.")
    if session.status == "completed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Interview session is already completed.")

    turn = (
        db.query(InterviewTurn)
        .filter(
            InterviewTurn.id == payload.turn_id,
            InterviewTurn.session_id == session.id,
            InterviewTurn.user_id == current_user.id,
        )
        .first()
    )
    if not turn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview turn not found.")

    all_questions = db.query(InterviewQuestion).all()
    corpus = [f"{q.question_text} {q.sample_answer}" for q in all_questions]
    expected_concepts = json.loads(turn.expected_concepts_json or "[]")

    evaluation = answer_evaluator.evaluate(
        question_text=turn.question_text,
        sample_answer=turn.reference_answer or turn.question_text,
        key_concepts=expected_concepts,
        user_answer=payload.transcript,
        category=turn.category,
        corpus_texts=corpus,
    )

    turn.candidate_transcript = payload.transcript.strip()
    turn.answer_source = payload.answer_source
    turn.time_spent_seconds = payload.time_spent_seconds
    turn.similarity_score = evaluation["similarity_score"]
    turn.keyword_score = evaluation["keyword_score"]
    turn.relevance_score = evaluation["relevance_score"]
    turn.technical_correctness_score = evaluation["technical_correctness_score"]
    turn.completeness_score = evaluation["completeness_score"]
    turn.clarity_score = evaluation["clarity_score"]
    turn.communication_score = evaluation["communication_score"]
    turn.logic_score = evaluation["logic_score"]
    turn.overall_score = evaluation["overall_score"]
    turn.matched_keywords_json = json.dumps(evaluation["matched_keywords"])
    turn.missing_keywords_json = json.dumps(evaluation["missing_keywords"])
    turn.feedback = evaluation["feedback"]
    turn.answered_at = datetime.now(timezone.utc)

    # Also log to UserAnswer when linked to a base question so platform analytics stay unified
    if turn.base_question_id:
        db.add(
            UserAnswer(
                user_id=current_user.id,
                session_id=session.id,
                question_id=turn.base_question_id,
                answer_text=turn.candidate_transcript,
                similarity_score=evaluation["similarity_score"],
                keyword_score=evaluation["keyword_score"],
                relevance_score=evaluation["relevance_score"],
                clarity_score=evaluation["clarity_score"],
                overall_score=evaluation["overall_score"],
                matched_keywords_json=turn.matched_keywords_json,
                missing_keywords_json=turn.missing_keywords_json,
                feedback=turn.feedback,
                time_spent_seconds=payload.time_spent_seconds,
            )
        )

    # Adaptive difficulty update
    next_difficulty = ai_interviewer_service.adjust_difficulty(
        session.current_difficulty or "medium",
        evaluation["overall_score"],
    )
    session.current_difficulty = next_difficulty

    existing_turns = (
        db.query(InterviewTurn)
        .filter(InterviewTurn.session_id == session.id, InterviewTurn.user_id == current_user.id)
        .order_by(InterviewTurn.turn_number.asc())
        .all()
    )
    turns_count = len(existing_turns)

    next_turn_obj: Optional[InterviewTurn] = None
    interview_completed = False
    ai_notice: Optional[str] = None

    if turns_count >= session.total_questions:
        interview_completed = True
    else:
        next_num = turns_count + 1
        if ai_interviewer_service.should_ask_followup(turn, evaluation, turns_count, session.total_questions):
            followup_spec = ai_interviewer_service.build_followup_turn(
                last_turn=turn,
                last_eval=evaluation,
                job_role=session.job_role,
                experience_level=session.experience_level,
                next_difficulty=next_difficulty,
            )
            next_turn_obj = InterviewTurn(
                session_id=session.id,
                user_id=current_user.id,
                turn_number=next_num,
                base_question_id=followup_spec["base_question_id"],
                is_follow_up=True,
                parent_turn_id=turn.id,
                question_title=followup_spec["title"],
                question_text=followup_spec["question_text"],
                category=followup_spec["category"],
                topic=followup_spec["topic"],
                difficulty=followup_spec["difficulty"],
                expected_concepts_json=json.dumps(followup_spec["expected_concepts"]),
                reference_answer=followup_spec["reference_answer"],
                generation_source=followup_spec["generation_source"],
            )
            db.add(next_turn_obj)
        else:
            asked_q_ids = [t.base_question_id for t in existing_turns if t.base_question_id]
            asked_titles = [t.question_title for t in existing_turns if t.question_title]
            pool = all_questions
            if session.topic and session.topic.lower() not in ("mixed", "all"):
                topic_pool = [q for q in all_questions if q.topic == session.topic]
                if topic_pool:
                    pool = topic_pool

            skills_list = json.loads(getattr(session, "technical_skills", "[]") or "[]")
            use_ai = bool(getattr(session, "use_ai_generation", True))
            dynamic_next, ai_notice = pick_next_interview_question(
                pool=pool,
                session_type=_normalized_track(session.session_type),
                job_role=session.job_role,
                experience_level=session.experience_level,
                technical_skills=skills_list,
                target_difficulty=next_difficulty,
                asked_question_ids=asked_q_ids,
                asked_titles=asked_titles,
                turn_number=next_num,
                use_ai_generation=use_ai,
                previous_transcript=turn.candidate_transcript,
            )

            if dynamic_next:
                if dynamic_next.get("base_question_id"):
                    q_ids = json.loads(session.question_ids_json or "[]")
                    if dynamic_next["base_question_id"] not in q_ids:
                        q_ids.append(dynamic_next["base_question_id"])
                        session.question_ids_json = json.dumps(q_ids)

                next_turn_obj = InterviewTurn(
                    session_id=session.id,
                    user_id=current_user.id,
                    turn_number=next_num,
                    base_question_id=dynamic_next.get("base_question_id"),
                    is_follow_up=False,
                    question_title=dynamic_next["title"],
                    question_text=dynamic_next["question_text"],
                    category=dynamic_next["category"],
                    topic=dynamic_next["topic"],
                    difficulty=dynamic_next["difficulty"],
                    expected_concepts_json=json.dumps(dynamic_next.get("expected_concepts") or []),
                    reference_answer=dynamic_next.get("reference_answer") or "",
                    generation_source=dynamic_next.get("generation_source", "local_question_bank"),
                )
                db.add(next_turn_obj)
            else:
                next_q = ai_interviewer_service.select_question(
                    pool=pool,
                    session_type=_normalized_track(session.session_type),
                    job_role=session.job_role,
                    target_difficulty=next_difficulty,
                    asked_question_ids=asked_q_ids,
                    turn_number=next_num,
                )
                if next_q:
                    q_ids = json.loads(session.question_ids_json or "[]")
                    if next_q.id not in q_ids:
                        q_ids.append(next_q.id)
                        session.question_ids_json = json.dumps(q_ids)

                    next_turn_obj = InterviewTurn(
                        session_id=session.id,
                        user_id=current_user.id,
                        turn_number=next_num,
                        base_question_id=next_q.id,
                        is_follow_up=False,
                        question_title=next_q.title,
                        question_text=next_q.question_text,
                        category=next_q.category,
                        topic=next_q.topic,
                        difficulty=next_q.difficulty,
                        expected_concepts_json=next_q.key_concepts or "[]",
                        reference_answer=next_q.sample_answer,
                        generation_source="local_question_bank",
                    )
                    db.add(next_turn_obj)
                else:
                    interview_completed = True

    db.commit()
    db.refresh(turn)
    if next_turn_obj is not None:
        db.refresh(next_turn_obj)

    return MockTurnSubmitResponse(
        evaluated_turn=_turn_to_response(turn, reveal_reference=True),
        next_turn=_turn_to_response(next_turn_obj, reveal_reference=False) if next_turn_obj else None,
        interview_completed=interview_completed,
        current_difficulty=next_difficulty,
        ai_notice=ai_notice,
    )


@router.post("/{session_id}/answer", response_model=AnswerEvaluationResponse)
def submit_mock_answer_legacy(
    session_id: int,
    payload: MockAnswerSubmit,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Compatibility endpoint for direct question_id answer submission."""
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mock session not found.")

    turn = (
        db.query(InterviewTurn)
        .filter(
            InterviewTurn.session_id == session.id,
            InterviewTurn.base_question_id == payload.question_id,
            InterviewTurn.user_id == current_user.id,
        )
        .first()
    )
    if turn:
        res = submit_interview_turn(
            session_id=session_id,
            payload=MockTurnSubmitRequest(
                turn_id=turn.id,
                transcript=payload.answer_text,
                answer_source="text",
                time_spent_seconds=payload.time_spent_seconds,
            ),
            current_user=current_user,
            db=db,
        )
        et = res.evaluated_turn
        return AnswerEvaluationResponse(
            answer_id=et.id,
            question_id=payload.question_id,
            question_title=et.question_title,
            topic=et.topic,
            similarity_score=et.similarity_score or 0.0,
            keyword_score=et.keyword_score or 0.0,
            relevance_score=et.relevance_score or 0.0,
            clarity_score=et.clarity_score or 0.0,
            technical_correctness_score=et.technical_correctness_score,
            completeness_score=et.completeness_score,
            communication_score=et.communication_score,
            logic_score=et.logic_score,
            overall_score=et.overall_score or 0.0,
            matched_keywords=et.matched_keywords,
            missing_keywords=et.missing_keywords,
            feedback=et.feedback,
            sample_answer=et.reference_answer or "",
            candidate_transcript=et.candidate_transcript,
            created_at=et.answered_at,
        )

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question turn not found.")


def _compile_report(session: InterviewSession, turns: List[InterviewTurn], result: InterviewResult) -> MockResultResponse:
    answered_turns = [t for t in turns if t.answered_at is not None]
    turn_responses = [_turn_to_response(t, reveal_reference=True) for t in turns]

    answer_responses = [
        AnswerEvaluationResponse(
            answer_id=t.id,
            question_id=t.base_question_id or t.id,
            question_title=t.question_title,
            topic=t.topic,
            similarity_score=t.similarity_score or 0.0,
            keyword_score=t.keyword_score or 0.0,
            relevance_score=t.relevance_score or 0.0,
            clarity_score=t.clarity_score or 0.0,
            technical_correctness_score=t.technical_correctness_score,
            completeness_score=t.completeness_score,
            communication_score=t.communication_score,
            logic_score=t.logic_score,
            overall_score=t.overall_score or 0.0,
            matched_keywords=json.loads(t.matched_keywords_json or "[]"),
            missing_keywords=json.loads(t.missing_keywords_json or "[]"),
            feedback=t.feedback or "",
            sample_answer=t.reference_answer or "",
            candidate_transcript=t.candidate_transcript,
            is_follow_up=t.is_follow_up,
            created_at=t.answered_at,
        )
        for t in answered_turns
    ]

    return MockResultResponse(
        session_id=session.id,
        session_type=session.session_type,
        job_role=session.job_role,
        experience_level=session.experience_level,
        difficulty=session.difficulty,
        duration_seconds=session.duration_seconds,
        time_taken_seconds=session.time_taken_seconds,
        total_questions=session.total_questions,
        answered_questions=len(answered_turns),
        overall_score=result.overall_score,
        technical_accuracy=result.technical_accuracy,
        relevance_score=result.relevance_score,
        communication_score=result.communication_score,
        performance_tier=result.performance_tier,
        readiness_assessment=result.readiness_assessment,
        strengths=json.loads(result.strengths_json or "[]"),
        weaknesses=json.loads(result.weaknesses_json or "[]"),
        recommendations=json.loads(result.recommendations_json or "[]"),
        study_topics=json.loads(result.study_topics_json or "[]"),
        strong_answers=[StrongWeakAnswerItem(**item) for item in json.loads(result.strong_answers_json or "[]")],
        weak_answers=[StrongWeakAnswerItem(**item) for item in json.loads(result.weak_answers_json or "[]")],
        turns=turn_responses,
        answers=answer_responses,
        started_at=session.started_at,
        completed_at=session.completed_at,
        created_at=result.created_at,
    )


@router.post("/{session_id}/complete", response_model=MockResultResponse)
def complete_mock_interview(
    session_id: int,
    payload: MockCompleteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mock session not found.")

    turns = (
        db.query(InterviewTurn)
        .filter(InterviewTurn.session_id == session.id, InterviewTurn.user_id == current_user.id)
        .order_by(InterviewTurn.turn_number.asc())
        .all()
    )
    answered_turns = [t for t in turns if t.answered_at is not None]

    denom = max(1, len(answered_turns)) if answered_turns else 1
    if answered_turns:
        overall = round(sum(t.overall_score or 0.0 for t in answered_turns) / denom, 2)
        tech_turns = [t for t in answered_turns if t.category == "technical"]
        hr_turns = [t for t in answered_turns if t.category == "hr"]
        tech_acc = (
            round(
                sum(t.technical_correctness_score or t.overall_score or 0.0 for t in tech_turns) / len(tech_turns),
                2,
            )
            if tech_turns
            else round(sum(t.technical_correctness_score or t.similarity_score or 0.0 for t in answered_turns) / denom, 2)
        )
        comm_score = (
            round(sum(t.communication_score or t.clarity_score or 0.0 for t in hr_turns) / len(hr_turns), 2)
            if hr_turns
            else round(sum(t.communication_score or t.clarity_score or 0.0 for t in answered_turns) / denom, 2)
        )
        rel_score = round(sum(t.relevance_score or 0.0 for t in answered_turns) / denom, 2)
    else:
        overall = tech_acc = comm_score = rel_score = 0.0

    if overall >= 80:
        tier = "Interview Ready"
        readiness_assessment = (
            f"Strong readiness for {session.job_role} ({session.experience_level}) interviews. "
            "Your technical accuracy, keyword coverage, and explanation structure meet industry expectations."
        )
    elif overall >= 65:
        tier = "Strong Progress"
        readiness_assessment = (
            f"Good readiness for {session.job_role} ({session.experience_level}). "
            "Sharpening missing technical depth and concrete examples will push you into top-tier readiness."
        )
    elif overall >= 45:
        tier = "Developing"
        readiness_assessment = (
            f"Foundational understanding shown for {session.job_role}, but several answers lacked key concepts "
            "or structured depth. Focus on the recommended study topics below before live interviews."
        )
    else:
        tier = "Needs Practice"
        readiness_assessment = (
            f"Early stage preparation for {session.job_role}. Practice articulating definitions, trade-offs, "
            "and structured examples aloud using Technical Prep and HR Prep."
        )

    strengths: List[str] = []
    weaknesses: List[str] = []
    recommendations: List[str] = []
    study_topics_set = []
    strong_answers: List[dict] = []
    weak_answers: List[dict] = []

    for t in answered_turns:
        sc = float(t.overall_score or 0.0)
        item_payload = {
            "turn_number": t.turn_number,
            "question_title": t.question_title,
            "topic": t.topic,
            "overall_score": sc,
            "candidate_transcript": t.candidate_transcript or "",
            "feedback": t.feedback or "",
            "suggested_answer": t.reference_answer or "",
        }
        if sc >= 68.0:
            strengths.append(f"Strong response on {t.topic}: {t.question_title} ({sc:.0f}%)")
            strong_answers.append(item_payload)
        else:
            missing = json.loads(t.missing_keywords_json or "[]")
            hint = f" — cover {', '.join(missing[:3])}" if missing else ""
            weaknesses.append(f"Improve {t.topic}: {t.question_title} ({sc:.0f}%){hint}")
            weak_answers.append(item_payload)
            if t.topic not in study_topics_set:
                study_topics_set.append(t.topic)

    if len(answered_turns) < session.total_questions:
        recommendations.append(
            f"You answered {len(answered_turns)} of {session.total_questions} planned questions; practice concise 60-90 second spoken responses."
        )
    if tech_acc < 65:
        recommendations.append("Review core terminology and explain 'why' and trade-offs rather than one-line definitions.")
    if comm_score < 65:
        recommendations.append("Use structured explanations (context, mechanism, example; or STAR for behavioral questions).")
    if not strengths and answered_turns:
        strengths.append("Completed a voice-enabled mock interview and practiced under timed conditions.")
    if not recommendations:
        recommendations.append("Challenge yourself with Hard difficulty or a Mixed role-specific mock interview next.")

    session.status = "completed"
    session.overall_score = overall
    session.time_taken_seconds = payload.time_taken_seconds
    session.completed_at = datetime.now(timezone.utc)

    existing_result = db.query(InterviewResult).filter(InterviewResult.session_id == session.id).first()
    if existing_result:
        result = existing_result
    else:
        result = InterviewResult(session_id=session.id, user_id=current_user.id)
        db.add(result)
        db.add(
            PracticeHistory(
                user_id=current_user.id,
                activity_type="mock_interview",
                topic=f"{session.job_role} ({session.session_type.upper()})",
                reference_id=session.id,
                score=overall,
                summary=f"AI Voice Mock Interview: {session.job_role} ({len(answered_turns)}/{session.total_questions} Qs)",
            )
        )

    result.overall_score = overall
    result.technical_accuracy = tech_acc
    result.relevance_score = rel_score
    result.communication_score = comm_score
    result.strengths_json = json.dumps(strengths[:6])
    result.weaknesses_json = json.dumps(weaknesses[:6])
    result.recommendations_json = json.dumps(recommendations[:5])
    result.study_topics_json = json.dumps(study_topics_set[:6])
    result.strong_answers_json = json.dumps(strong_answers[:5])
    result.weak_answers_json = json.dumps(weak_answers[:5])
    result.readiness_assessment = readiness_assessment
    result.performance_tier = tier

    db.commit()
    db.refresh(result)
    db.refresh(session)

    return _compile_report(session, turns, result)


@router.get("/{session_id}/result", response_model=MockResultResponse)
def get_mock_result(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = (
        db.query(InterviewSession)
        .filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview session not found.")

    result = (
        db.query(InterviewResult)
        .filter(InterviewResult.session_id == session_id, InterviewResult.user_id == current_user.id)
        .first()
    )
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview report not generated yet.")

    turns = (
        db.query(InterviewTurn)
        .filter(InterviewTurn.session_id == session_id, InterviewTurn.user_id == current_user.id)
        .order_by(InterviewTurn.turn_number.asc())
        .all()
    )
    return _compile_report(session, turns, result)
