import json
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class PerformanceRecommender:
    """
    Data-driven interview performance analyzer and personalized question recommender
    using Pandas, NumPy, and TF-IDF content similarity + topic-weakness weighting.
    """

    def analyze_performance(
        self,
        answers: List[Any],
        questions_map: Dict[int, Any],
        coding_submissions: List[Any],
        resume_records: List[Any],
    ) -> Dict[str, Any]:
        """Compute topic mastery, score trends, and readiness metrics using Pandas & NumPy."""
        if not answers:
            topic_breakdown: List[Dict[str, Any]] = []
            score_trend: List[Dict[str, Any]] = []
            avg_interview_score = 0.0
            weak_topics: List[str] = ["Python", "SQL", "DSA"]
            strong_topics: List[str] = []
        else:
            rows = []
            for ans in answers:
                q = questions_map.get(ans.question_id)
                rows.append(
                    {
                        "question_id": ans.question_id,
                        "topic": q.topic if q else "General",
                        "category": q.category if q else "technical",
                        "difficulty": q.difficulty if q else "medium",
                        "overall_score": float(ans.overall_score),
                        "similarity_score": float(ans.similarity_score),
                        "keyword_score": float(ans.keyword_score),
                        "relevance_score": float(ans.relevance_score),
                        "clarity_score": float(ans.clarity_score),
                        "created_at": ans.created_at,
                    }
                )
            df = pd.DataFrame(rows)
            avg_interview_score = round(float(df["overall_score"].mean()), 2)

            grouped = (
                df.groupby("topic", as_index=False)
                .agg(
                    avg_score=("overall_score", "mean"),
                    attempts=("overall_score", "count"),
                    best_score=("overall_score", "max"),
                )
                .sort_values("avg_score", ascending=True)
            )

            topic_breakdown = [
                {
                    "topic": row["topic"],
                    "avg_score": round(float(row["avg_score"]), 2),
                    "attempts": int(row["attempts"]),
                    "best_score": round(float(row["best_score"]), 2),
                }
                for _, row in grouped.iterrows()
            ]

            weak_topics = [item["topic"] for item in topic_breakdown if item["avg_score"] < 70.0][:3]
            strong_topics = [item["topic"] for item in reversed(topic_breakdown) if item["avg_score"] >= 70.0][:3]

            # Recent score trend
            recent_df = df.tail(12).reset_index(drop=True)
            score_trend = [
                {
                    "attempt": f"#{idx + 1}",
                    "topic": str(row["topic"]),
                    "score": round(float(row["overall_score"]), 1),
                    "relevance": round(float(row["relevance_score"]), 1),
                }
                for idx, row in recent_df.iterrows()
            ]

        coding_avg = (
            round(float(np.mean([float(c.score) for c in coding_submissions])), 2)
            if coding_submissions
            else 0.0
        )
        resume_latest = float(resume_records[0].resume_score) if resume_records else 0.0

        # Readiness composite score across practice pillars
        components: List[float] = []
        if answers:
            components.append(avg_interview_score)
        if coding_submissions:
            components.append(coding_avg)
        if resume_records:
            components.append(resume_latest)

        readiness_score = round(float(np.mean(components)), 2) if components else 0.0

        return {
            "avg_interview_score": avg_interview_score,
            "coding_avg_score": coding_avg,
            "latest_resume_score": round(resume_latest, 2),
            "readiness_score": readiness_score,
            "topic_breakdown": topic_breakdown,
            "score_trend": score_trend,
            "weak_topics": weak_topics,
            "strong_topics": strong_topics,
        }

    def recommend_next_questions(
        self,
        all_questions: List[Any],
        user_answers: List[Any],
        resume_skills: List[str],
        weak_topics: List[str],
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Content-based + weakness-prioritized ML recommendation:
        Ranks unanswered or low-scoring questions using TF-IDF similarity against
        the user's weak topics and resume skill profile.
        """
        if not all_questions:
            return []

        best_score_by_qid: Dict[int, float] = {}
        for ans in user_answers:
            prev = best_score_by_qid.get(ans.question_id, 0.0)
            best_score_by_qid[ans.question_id] = max(prev, float(ans.overall_score))

        query_profile = " ".join(weak_topics + resume_skills) or "python sql algorithms machine learning behavioral"
        docs = [query_profile] + [
            f"{q.title} {q.topic} {q.category} {q.question_text} {' '.join(json.loads(q.key_concepts or '[]'))}"
            for q in all_questions
        ]

        vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        mat = vec.fit_transform(docs)
        sims = cosine_similarity(mat[0:1], mat[1:])[0]

        scored_items: List[Dict[str, Any]] = []
        for idx, q in enumerate(all_questions):
            prior_score = best_score_by_qid.get(q.id)
            # Penalize already-mastered questions so recommendations stay fresh
            novelty_weight = 1.0 if prior_score is None else (0.75 if prior_score < 70 else 0.25)
            weakness_boost = 0.35 if q.topic in weak_topics else 0.0
            rank_score = (float(sims[idx]) + weakness_boost) * novelty_weight

            reason = (
                f"Targets weak area: {q.topic}"
                if q.topic in weak_topics
                else ("Matches your resume skills" if resume_skills else f"Recommended {q.topic} practice")
            )
            scored_items.append(
                {
                    "id": q.id,
                    "title": q.title,
                    "category": q.category,
                    "topic": q.topic,
                    "difficulty": q.difficulty,
                    "question_text": q.question_text,
                    "reason": reason,
                    "priority_score": round(rank_score * 100, 1),
                }
            )

        scored_items.sort(key=lambda item: item["priority_score"], reverse=True)
        return scored_items[:limit]


performance_recommender = PerformanceRecommender()
