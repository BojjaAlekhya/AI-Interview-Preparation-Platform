import io
import json
import re
from typing import Any, Dict, List, Optional, Tuple

import docx
import PyPDF2
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SKILL_TAXONOMY: Dict[str, List[str]] = {
    "Programming Languages": [
        "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
        "sql", "r", "php", "kotlin", "swift", "scala", "bash",
    ],
    "Web & Backend": [
        "fastapi", "django", "flask", "react", "next.js", "node.js", "express",
        "html", "css", "tailwind", "rest api", "graphql", "sqlalchemy", "pydantic",
        "jwt", "oauth", "microservices",
    ],
    "Databases": [
        "postgresql", "mysql", "sqlite", "mongodb", "redis", "elasticsearch",
        "dynamodb", "oracle", "firebase", "supabase", "neon",
    ],
    "AI & Data Science": [
        "machine learning", "deep learning", "nlp", "natural language processing",
        "scikit-learn", "pandas", "numpy", "tensorflow", "pytorch", "keras",
        "xgboost", "lightgbm", "computer vision", "opencv", "transformers",
        "llm", "rag", "langchain", "data analysis", "statistics", "feature engineering",
        "matplotlib", "seaborn", "joblib",
    ],
    "Cloud & DevOps": [
        "docker", "kubernetes", "aws", "azure", "gcp", "git", "github", "ci/cd",
        "linux", "nginx", "render", "vercel", "terraform", "jenkins",
    ],
    "CS Fundamentals": [
        "data structures", "algorithms", "oop", "object-oriented programming",
        "system design", "operating systems", "computer networks", "dbms",
        "concurrency", "multithreading", "unit testing", "pytest",
    ],
    "Soft Skills": [
        "leadership", "communication", "problem solving", "teamwork",
        "collaboration", "agile", "scrum", "mentoring", "time management",
    ],
}

ACTION_VERBS = {
    "built", "developed", "designed", "implemented", "architected", "deployed",
    "optimized", "improved", "reduced", "increased", "automated", "led",
    "created", "engineered", "trained", "evaluated", "integrated", "launched",
}


class ResumeAnalyzer:
    """Real NLP/ML Resume Parser, Skill Extractor, Scorer, and Question Recommender."""

    def extract_text(self, file_bytes: bytes, filename: str) -> Tuple[str, str]:
        """Extract raw text from PDF or DOCX bytes."""
        lower = filename.lower()
        if lower.endswith(".pdf"):
            reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n".join(pages).strip(), "pdf"
        if lower.endswith(".docx"):
            document = docx.Document(io.BytesIO(file_bytes))
            chunks: List[str] = [p.text for p in document.paragraphs if p.text.strip()]
            for table in document.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        chunks.append(row_text)
            return "\n".join(chunks).strip(), "docx"
        raise ValueError("Unsupported file format. Please upload a PDF or DOCX file.")

    def extract_skills(self, text: str) -> Dict[str, List[str]]:
        """Detect skills categorized across technical and soft skill taxonomies."""
        lowered = text.lower()
        detected: Dict[str, List[str]] = {}
        for category, skills in SKILL_TAXONOMY.items():
            found: List[str] = []
            for skill in skills:
                escaped = re.escape(skill)
                # Boundary matching supporting symbols like c++, c#, node.js
                pattern = r"(?<![a-z0-9])" + escaped + r"(?![a-z0-9])"
                if re.search(pattern, lowered):
                    found.append(skill.title() if len(skill) > 3 else skill.upper())
            if found:
                detected[category] = found
        return detected

    def extract_tfidf_keywords(self, text: str, top_k: int = 12) -> List[Dict[str, Any]]:
        """Extract highest-weighted n-gram keywords using TF-IDF across resume lines."""
        lines = [line.strip() for line in re.split(r"[\n.!?]+", text) if len(line.strip()) > 10]
        if len(lines) < 2:
            lines = [text, "software engineering python sql machine learning backend projects"]

        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english",
            max_features=300,
            sublinear_tf=True,
        )
        try:
            matrix = vectorizer.fit_transform(lines)
            scores = matrix.mean(axis=0).A1
            vocab = vectorizer.get_feature_names_out()
            ranked = sorted(
                zip(vocab, scores),
                key=lambda item: float(item[1]),
                reverse=True,
            )
            results: List[Dict[str, Any]] = []
            for term, score in ranked:
                if term.isdigit() or len(term) < 3:
                    continue
                results.append({"keyword": term, "weight": round(float(score) * 100, 2)})
                if len(results) >= top_k:
                    break
            return results
        except Exception:
            return []

    def _extract_section_lines(self, text: str, headers: List[str]) -> List[str]:
        """Extract lines under matching resume section headers."""
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        captured: List[str] = []
        active = False
        stop_headers = {
            "education", "experience", "work experience", "projects", "skills",
            "technical skills", "certifications", "achievements", "summary", "objective",
        }
        for line in lines:
            clean_header = re.sub(r"[:\-_]+", "", line.lower()).strip()
            if any(clean_header == h or clean_header.startswith(h + " ") for h in headers) and len(clean_header) < 40:
                active = True
                continue
            if active and clean_header in stop_headers and len(clean_header) < 35:
                active = False
                continue
            if active:
                captured.append(line)
                if len(captured) >= 8:
                    break
        return captured

    def analyze_sections(self, text: str) -> Tuple[str, str, str]:
        """Summarize experience, projects, and education sections."""
        exp_lines = self._extract_section_lines(text, ["experience", "work experience", "internship", "internships", "employment"])
        proj_lines = self._extract_section_lines(text, ["projects", "academic projects", "personal projects", "key projects"])
        edu_lines = self._extract_section_lines(text, ["education", "academic background", "qualifications"])

        exp_summary = (
            " | ".join(exp_lines[:4])
            if exp_lines
            else "No dedicated Experience section header detected. Add internships, roles, or freelance work with measurable outcomes."
        )
        proj_summary = (
            " | ".join(proj_lines[:4])
            if proj_lines
            else "No dedicated Projects section header detected. Highlight 2-3 technical projects with tech stack and impact."
        )
        education_summary = (
            " | ".join(edu_lines[:3])
            if edu_lines
            else "Education details not clearly sectioned; include degree, institution, and graduation year."
        )
        return exp_summary[:600], proj_summary[:600], education_summary[:400]

    def score_and_suggest(
        self,
        text: str,
        detected_skills: Dict[str, List[str]],
        exp_summary: str,
        proj_summary: str,
    ) -> Tuple[float, List[str]]:
        """Compute deterministic ATS/interview readiness resume score and improvement suggestions."""
        lowered = text.lower()
        words = re.findall(r"\b\w+\b", text)
        word_count = len(words)
        total_skills = sum(len(v) for v in detected_skills.values())

        # Quantified metrics (%, numbers with units/scale)
        metrics_matches = re.findall(r"\b\d+(?:\.\d+)?%|\b\d+\+?\s*(?:users|requests|ms|seconds|projects|models|records|clients|students)\b", lowered)
        verb_hits = sum(1 for verb in ACTION_VERBS if re.search(r"\b" + verb + r"\b", lowered))

        score = 25.0
        suggestions: List[str] = []

        # Skills breadth (up to 25 pts)
        score += min(25.0, total_skills * 2.2)
        if total_skills < 6:
            suggestions.append("List more specific tools, frameworks, and core CS skills (aim for 8-15 relevant technical skills).")

        # Length & detail (up to 15 pts)
        if 200 <= word_count <= 900:
            score += 15.0
        elif word_count >= 100:
            score += 9.0
            suggestions.append("Expand bullet points slightly with architecture and technical decisions (ideal length: 300-750 words).")
        else:
            score += 4.0
            suggestions.append("Resume text appears very short. Ensure it is not a scanned image PDF and includes project details.")

        # Quantified impact (up to 15 pts)
        score += min(15.0, len(metrics_matches) * 5.0)
        if len(metrics_matches) < 2:
            suggestions.append("Add quantifiable results (e.g., 'Improved API latency by 35%' or 'Processed 10,000+ records').")

        # Strong action verbs (up to 10 pts)
        score += min(10.0, verb_hits * 2.0)
        if verb_hits < 3:
            suggestions.append("Start bullet points with strong action verbs such as Built, Designed, Optimized, or Automated.")

        # Sections (up to 10 pts)
        if not exp_summary.startswith("No dedicated"):
            score += 5.0
        else:
            suggestions.append("Include a clearly labeled Experience or Internship section.")
        if not proj_summary.startswith("No dedicated"):
            score += 5.0
        else:
            suggestions.append("Include a dedicated Projects section detailing problem, tech stack, and outcome.")

        if "github" not in lowered and "linkedin" not in lowered:
            suggestions.append("Add links to your GitHub portfolio and LinkedIn profile.")

        if not suggestions:
            suggestions.append("Well-structured resume! Tailor the top summary keywords to match each target job description.")

        return round(min(100.0, score), 2), suggestions

    def recommend_questions(
        self,
        text: str,
        detected_skills: Dict[str, List[str]],
        question_bank: List[Any],
        top_n: int = 6,
    ) -> List[Dict[str, Any]]:
        """Use TF-IDF + Cosine Similarity to match resume content to interview questions plus tailored prompts."""
        flat_skills = [s for group in detected_skills.values() for s in group]
        resume_profile = f"{text[:2500]} {' '.join(flat_skills)}"
        generated: List[Dict[str, Any]] = []

        if question_bank:
            docs = [resume_profile] + [
                f"{q.title} {q.topic} {q.question_text} {' '.join(json.loads(q.key_concepts or '[]'))}"
                for q in question_bank
            ]
            vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
            mat = vec.fit_transform(docs)
            sims = cosine_similarity(mat[0:1], mat[1:])[0]
            ranked_indices = sims.argsort()[::-1][:top_n]
            for idx in ranked_indices:
                q = question_bank[int(idx)]
                generated.append(
                    {
                        "question_id": q.id,
                        "title": q.title,
                        "topic": q.topic,
                        "category": q.category,
                        "difficulty": q.difficulty,
                        "question_text": q.question_text,
                        "relevance_match": round(min(99.0, max(15.0, float(sims[idx]) * 180.0)), 1),
                    }
                )

        # Add tailored dynamic questions referencing detected skills
        if flat_skills:
            top_skills = ", ".join(flat_skills[:4])
            generated.insert(
                0,
                {
                    "question_id": None,
                    "title": f"Deep Dive: {flat_skills[0]} Architecture",
                    "topic": "Resume Project Deep-Dive",
                    "category": "technical",
                    "difficulty": "medium",
                    "question_text": (
                        f"Your resume highlights {top_skills}. Walk through a challenging bug or scaling bottleneck "
                        f"you solved using {flat_skills[0]} and explain the trade-offs you considered."
                    ),
                    "relevance_match": 96.0,
                },
            )

        return generated[:top_n]

    def match_job_description(
        self,
        resume_text: str,
        detected_skills: Dict[str, List[str]],
        job_description: str,
    ) -> Tuple[Optional[float], List[str]]:
        """Compute TF-IDF similarity and missing skills against an optional target job description."""
        jd_clean = (job_description or "").strip()
        if len(jd_clean) < 15:
            return None, []

        resume_skills_lower = {
            skill.lower() for grp in detected_skills.values() for skill in grp
        }
        jd_skills = self.extract_skills(jd_clean)
        jd_skills_flat = [skill for grp in jd_skills.values() for skill in grp]
        missing_skills = [
            skill for skill in jd_skills_flat if skill.lower() not in resume_skills_lower
        ]

        try:
            vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)
            mat = vec.fit_transform([resume_text[:4000], jd_clean[:4000]])
            tfidf_sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
        except Exception:
            tfidf_sim = 0.0

        if jd_skills_flat:
            skill_overlap = (len(jd_skills_flat) - len(missing_skills)) / len(jd_skills_flat)
            match_pct = 0.45 * min(1.0, tfidf_sim * 1.8) * 100.0 + 0.55 * (skill_overlap * 100.0)
        else:
            match_pct = min(100.0, tfidf_sim * 185.0)

        return round(min(100.0, max(0.0, match_pct)), 2), missing_skills[:12]


resume_analyzer = ResumeAnalyzer()
