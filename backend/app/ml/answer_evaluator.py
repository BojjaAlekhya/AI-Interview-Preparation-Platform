from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import hashlib
import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import OPENAI_API_KEY
from app.ml.nlp_utils import (
    analyze_star_structure,
    compute_clarity_and_structure,
    compute_logic_score,
    normalize_text,
    tokenize,
)

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
VECTORIZER_PATH = ARTIFACTS_DIR / "answer_tfidf.joblib"


class AnswerEvaluator:
    """
    Real NLP answer evaluation engine using:
    1. Word & bigram TF-IDF + Cosine Similarity (persisted with joblib).
    2. Character n-gram TF-IDF fuzzy concept matching for morphological variants.
    3. Domain keyword/concept coverage scoring.
    4. Question-to-answer relevance & STAR/clarity structure scoring.
    """

    def __init__(self) -> None:
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.corpus_hash: Optional[str] = None
        self.char_vectorizer = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            lowercase=True,
        )

    def fit_or_load(self, corpus_texts: List[str]) -> None:
        """Fit TF-IDF vectorizer on question/reference corpus or load matching joblib artifact."""
        if not corpus_texts:
            corpus_texts = [
                "python object oriented programming machine learning sql database data structures"
            ]
        joined = "||".join(sorted(corpus_texts))
        new_hash = hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]

        if self.vectorizer is not None and self.corpus_hash == new_hash:
            return

        if VECTORIZER_PATH.exists():
            try:
                saved = joblib.load(VECTORIZER_PATH)
                if saved.get("corpus_hash") == new_hash and saved.get("vectorizer") is not None:
                    self.vectorizer = saved["vectorizer"]
                    self.corpus_hash = new_hash
                    return
            except Exception:
                pass

        vec = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english",
            sublinear_tf=True,
            max_features=8000,
        )
        vec.fit(corpus_texts)
        self.vectorizer = vec
        self.corpus_hash = new_hash
        try:
            joblib.dump({"vectorizer": vec, "corpus_hash": new_hash}, VECTORIZER_PATH)
        except Exception:
            pass

    def _tfidf_similarity(self, text_a: str, text_b: str) -> float:
        """Compute cosine similarity between two texts using fitted TF-IDF + char n-gram fallback."""
        if not text_a.strip() or not text_b.strip():
            return 0.0

        if self.vectorizer is None:
            self.fit_or_load([text_a, text_b])

        try:
            mat = self.vectorizer.transform([text_a, text_b])
            word_sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
        except Exception:
            word_sim = 0.0

        try:
            char_mat = self.char_vectorizer.fit_transform([normalize_text(text_a), normalize_text(text_b)])
            char_sim = float(cosine_similarity(char_mat[0:1], char_mat[1:2])[0][0])
        except Exception:
            char_sim = 0.0

        # Combine exact/bigram TF-IDF with char-ngram robustness
        combined = 0.72 * word_sim + 0.28 * char_sim
        return round(min(100.0, max(0.0, combined * 100.0)), 2)

    def _match_keywords(self, answer_text: str, key_concepts: List[str]) -> Tuple[List[str], List[str], float]:
        """Match expected domain concepts using stemmed token overlap and char-ngram similarity."""
        if not key_concepts:
            return [], [], 75.0

        norm_answer = normalize_text(answer_text)
        answer_stems = set(tokenize(answer_text, remove_stopwords=True, stem=True))
        matched: List[str] = []
        missing: List[str] = []

        for concept in key_concepts:
            norm_concept = normalize_text(concept)
            if not norm_concept:
                continue
            concept_stems = set(tokenize(concept, remove_stopwords=True, stem=True))

            direct_match = norm_concept in norm_answer
            stem_overlap = (
                len(concept_stems & answer_stems) / max(1, len(concept_stems))
                if concept_stems
                else 0.0
            )
            if direct_match or stem_overlap >= 0.65:
                matched.append(concept)
            else:
                # Check fuzzy char n-gram similarity against sliding phrases if short
                fuzzy_hit = False
                if len(norm_answer) >= 4:
                    try:
                        cmat = self.char_vectorizer.fit_transform([norm_concept, norm_answer])
                        sim = float(cosine_similarity(cmat[0:1], cmat[1:2])[0][0])
                        if sim >= 0.42 and len(concept_stems & answer_stems) >= 1:
                            fuzzy_hit = True
                    except Exception:
                        fuzzy_hit = False
                if fuzzy_hit:
                    matched.append(concept)
                else:
                    missing.append(concept)

        total = len(matched) + len(missing)
        score = round((len(matched) / max(1, total)) * 100.0, 2)
        return matched, missing, score

    def evaluate(
        self,
        question_text: str,
        sample_answer: str,
        key_concepts: List[str],
        user_answer: str,
        category: str = "technical",
        corpus_texts: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Evaluate user answer across similarity, keyword coverage, relevance, and clarity."""
        if corpus_texts:
            self.fit_or_load(corpus_texts)
        elif self.vectorizer is None:
            self.fit_or_load([question_text, sample_answer])

        cleaned_user = user_answer.strip()
        user_tokens = tokenize(cleaned_user, remove_stopwords=True)

        if len(user_tokens) < 3:
            return {
                "similarity_score": 5.0,
                "keyword_score": 0.0,
                "relevance_score": 8.0,
                "technical_correctness_score": 3.0,
                "completeness_score": 5.0,
                "clarity_score": 12.0,
                "communication_score": 12.0,
                "logic_score": 8.0,
                "overall_score": 6.0,
                "matched_keywords": [],
                "missing_keywords": key_concepts,
                "feedback": (
                    "Your answer is too brief to evaluate meaningfully. Aim for 3-5 clear sentences "
                    "explaining the core concept, trade-offs, and a concrete example."
                ),
            }

        raw_sim = self._tfidf_similarity(cleaned_user, sample_answer)
        # Scale TF-IDF cosine similarity into realistic human-comparable 0-100 range
        # (authentic free-text answers sharing topic vocabulary typically get 0.25-0.65 cosine)
        similarity_score = round(min(100.0, raw_sim * 1.45), 2)

        matched, missing, keyword_score = self._match_keywords(cleaned_user, key_concepts)

        q_relevance = self._tfidf_similarity(cleaned_user, f"{question_text} {' '.join(key_concepts)}")
        relevance_score = round(
            min(100.0, 0.50 * min(100.0, q_relevance * 1.55) + 0.50 * keyword_score),
            2,
        )

        is_hr = category.lower() == "hr"
        clarity_score = compute_clarity_and_structure(cleaned_user, is_hr=is_hr)
        logic_score = compute_logic_score(cleaned_user)

        technical_correctness_score = round(
            min(100.0, 0.52 * similarity_score + 0.48 * keyword_score),
            2,
        )
        word_coverage_ratio = min(1.0, len(user_tokens) / max(18.0, len(tokenize(sample_answer, remove_stopwords=True)) * 0.75))
        completeness_score = round(
            min(100.0, 0.65 * keyword_score + 0.35 * (word_coverage_ratio * 100.0)),
            2,
        )
        communication_score = round(
            min(100.0, 0.65 * clarity_score + 0.35 * logic_score),
            2,
        )

        if is_hr:
            overall = (
                0.22 * similarity_score
                + 0.23 * keyword_score
                + 0.25 * relevance_score
                + 0.30 * communication_score
            )
        else:
            overall = (
                0.28 * technical_correctness_score
                + 0.22 * completeness_score
                + 0.20 * relevance_score
                + 0.15 * communication_score
                + 0.15 * logic_score
            )

        overall_score = round(min(100.0, max(0.0, overall)), 2)

        feedback_parts: List[str] = []
        if overall_score >= 80:
            feedback_parts.append("Strong, well-structured response covering the core concepts accurately.")
        elif overall_score >= 60:
            feedback_parts.append("Good foundation! Adding a few missing details will make this answer interview-ready.")
        elif overall_score >= 40:
            feedback_parts.append("Partially on track, but key concepts and depth are missing.")
        else:
            feedback_parts.append("Needs significant improvement in relevance and concept coverage.")

        if matched:
            feedback_parts.append(f"Concepts covered well: {', '.join(matched[:5])}.")
        if missing:
            feedback_parts.append(f"Consider incorporating: {', '.join(missing[:4])}.")

        if is_hr:
            star = analyze_star_structure(cleaned_user)
            missing_star = [k.upper() for k, present in star.items() if not present]
            if missing_star:
                feedback_parts.append(
                    f"For stronger behavioral storytelling, explicitly include STAR elements: {', '.join(missing_star)}."
                )
        elif len(user_tokens) < 20:
            feedback_parts.append("Elaborate slightly more with a concrete example or edge case.")

        if OPENAI_API_KEY:
            feedback_parts.append("NLP evaluation completed alongside optional external LLM configuration.")

        return {
            "similarity_score": similarity_score,
            "keyword_score": keyword_score,
            "relevance_score": relevance_score,
            "technical_correctness_score": technical_correctness_score,
            "completeness_score": completeness_score,
            "clarity_score": clarity_score,
            "communication_score": communication_score,
            "logic_score": logic_score,
            "overall_score": overall_score,
            "matched_keywords": matched,
            "missing_keywords": missing,
            "feedback": " ".join(feedback_parts),
        }


answer_evaluator = AnswerEvaluator()
