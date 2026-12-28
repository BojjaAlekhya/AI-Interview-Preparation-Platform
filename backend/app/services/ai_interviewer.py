import json
import random
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import OPENAI_API_KEY
from app.ml.nlp_utils import analyze_star_structure, tokenize
from app.models.interview import InterviewQuestion, InterviewTurn

ROLE_TOPIC_MAP: Dict[str, List[str]] = {
    "Python Developer": ["Python", "OOP", "SQL", "Programming Fundamentals", "DSA"],
    "Data Analyst": ["SQL", "Python", "Data Science", "Programming Fundamentals"],
    "Data Scientist": ["Machine Learning", "Data Science", "Python", "SQL", "DSA"],
    "Full Stack Developer": ["Python", "SQL", "OOP", "Programming Fundamentals", "DSA"],
    "Software Engineer": ["DSA", "OOP", "Python", "SQL", "Programming Fundamentals"],
}

EXPERIENCE_DIFFICULTY_MAP: Dict[str, str] = {
    "Fresher": "easy",
    "Intermediate": "medium",
    "Experienced": "hard",
}

DIFFICULTY_LADDER = ["easy", "medium", "hard"]


class AIInterviewerService:
    """
    Adaptive AI Interviewer orchestrator:
    - Selects role- and experience-appropriate opening and next questions without repeats.
    - Dynamically adjusts difficulty based on candidate performance.
    - Generates contextual follow-up questions:
      * Uses OpenAI Chat Completions API if OPENAI_API_KEY is configured in environment.
      * Otherwise uses an honest, clearly labeled local adaptive NLP follow-up generator
        backed by transcript analysis, STAR gap detection, and missing-concept probing.
    """

    def adjust_difficulty(self, current_difficulty: str, last_score: float) -> str:
        """Step difficulty up on strong answers (>= 78%) or down on struggling answers (< 45%)."""
        curr = current_difficulty if current_difficulty in DIFFICULTY_LADDER else "medium"
        idx = DIFFICULTY_LADDER.index(curr)
        if last_score >= 78.0 and idx < len(DIFFICULTY_LADDER) - 1:
            return DIFFICULTY_LADDER[idx + 1]
        if last_score < 45.0 and idx > 0:
            return DIFFICULTY_LADDER[idx - 1]
        return curr

    def select_question(
        self,
        pool: List[InterviewQuestion],
        session_type: str,
        job_role: str,
        target_difficulty: str,
        asked_question_ids: List[int],
        turn_number: int,
    ) -> Optional[InterviewQuestion]:
        """Select a non-repeating question aligned with role, track, and current difficulty."""
        remaining = [q for q in pool if q.id not in set(asked_question_ids)]
        if not remaining:
            remaining = pool
        if not remaining:
            return None

        # Category filter for mixed / technical / hr
        if session_type == "technical":
            cat_candidates = [q for q in remaining if q.category == "technical"]
        elif session_type == "hr":
            cat_candidates = [q for q in remaining if q.category == "hr"]
        else:
            # Mixed interview: alternate technical and HR, starting with intro/role question on turn 1
            desired_cat = "hr" if turn_number % 2 == 0 else "technical"
            cat_candidates = [q for q in remaining if q.category == desired_cat] or remaining

        if not cat_candidates:
            cat_candidates = remaining

        role_topics = ROLE_TOPIC_MAP.get(job_role, ["Python", "SQL", "OOP", "DSA"])

        # For turn 1 in Python Developer or Software Engineer easy/fresher, prioritize foundational opener
        if turn_number == 1 and session_type in ("technical", "mixed") and job_role in ("Python Developer", "Data Scientist", "Software Engineer"):
            python_intro = [q for q in cat_candidates if q.title == "What is Python?"]
            if python_intro and target_difficulty == "easy":
                return python_intro[0]

        if turn_number == 1 and session_type == "hr":
            intro = [q for q in cat_candidates if q.title == "Tell Me About Yourself"]
            if intro:
                return intro[0]

        # Score candidates by role topic match and difficulty proximity
        scored: List[Tuple[int, InterviewQuestion]] = []
        for q in cat_candidates:
            score = 0
            if q.category == "technical" and q.topic in role_topics:
                # Higher weight for top role topics
                score += 10 - min(4, role_topics.index(q.topic))
            if q.difficulty == target_difficulty:
                score += 6
            elif abs(DIFFICULTY_LADDER.index(q.difficulty if q.difficulty in DIFFICULTY_LADDER else "medium") - DIFFICULTY_LADDER.index(target_difficulty if target_difficulty in DIFFICULTY_LADDER else "medium")) == 1:
                score += 2
            scored.append((score, q))

        max_score = max(s for s, _ in scored)
        top_bucket = [q for s, q in scored if s >= max_score - 1]
        return random.choice(top_bucket)

    def _call_openai_followup(
        self,
        job_role: str,
        experience_level: str,
        previous_question: str,
        candidate_transcript: str,
        missing_concepts: List[str],
        category: str,
        next_difficulty: str,
    ) -> Optional[Dict[str, Any]]:
        """Generate a dynamic follow-up question via OpenAI API if OPENAI_API_KEY is configured."""
        if not OPENAI_API_KEY:
            return None

        system_prompt = (
            "You are a senior technical and HR interviewer at a top software company. "
            "Given the previous question, the candidate's spoken transcript, and missing concepts, "
            "respond ONLY with valid JSON containing keys: "
            "'title' (short 4-7 word heading), 'question_text' (natural 1-2 sentence conversational follow-up), "
            "'expected_concepts' (list of 4-6 short concept keywords), and 'reference_answer' (concise 2-3 sentence ideal answer)."
        )
        user_prompt = json.dumps(
            {
                "job_role": job_role,
                "experience_level": experience_level,
                "category": category,
                "target_difficulty": next_difficulty,
                "previous_question": previous_question,
                "candidate_transcript": candidate_transcript[:1500],
                "missing_concepts": missing_concepts[:5],
            }
        )

        body = json.dumps(
            {
                "model": "gpt-4o-mini",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.5,
                "response_format": {"type": "json_object"},
            }
        ).encode("utf-8")

        req = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {OPENAI_API_KEY}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
                content = raw["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                if parsed.get("question_text"):
                    return {
                        "title": str(parsed.get("title", "Follow-Up Question"))[:180],
                        "question_text": str(parsed["question_text"]),
                        "expected_concepts": list(parsed.get("expected_concepts", missing_concepts or ["clarity", "example"]))[:6],
                        "reference_answer": str(parsed.get("reference_answer", "")),
                        "generation_source": "openai_gpt",
                    }
        except (urllib.error.URLError, KeyError, ValueError, TimeoutError):
            return None
        return None

    def should_ask_followup(
        self,
        last_turn: InterviewTurn,
        last_eval: Dict[str, Any],
        turns_so_far: int,
        max_turns: int,
    ) -> bool:
        """
        Decide whether to probe deeper with a follow-up question.
        Avoid consecutive follow-ups on the same topic and respect remaining turn budget.
        """
        if last_turn.is_follow_up:
            return False
        if turns_so_far >= max_turns:
            return False

        word_count = len(tokenize(last_turn.candidate_transcript or "", remove_stopwords=False))
        overall = float(last_eval.get("overall_score", 0.0))
        missing = last_eval.get("missing_keywords", [])

        # Ask follow-up when answer is brief/surface-level or missed key concepts, or to probe strong candidates deeper
        if word_count < 28 or (len(missing) >= 2 and overall < 78.0) or overall >= 82.0:
            return True
        return False

    def build_followup_turn(
        self,
        last_turn: InterviewTurn,
        last_eval: Dict[str, Any],
        job_role: str,
        experience_level: str,
        next_difficulty: str,
    ) -> Dict[str, Any]:
        """Generate an intelligent follow-up question via OpenAI (if configured) or honest local NLP rules."""
        transcript = (last_turn.candidate_transcript or "").strip()
        missing = last_eval.get("missing_keywords") or []
        expected = json.loads(last_turn.expected_concepts_json or "[]")
        overall = float(last_eval.get("overall_score", 0.0))

        # 1. Try optional external generative AI API if configured
        ai_generated = self._call_openai_followup(
            job_role=job_role,
            experience_level=experience_level,
            previous_question=last_turn.question_text,
            candidate_transcript=transcript,
            missing_concepts=missing,
            category=last_turn.category,
            next_difficulty=next_difficulty,
        )
        if ai_generated:
            return {
                "base_question_id": last_turn.base_question_id,
                "is_follow_up": True,
                "parent_turn_id": last_turn.id,
                "title": ai_generated["title"],
                "question_text": ai_generated["question_text"],
                "category": last_turn.category,
                "topic": last_turn.topic,
                "difficulty": next_difficulty,
                "expected_concepts": ai_generated["expected_concepts"],
                "reference_answer": ai_generated["reference_answer"] or last_turn.reference_answer,
                "generation_source": ai_generated["generation_source"],
            }

        # 2. Honest local adaptive NLP follow-up generator
        lower_q = last_turn.question_text.lower()
        word_count = len(tokenize(transcript, remove_stopwords=False))

        if last_turn.category == "hr":
            star = analyze_star_structure(transcript)
            if not star.get("result"):
                q_text = (
                    "Thank you for sharing that context. To round out your example, what measurable outcome "
                    "or impact did your actions achieve, and what would you do differently next time?"
                )
                concepts = ["result", "impact", "metrics", "learning", "outcome"]
                title = f"Follow-Up: Measurable Impact ({last_turn.topic})"
            elif not star.get("action"):
                q_text = (
                    "You described the situation clearly—could you walk me through the specific actions "
                    "you personally took to resolve it and how you collaborated with your team?"
                )
                concepts = ["personal ownership", "action", "decision", "collaboration", "execution"]
                title = f"Follow-Up: Your Specific Actions ({last_turn.topic})"
            else:
                q_text = (
                    f"Building on your response for the {job_role} role, how would you adapt that approach "
                    "when working with tight deadlines or conflicting stakeholder priorities?"
                )
                concepts = ["prioritization", "communication", "trade-offs", "stakeholders", "alignment"]
                title = f"Follow-Up: Adaptability ({last_turn.topic})"
        else:
            # Technical adaptive follow-up
            if "what is python" in lower_q or last_turn.topic == "Python" and word_count < 22:
                probe = ", ".join(missing[:3]) if missing else "dynamic typing, memory management, and its standard library"
                q_text = (
                    f"You gave a brief overview—can you explain some important features of Python, "
                    f"specifically {probe}, and how you have applied them in a real project?"
                )
                concepts = missing[:4] if missing else ["dynamic typing", "interpreted", "garbage collection", "ecosystem"]
                title = "Follow-Up: Key Features of Python"
            elif overall >= 82.0:
                q_text = (
                    f"Great explanation on {last_turn.topic}. Taking it one step further for a {job_role} interview: "
                    "what edge cases, scalability bottlenecks, or performance trade-offs would you watch out for in production?"
                )
                concepts = ["edge cases", "scalability", "trade-offs", "complexity", "production"]
                title = f"Deep-Dive Follow-Up: {last_turn.topic}"
            elif missing:
                focus = ", ".join(missing[:3])
                q_text = (
                    f"You covered part of {last_turn.topic} well. Could you elaborate specifically on {focus} "
                    "and give a concrete example of how it works in practice?"
                )
                concepts = missing[:5]
                title = f"Follow-Up: {last_turn.topic} Depth"
            else:
                q_text = (
                    f"Can you share a practical example or scenario from your experience as a {job_role} "
                    f"where understanding {last_turn.topic} prevented a bug or improved system performance?"
                )
                concepts = expected[:5] or ["example", "performance", "debugging", "trade-off"]
                title = f"Applied Follow-Up: {last_turn.topic}"

        return {
            "base_question_id": last_turn.base_question_id,
            "is_follow_up": True,
            "parent_turn_id": last_turn.id,
            "title": title,
            "question_text": q_text,
            "category": last_turn.category,
            "topic": last_turn.topic,
            "difficulty": next_difficulty,
            "expected_concepts": concepts,
            "reference_answer": last_turn.reference_answer,
            "generation_source": "local_adaptive_followup",
        }


ai_interviewer_service = AIInterviewerService()
