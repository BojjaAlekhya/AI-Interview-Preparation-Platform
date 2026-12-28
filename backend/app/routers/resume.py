import json
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.ml.resume_analyzer import resume_analyzer
from app.models.interview import InterviewQuestion
from app.models.practice import PracticeHistory, ResumeRecord
from app.models.user import User
from app.schemas.practice import ResumeAnalysisResponse

router = APIRouter(prefix="/api/resume", tags=["Resume Analysis"])

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024


def _serialize_resume(rec: ResumeRecord) -> ResumeAnalysisResponse:
    return ResumeAnalysisResponse(
        id=rec.id,
        filename=rec.filename,
        file_type=rec.file_type,
        resume_score=rec.resume_score,
        jd_match_score=rec.jd_match_score,
        missing_skills=json.loads(rec.missing_skills_json or "[]"),
        detected_skills=json.loads(rec.detected_skills_json or "{}"),
        top_keywords=json.loads(rec.keywords_json or "[]"),
        experience_summary=rec.experience_summary,
        projects_summary=rec.projects_summary,
        education_summary=rec.education_summary,
        suggestions=json.loads(rec.suggestions_json or "[]"),
        generated_questions=json.loads(rec.generated_questions_json or "[]"),
        text_preview=rec.extracted_text[:800],
        created_at=rec.created_at,
    )


@router.post("/upload", response_model=ResumeAnalysisResponse, status_code=status.HTTP_201_CREATED)
async def upload_and_analyze_resume(
    file: UploadFile = File(...),
    job_description: Optional[str] = Form(default=""),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    filename = file.filename or "resume"
    lower_name = filename.lower()
    if not (lower_name.endswith(".pdf") or lower_name.endswith(".docx")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF (.pdf) and Word (.docx) resumes are supported.",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File size exceeds 5 MB limit.",
        )

    try:
        extracted_text, file_type = resume_analyzer.extract_text(file_bytes, filename)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unable to parse resume file: {exc}",
        ) from exc

    if len(extracted_text.strip()) < 30:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not extract readable text from the document. Ensure it is not a scanned image.",
        )

    detected_skills = resume_analyzer.extract_skills(extracted_text)
    top_keywords = resume_analyzer.extract_tfidf_keywords(extracted_text, top_k=12)
    exp_summary, proj_summary, edu_summary = resume_analyzer.analyze_sections(extracted_text)
    resume_score, suggestions = resume_analyzer.score_and_suggest(
        extracted_text, detected_skills, exp_summary, proj_summary
    )
    jd_match_score, missing_skills = resume_analyzer.match_job_description(
        extracted_text, detected_skills, job_description or ""
    )
    if missing_skills:
        suggestions.insert(
            0,
            f"Job Description Skill Gap: Add or demonstrate {', '.join(missing_skills[:5])}.",
        )
    question_bank = db.query(InterviewQuestion).all()
    generated_questions = resume_analyzer.recommend_questions(
        extracted_text, detected_skills, question_bank, top_n=6
    )

    record = ResumeRecord(
        user_id=current_user.id,
        filename=filename,
        file_type=file_type,
        extracted_text=extracted_text,
        detected_skills_json=json.dumps(detected_skills),
        keywords_json=json.dumps(top_keywords),
        experience_summary=exp_summary,
        projects_summary=proj_summary,
        education_summary=edu_summary,
        resume_score=resume_score,
        jd_match_score=jd_match_score,
        missing_skills_json=json.dumps(missing_skills),
        suggestions_json=json.dumps(suggestions),
        generated_questions_json=json.dumps(generated_questions),
    )
    db.add(record)
    db.flush()

    db.add(
        PracticeHistory(
            user_id=current_user.id,
            activity_type="resume",
            topic="Resume Analysis",
            reference_id=record.id,
            score=resume_score,
            summary=f"Analyzed resume: {filename}",
        )
    )
    db.commit()
    db.refresh(record)

    return _serialize_resume(record)


@router.get("/history", response_model=List[ResumeAnalysisResponse])
def get_resume_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    records = (
        db.query(ResumeRecord)
        .filter(ResumeRecord.user_id == current_user.id)
        .order_by(ResumeRecord.created_at.desc())
        .limit(10)
        .all()
    )
    return [_serialize_resume(r) for r in records]


@router.get("/{resume_id}", response_model=ResumeAnalysisResponse)
def get_resume_detail(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = (
        db.query(ResumeRecord)
        .filter(ResumeRecord.id == resume_id, ResumeRecord.user_id == current_user.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume record not found.")
    return _serialize_resume(rec)
