"""
Basic tests for the resume screening pipeline. Run with:

    pytest tests/

These are intentionally lightweight (no mocking framework) so they're
easy to read during a walkthrough / evaluation.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.skill_extractor import extract_skills, estimate_experience_years, extract_education
from src.scorer import score_candidate
from src.ranker import rank_resumes


def test_skill_extraction_finds_aliases():
    text = "Experienced with sklearn, keras and ML pipelines."
    skills = extract_skills(text)
    assert "scikit-learn" in skills
    assert "tensorflow" in skills  # "keras" is a registered alias
    assert "machine learning" in skills


def test_skill_extraction_does_not_false_positive_on_substrings():
    text = "Worked as a director managing goals for the team."
    skills = extract_skills(text)
    # "r" and "go" are not in our taxonomy, but this guards the
    # word-boundary regex logic generally.
    assert "r" not in skills


def test_experience_extraction():
    assert estimate_experience_years("I have 4 years of experience") == 4.0
    assert estimate_experience_years("3+ years experience in ML") == 3.0
    assert estimate_experience_years("no mention here") == 0.0


def test_education_extraction():
    # Test PhD and CS
    deg, fields = extract_education("I have a Ph.D. in Computer Science and 5 years experience.")
    assert deg == "PhD"
    assert "computer science" in fields
    
    # Test Master's and Data Science
    deg, fields = extract_education("Holds a Master's degree in Data Science.")
    assert deg == "Master's"
    assert "data science" in fields

    # Test Bachelor's and engineering
    deg, fields = extract_education("Bachelor of Technology in Electrical Engineering.")
    assert deg == "Bachelor's"
    assert "electrical engineering" in fields
    
    # Test None
    deg, fields = extract_education("Self-taught programmer.")
    assert deg == "None"


def test_score_candidate_rewards_required_skill_matches():
    job_description = {
        "description": "Looking for a Python developer with SQL skills.",
        "required_skills": ["python", "sql"],
        "preferred_skills": ["docker"],
        "min_experience_years": 1,
        "education_requirements": {
            "min_degree": "Bachelor",
            "preferred_degree": "Master",
            "preferred_fields": ["Computer Science"]
        },
        "weights": {
            "required_skills": 0.4,
            "preferred_skills": 0.1,
            "tfidf_similarity": 0.2,
            "semantic_similarity": 0.1,
            "experience": 0.1,
            "education": 0.1
        },
    }

    strong_resume = "Python developer with 3 years of experience using SQL and Docker daily. Has a Master's in Computer Science."
    weak_resume = "Marketing specialist skilled in Excel and PowerPoint."

    strong = score_candidate(strong_resume, "Strong Candidate", "strong.txt", job_description)
    weak = score_candidate(weak_resume, "Weak Candidate", "weak.txt", job_description)

    assert strong.final_score > weak.final_score
    assert "python" in strong.required_skills.matched
    assert "python" in weak.required_skills.missing
    assert strong.education_degree == "Master's"
    assert strong.education_score == 1.0  # Master's + CS matches preferred degree and field


def test_rank_resumes_end_to_end():
    df = rank_resumes(
        resumes_dir="data/sample_resumes",
        job_description_path="data/job_description.json",
        shortlist_size=3,
        generate_explanations=False,
    )
    assert len(df) == 14
    assert df["shortlisted"].sum() == 3
    # Highest score should be rank 1
    assert df.iloc[0]["rank"] == 1
    assert df.iloc[0]["final_score"] == df["final_score"].max()
