import json
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import OPENAI_API_KEY
from app.models.interview import InterviewQuestion


def _build_local_skill_question(
    job_role: str,
    experience_level: str,
    technical_skills: List[str],
    category: str,
    difficulty: str,
    exclude_titles: List[str],
    turn_number: int,
) -> Optional[Dict[str, Any]]:
    """Build a tailored local fallback question referencing selected skills when DB pool lacks matches."""
    clean_skills = [s.strip() for s in technical_skills if s and s.strip()]
    if not clean_skills:
        return None
    skill = clean_skills[(turn_number - 1) % len(clean_skills)]
    excluded = {t.lower() for t in exclude_titles}

    if category == "hr":
        candidates = [
            {
                "title": f"Applying {skill} Under Project Constraints",
                "question_text": (
                    f"As a {experience_level} {job_role}, tell me about a challenging problem where you applied {skill}. "
                    f"What trade-offs did you evaluate and what measurable outcome did you achieve?"
                ),
                "category": "hr",
                "topic": skill,
                "difficulty": difficulty,
                "expected_concepts": ["situation", "task", "action", "trade-off", skill.lower(), "result"],
                "reference_answer": (
                    f"I structured my approach around the core bottleneck in {skill}, compared simpler vs scalable options, "
                    f"communicated trade-offs with stakeholders, validated edge cases, and delivered a measurable improvement."
                ),
            },
            {
                "title": f"Learning & Debugging {skill} in Team Collaboration",
                "question_text": (
                    f"Suppose a teammate disagrees with how you structured a {skill} component for a {job_role} deliverable. "
                    f"How would you handle the technical discussion and reach alignment?"
                ),
                "category": "hr",
                "topic": skill,
                "difficulty": difficulty,
                "expected_concepts": ["active listening", "data-driven", "trade-offs", "collaboration", "ownership"],
                "reference_answer": (
                    f"I listen to their concerns objectively, benchmark or prototype both {skill} designs against requirements, "
                    f"and document our agreed decision clearly so the whole team moves forward constructively."
                ),
            },
        ]
    else:
        diff_prompt = {
            "easy": f"Explain the core fundamentals of {skill} and a practical scenario where a {job_role} uses it.",
            "medium": f"Walk through common performance pitfalls, debugging strategies, and best practices in {skill} for a {experience_level} {job_role}.",
            "hard": f"Design a production-ready, fault-tolerant architecture or optimization strategy centered on {skill} for a {job_role} system.",
        }.get(difficulty, f"Explain key concepts and real-world applications of {skill} as a {job_role}.")

        candidates = [
            {
                "title": f"{skill} Architecture & Practice ({difficulty.title()})",
                "question_text": diff_prompt,
                "category": "technical",
                "topic": skill,
                "difficulty": difficulty,
                "expected_concepts": [skill.lower(), "architecture", "performance", "edge cases", "testing", "trade-offs"],
                "reference_answer": (
                    f"A strong answer defines {skill} clearly, discusses real implementation patterns for a {job_role}, "
                    f"addresses scalability/time-space complexity, edge cases, and testing/observability practices."
                ),
            },
            {
                "title": f"Real-World Debugging in {skill}",
                "question_text": (
                    f"In a production {job_role} workflow heavily using {skill}, how would you diagnose unexpected latency, "
                    f"data inconsistency, or failure spikes?"
                ),
                "category": "technical",
                "topic": skill,
                "difficulty": difficulty,
                "expected_concepts": ["reproduce", "logs", "profiling", "root cause", skill.lower(), "prevention"],
                "reference_answer": (
                    f"Reproduce deterministically, inspect telemetry/logs and profiler traces around {skill}, isolate the bottleneck, "
                    f"apply a minimal safe fix, and add automated regression checks."
                ),
            },
        ]

    for item in candidates:
        if item["title"].lower() not in excluded:
            return {**item, "base_question_id": None, "generation_source": "local_skill_fallback"}
    return None


def _generate_via_openai(
    job_role: str,
    experience_level: str,
    technical_skills: List[str],
    category: str,
    difficulty: str,
    exclude_titles: List[str],
    previous_transcript: Optional[str] = None,
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    if not OPENAI_API_KEY:
        return None, "OPENAI_API_KEY is not configured; using skill-aware local question bank fallback."

    skills_str = ", ".join(technical_skills) if technical_skills else "General software engineering"
    excluded_str = ", ".join(exclude_titles[:20]) or "None"
    prev_ctx = f"\nCandidate's previous answer context: {previous_transcript[:400]}" if previous_transcript else ""

    prompt = (
        f"Generate ONE fresh {difficulty} {category} interview question for a candidate applying for '{job_role}' "
        f"at '{experience_level}' level with technical skills: [{skills_str}]. "
        f"Do NOT repeat any title from [{excluded_str}].{prev_ctx}\n"
        "Return strict JSON with keys: title, question_text, topic, expected_concepts (list of 5-7 short keywords), "
        "reference_answer (concise ideal 3-4 sentence answer)."
    )

    payload = json.dumps(
        {
            "model": "gpt-4o-mini",
            "temperature": 0.6,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "You are a senior human technical & HR interviewer. Respond with valid JSON only."},
                {"role": "user", "content": prompt},
            ],
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {OPENAI_API_KEY}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=14) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        parsed = json.loads(body["choices"][0]["message"]["content"])
        q_text = str(parsed.get("question_text") or "").strip()
        q_title = str(parsed.get("title") or "").strip()
        if not q_text or not q_title:
            return None, "AI returned incomplete question payload; using local fallback."
        return {
            "base_question_id": None,
            "title": q_title[:190],
            "question_text": q_text,
            "category": category,
            "topic": str(parsed.get("topic") or (technical_skills[0] if technical_skills else job_role))[:75],
            "difficulty": difficulty,
            "expected_concepts": [str(k) for k in (parsed.get("expected_concepts") or [])[:8]],
            "reference_answer": str(parsed.get("reference_answer") or "").strip(),
            "generation_source": "openai",
        }, None
    except urllib.error.HTTPError as exc:
        return None, f"AI question provider error (HTTP {exc.code}); using local fallback."
    except Exception as exc:
        return None, f"AI question provider unavailable ({type(exc).__name__}); using local fallback."


def pick_next_interview_question(
    pool: List[InterviewQuestion],
    session_type: str,
    job_role: str,
    experience_level: str,
    technical_skills: List[str],
    target_difficulty: str,
    asked_question_ids: List[int],
    asked_titles: List[str],
    turn_number: int,
    use_ai_generation: bool = True,
    previous_transcript: Optional[str] = None,
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Select or dynamically generate the next non-duplicate interview turn."""
    track = "mixed" if session_type in ("mock", "mixed") else session_type
    desired_category = track if track in ("technical", "hr") else ("hr" if turn_number % 3 == 0 else "technical")

    ai_notice: Optional[str] = None
    if use_ai_generation:
        ai_q, ai_notice = _generate_via_openai(
            job_role=job_role,
            experience_level=experience_level,
            technical_skills=technical_skills,
            category=desired_category,
            difficulty=target_difficulty,
            exclude_titles=asked_titles,
            previous_transcript=previous_transcript,
        )
        if ai_q:
            return ai_q, None

    # Skill-aware match inside local DB pool before generic role fallback
    skills_lower = [s.strip().lower() for s in technical_skills if s and s.strip()]
    asked_set = set(asked_question_ids)
    title_set = {t.strip().lower() for t in asked_titles if t}

    unasked = [
        q for q in pool
        if q.id not in asked_set and q.title.strip().lower() not in title_set
    ]
    cat_matches = [q for q in unasked if q.category == desired_category]
    candidates = cat_matches or unasked

    if candidates and skills_lower:
        def _skill_score(q: InterviewQuestion) -> Tuple[int, int]:
            haystack = f"{q.topic} {q.title} {q.question_text}".lower()
            skill_hits = sum(1 for sk in skills_lower if sk in haystack)
            diff_hit = 1 if q.difficulty == target_difficulty else 0
            return (skill_hits, diff_hit)

        ranked = sorted(candidates, key=_skill_score, reverse=True)
        if _skill_score(ranked[0])[0] > 0:
            chosen = ranked[0]
            return {
                "base_question_id": chosen.id,
                "title": chosen.title,
                "question_text": chosen.question_text,
                "category": chosen.category,
                "topic": chosen.topic,
                "difficulty": chosen.difficulty,
                "expected_concepts": json.loads(chosen.key_concepts or "[]"),
                "reference_answer": chosen.sample_answer,
                "generation_source": "local_question_bank",
            }, ai_notice

    # If skills were explicitly specified, synthesize a tailored skill question before generic bank
    if skills_lower and (turn_number == 1 or turn_number % 2 == 1 or not candidates):
        synthesized = _build_local_skill_question(
            job_role=job_role,
            experience_level=experience_level,
            technical_skills=technical_skills,
            category=desired_category,
            difficulty=target_difficulty,
            exclude_titles=asked_titles,
            turn_number=turn_number,
        )
        if synthesized:
            return synthesized, ai_notice

    return None, ai_notice
