"""
scorer.py
---------
Computes a weighted match score between a resume and a job description.

    Resume -> Parser -> Skill Extraction -> [TF-IDF + Semantic Similarity
    -> Weighted Scoring] -> Ranking -> LLM Explanation

Why both TF-IDF and semantic similarity?
-----------------------------------------
- TF-IDF + cosine similarity captures *lexical* overlap: it rewards
  resumes that use the same specific terminology as the job description.
  It's fast, deterministic, and has no external dependencies.
- Semantic (sentence-embedding) similarity captures *meaning*: a resume
  that says "built predictive models for churn" should score well
  against a job description asking for "machine learning experience"
  even though the exact words differ. This catches paraphrasing that
  TF-IDF misses.
- Using both and blending them is more robust than either alone: TF-IDF
  guards against embeddings being fooled by generic fluent language,
  and embeddings guard against TF-IDF missing true synonyms.

Required vs. preferred skills
------------------------------
Required skills are weighted far more heavily than preferred skills,
and missing *all* required skills should tank a candidate's score even
if their resume text is otherwise fluent and topically similar — this
mirrors how a human recruiter would screen: preferred skills are a
tie-breaker/bonus, required skills are a gate.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .skill_extractor import extract_required_skill, estimate_experience_years, extract_education

# Semantic embeddings are an optional dependency. The pipeline must still
# run (with a slightly lower-fidelity score) if sentence-transformers
# isn't installed, e.g. in a lightweight CI environment.
try:
    from sentence_transformers import SentenceTransformer
    import numpy as np

    _SEMANTIC_AVAILABLE = True
except ImportError:  # pragma: no cover
    _SEMANTIC_AVAILABLE = False

_EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
_embedding_model = None  # lazy-loaded singleton, avoids reloading per resume


def _get_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer(_EMBEDDING_MODEL_NAME)
    return _embedding_model


@dataclass
class SkillMatchResult:
    matched: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)

    @property
    def coverage(self) -> float:
        total = len(self.matched) + len(self.missing)
        return len(self.matched) / total if total else 0.0


@dataclass
class ScoreBreakdown:
    candidate_name: str
    file_path: str
    final_score: float  # 0-100
    required_skills: SkillMatchResult
    preferred_skills: SkillMatchResult
    tfidf_similarity: float  # 0-1
    semantic_similarity: float | None  # 0-1, None if unavailable
    experience_years: float
    experience_score: float  # 0-1
    education_degree: str
    education_fields: list[str]
    education_score: float  # 0-1
    weights_used: dict


def _tfidf_similarity(resume_text: str, jd_text: str) -> float:
    vectorizer = TfidfVectorizer(stop_words="english")
    matrix = vectorizer.fit_transform([jd_text, resume_text])
    sim = cosine_similarity(matrix[0:1], matrix[1:2])[0][0]
    return float(sim)


def _semantic_similarity(resume_text: str, jd_text: str) -> float | None:
    if not _SEMANTIC_AVAILABLE:
        return None
    model = _get_embedding_model()
    embeddings = model.encode([jd_text, resume_text], normalize_embeddings=True)
    sim = float(np.dot(embeddings[0], embeddings[1]))
    return sim


def _match_skills(resume_text: str, skills: list[str]) -> SkillMatchResult:
    result = SkillMatchResult()
    for skill in skills:
        if extract_required_skill(resume_text, skill):
            result.matched.append(skill)
        else:
            result.missing.append(skill)
    return result


def score_candidate(
    resume_text: str,
    candidate_name: str,
    file_path: str,
    job_description: dict,
) -> ScoreBreakdown:
    """
    Score a single resume against a job description dict (see
    data/job_description.json for the expected shape).
    """
    required = job_description.get("required_skills", [])
    preferred = job_description.get("preferred_skills", [])
    weights = job_description.get(
        "weights",
        {
            "required_skills": 0.35,
            "preferred_skills": 0.10,
            "tfidf_similarity": 0.20,
            "semantic_similarity": 0.20,
            "experience": 0.05,
            "education": 0.10,
        },
    )
    min_experience = job_description.get("min_experience_years", 0)
    jd_text = job_description.get("description", "") + " " + " ".join(required + preferred)

    required_result = _match_skills(resume_text, required)
    preferred_result = _match_skills(resume_text, preferred)

    tfidf_sim = _tfidf_similarity(resume_text, jd_text)
    semantic_sim = _semantic_similarity(resume_text, jd_text)

    years = estimate_experience_years(resume_text)
    experience_score = min(years / min_experience, 1.0) if min_experience > 0 else 1.0

    # Education scoring
    edu_reqs = job_description.get("education_requirements", {})
    min_degree_str = edu_reqs.get("min_degree", "Bachelor")
    pref_degree_str = edu_reqs.get("preferred_degree", "Master")
    preferred_fields = [f.lower() for f in edu_reqs.get("preferred_fields", [])]
    
    degree_mapping = {
        "phd": 4, "ph.d.": 4, "doctorate": 4, "doctor of philosophy": 4,
        "master": 3, "master's": 3, "masters": 3, "m.s.": 3, "m.tech": 3, "m.sc.": 3, "mba": 3,
        "bachelor": 2, "bachelor's": 2, "bachelors": 2, "b.s.": 2, "b.tech": 2, "b.e.": 2, "b.a.": 2,
        "associate": 1, "associates": 1, "none": 0
    }
    
    min_level = degree_mapping.get(min_degree_str.lower(), 2)
    pref_level = degree_mapping.get(pref_degree_str.lower(), 3)
    
    highest_degree, fields_found = extract_education(resume_text)
    candidate_level = degree_mapping.get(highest_degree.lower(), 0)
    
    # Calculate degree score (out of 0.7)
    if candidate_level >= pref_level:
        degree_score = 0.7
    elif candidate_level >= min_level:
        degree_score = 0.5
    elif candidate_level > 0:
        degree_score = 0.2
    else:
        degree_score = 0.0
        
    # Calculate field score (out of 0.3)
    field_score = 0.0
    if preferred_fields:
        if any(f in preferred_fields for f in fields_found):
            field_score = 0.3
    else:
        field_score = 0.3 if fields_found else 0.0
        
    education_score = min(1.0, degree_score + field_score)

    # If semantic embeddings aren't available, redistribute their weight
    # to TF-IDF so the score still sums to 100% and remains comparable.
    effective_weights = dict(weights)
    if semantic_sim is None:
        effective_weights["tfidf_similarity"] += effective_weights.get(
            "semantic_similarity", 0.0
        )
        effective_weights["semantic_similarity"] = 0.0

    final = (
        required_result.coverage * effective_weights.get("required_skills", 0)
        + preferred_result.coverage * effective_weights.get("preferred_skills", 0)
        + tfidf_sim * effective_weights.get("tfidf_similarity", 0)
        + (semantic_sim or 0.0) * effective_weights.get("semantic_similarity", 0)
        + experience_score * effective_weights.get("experience", 0)
        + education_score * effective_weights.get("education", 0)
    )
    final_score_100 = round(final * 100, 2)

    return ScoreBreakdown(
        candidate_name=candidate_name,
        file_path=file_path,
        final_score=final_score_100,
        required_skills=required_result,
        preferred_skills=preferred_result,
        tfidf_similarity=round(tfidf_sim, 4),
        semantic_similarity=round(semantic_sim, 4) if semantic_sim is not None else None,
        experience_years=years,
        experience_score=round(experience_score, 4),
        education_degree=highest_degree,
        education_fields=fields_found,
        education_score=round(education_score, 4),
        weights_used=effective_weights,
    )
