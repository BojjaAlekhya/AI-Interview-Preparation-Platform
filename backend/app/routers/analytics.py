import json
from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.ml.recommender import performance_recommender
from app.models.interview import InterviewQuestion, InterviewSession, UserAnswer
from app.models.practice import (
    CodingProblem,
    CodingSubmission,
    PracticeHistory,
    ResumeRecord,
)
from app.models.user import User

router = APIRouter(prefix="/api/analytics", tags=["Dashboard & Analytics"])


def _build_analytics_bundle(user: User, db: Session):
    all_questions = db.query(InterviewQuestion).all()
    q_map = {q.id: q for q in all_questions}
    answers = (
        db.query(UserAnswer)
        .filter(UserAnswer.user_id == user.id)
        .order_by(UserAnswer.created_at.asc())
        .all()
    )
    coding_subs = (
        db.query(CodingSubmission)
        .filter(CodingSubmission.user_id == user.id)
        .order_by(CodingSubmission.created_at.asc())
        .all()
    )
    resumes = (
        db.query(ResumeRecord)
        .filter(ResumeRecord.user_id == user.id)
        .order_by(ResumeRecord.created_at.desc())
        .all()
    )
    sessions = (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == user.id, InterviewSession.status == "completed")
        .all()
    )
    history = (
        db.query(PracticeHistory)
        .filter(PracticeHistory.user_id == user.id)
        .order_by(PracticeHistory.created_at.desc())
        .limit(12)
        .all()
    )

    metrics = performance_recommender.analyze_performance(
        answers=answers,
        questions_map=q_map,
        coding_submissions=coding_subs,
        resume_records=resumes,
    )

    resume_skills: List[str] = []
    if resumes:
        skills_dict = json.loads(resumes[0].detected_skills_json or "{}")
        resume_skills = [skill for grp in skills_dict.values() for skill in grp]

    recommendations = performance_recommender.recommend_next_questions(
        all_questions=all_questions,
        user_answers=answers,
        resume_skills=resume_skills,
        weak_topics=metrics["weak_topics"],
        limit=5,
    )

    solved_coding_ids = {c.problem_id for c in coding_subs if c.status == "passed"}
    total_coding = db.query(CodingProblem).count()
    practiced_q_ids = {a.question_id for a in answers}

    return {
        "metrics": metrics,
        "recommendations": recommendations,
        "answers": answers,
        "q_map": q_map,
        "coding_subs": coding_subs,
        "solved_coding_ids": solved_coding_ids,
        "total_coding": total_coding,
        "practiced_q_ids": practiced_q_ids,
        "total_questions": len(all_questions),
        "resumes": resumes,
        "sessions": sessions,
        "history": history,
    }


@router.get("/dashboard")
def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bundle = _build_analytics_bundle(current_user, db)
    metrics = bundle["metrics"]

    total_q = max(1, bundle["total_questions"])
    total_c = max(1, bundle["total_coding"])
    prep_progress = round(
        min(
            100.0,
            (len(bundle["practiced_q_ids"]) / total_q) * 55.0
            + (len(bundle["solved_coding_ids"]) / total_c) * 30.0
            + (15.0 if bundle["resumes"] else 0.0),
        ),
        1,
    )

    return {
        "user": {
            "id": current_user.id,
            "full_name": current_user.full_name,
            "target_role": current_user.target_role,
            "experience_level": current_user.experience_level,
        },
        "stats": {
            "preparation_progress": prep_progress,
            "readiness_score": metrics["readiness_score"],
            "questions_answered": len(bundle["answers"]),
            "unique_questions_practiced": len(bundle["practiced_q_ids"]),
            "total_questions_bank": bundle["total_questions"],
            "mock_interviews_completed": len(bundle["sessions"]),
            "coding_problems_solved": len(bundle["solved_coding_ids"]),
            "total_coding_problems": bundle["total_coding"],
            "resumes_analyzed": len(bundle["resumes"]),
            "avg_interview_score": metrics["avg_interview_score"],
            "coding_avg_score": metrics["coding_avg_score"],
            "latest_resume_score": metrics["latest_resume_score"],
        },
        "charts": {
            "topic_breakdown": metrics["topic_breakdown"],
            "score_trend": metrics["score_trend"],
        },
        "weak_topics": metrics["weak_topics"],
        "strong_topics": metrics["strong_topics"],
        "recommended_questions": bundle["recommendations"],
        "recent_activities": [
            {
                "id": h.id,
                "activity_type": h.activity_type,
                "topic": h.topic,
                "score": h.score,
                "summary": h.summary,
                "created_at": h.created_at,
            }
            for h in bundle["history"]
        ],
    }


@router.get("/performance")
def get_performance_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bundle = _build_analytics_bundle(current_user, db)
    metrics = bundle["metrics"]
    answers = bundle["answers"]
    q_map = bundle["q_map"]

    tech_scores = [a.overall_score for a in answers if q_map.get(a.question_id) and q_map[a.question_id].category == "technical"]
    hr_scores = [a.overall_score for a in answers if q_map.get(a.question_id) and q_map[a.question_id].category == "hr"]

    avg_sim = round(sum(a.similarity_score for a in answers) / len(answers), 2) if answers else 0.0
    avg_kw = round(sum(a.keyword_score for a in answers) / len(answers), 2) if answers else 0.0
    avg_rel = round(sum(a.relevance_score for a in answers) / len(answers), 2) if answers else 0.0
    avg_clar = round(sum(a.clarity_score for a in answers) / len(answers), 2) if answers else 0.0

    study_plan: List[str] = []
    if metrics["weak_topics"]:
        study_plan.append(f"Focus next on {', '.join(metrics['weak_topics'])} to raise topic averages above 75%.")
    if not bundle["resumes"]:
        study_plan.append("Upload your resume in Resume Analysis to unlock skill-tailored interview questions.")
    if len(bundle["solved_coding_ids"]) < 3:
        study_plan.append("Solve at least 3 Python and SQL coding challenges to build hands-on fluency.")
    if not bundle["sessions"]:
        study_plan.append("Take a timed Mock Interview to benchmark pacing under realistic interview pressure.")
    if not study_plan:
        study_plan.append("Great momentum! Challenge yourself with Hard technical questions and mixed mock sessions.")

    return {
        "readiness_score": metrics["readiness_score"],
        "category_averages": {
            "technical": round(sum(tech_scores) / len(tech_scores), 2) if tech_scores else 0.0,
            "hr": round(sum(hr_scores) / len(hr_scores), 2) if hr_scores else 0.0,
            "coding": metrics["coding_avg_score"],
            "resume": metrics["latest_resume_score"],
        },
        "skill_dimensions": [
            {"dimension": "Semantic Similarity", "score": avg_sim},
            {"dimension": "Concept Coverage", "score": avg_kw},
            {"dimension": "Answer Relevance", "score": avg_rel},
            {"dimension": "Clarity & Structure", "score": avg_clar},
        ],
        "topic_breakdown": metrics["topic_breakdown"],
        "score_trend": metrics["score_trend"],
        "weak_topics": metrics["weak_topics"],
        "strong_topics": metrics["strong_topics"],
        "recommended_questions": bundle["recommendations"],
        "study_plan": study_plan,
    }
