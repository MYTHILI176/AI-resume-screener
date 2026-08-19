"""
ranker.py
---------
Orchestrates the full pipeline and writes results to CSV/JSON:

    Resume -> Parser -> Skill Extraction -> TF-IDF + Semantic Similarity
    -> Weighted Scoring -> [Ranking] -> LLM Explanation -> CSV/JSON + Dashboard

Also applies a "shortlist" threshold: candidates in the top N (default 5)
by score are flagged as `shortlisted = True` in the output, so the
dashboard and CSV both make the cut line explicit rather than requiring
the reader to eyeball a sorted list.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from .explainer import explain_candidate
from .parser import parse_resumes_in_directory
from .scorer import score_candidate


def rank_resumes(
    resumes_dir: str,
    job_description_path: str,
    shortlist_size: int = 5,
    score_threshold: float = 50.0,
    generate_explanations: bool = True,
) -> pd.DataFrame:
    """
    Run the full pipeline over every resume in `resumes_dir` and return a
    DataFrame sorted by final_score (descending), with a `shortlisted`
    boolean column marking the top `shortlist_size` candidates who also
    meet the `score_threshold`.
    """
    with open(job_description_path, "r", encoding="utf-8") as f:
        job_description = json.load(f)

    parsed_resumes = parse_resumes_in_directory(resumes_dir)
    if not parsed_resumes:
        raise ValueError(f"No parseable resumes found in '{resumes_dir}'")

    rows = []
    for resume in parsed_resumes:
        breakdown = score_candidate(
            resume_text=resume.raw_text,
            candidate_name=resume.candidate_name,
            file_path=resume.file_path,
            job_description=job_description,
        )

        explanation = ""
        if generate_explanations:
            explanation = explain_candidate(
                breakdown, job_title=job_description.get("job_title", "this role")
            )

        rows.append(
            {
                "candidate_name": breakdown.candidate_name,
                "file_path": breakdown.file_path,
                "final_score": breakdown.final_score,
                "required_skills_matched": ", ".join(breakdown.required_skills.matched),
                "required_skills_missing": ", ".join(breakdown.required_skills.missing),
                "required_skill_coverage": round(breakdown.required_skills.coverage, 2),
                "preferred_skills_matched": ", ".join(breakdown.preferred_skills.matched),
                "preferred_skills_missing": ", ".join(breakdown.preferred_skills.missing),
                "preferred_skill_coverage": round(breakdown.preferred_skills.coverage, 2),
                "tfidf_similarity": breakdown.tfidf_similarity,
                "semantic_similarity": breakdown.semantic_similarity,
                "experience_years": breakdown.experience_years,
                "experience_score": breakdown.experience_score,
                "education_degree": breakdown.education_degree,
                "education_fields": ", ".join(breakdown.education_fields),
                "education_score": breakdown.education_score,
                "weight_required_skills": breakdown.weights_used.get("required_skills", 0.35),
                "weight_preferred_skills": breakdown.weights_used.get("preferred_skills", 0.10),
                "weight_tfidf_similarity": breakdown.weights_used.get("tfidf_similarity", 0.20),
                "weight_semantic_similarity": breakdown.weights_used.get("semantic_similarity", 0.20),
                "weight_experience": breakdown.weights_used.get("experience", 0.05),
                "weight_education": breakdown.weights_used.get("education", 0.10),
                "explanation": explanation,
            }
        )

    df = pd.DataFrame(rows).sort_values("final_score", ascending=False).reset_index(drop=True)
    df.insert(0, "rank", df.index + 1)
    df["shortlisted"] = (df["rank"] <= shortlist_size) & (df["final_score"] >= score_threshold)
    return df


def save_results(df: pd.DataFrame, output_dir: str) -> tuple[str, str]:
    """Write results to both CSV and JSON in `output_dir`. Returns the two paths."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    csv_path = out_path / "ranked_candidates.csv"
    json_path = out_path / "ranked_candidates.json"

    df.to_csv(csv_path, index=False)
    df.to_json(json_path, orient="records", indent=2)

    return str(csv_path), str(json_path)


def main():
    parser = argparse.ArgumentParser(
        description="Rank resumes against a job description and export results."
    )
    parser.add_argument(
        "--resumes-dir", default="data/sample_resumes", help="Directory of resume files."
    )
    parser.add_argument(
        "--job-description",
        default="data/job_description.json",
        help="Path to the job description JSON file.",
    )
    parser.add_argument(
        "--output-dir", default="output", help="Directory to write ranked_candidates.csv/json."
    )
    parser.add_argument(
        "--shortlist-size", type=int, default=5, help="Number of top candidates to shortlist."
    )
    parser.add_argument(
        "--score-threshold", type=float, default=50.0, help="Minimum score to be shortlisted."
    )
    parser.add_argument(
        "--no-explanations",
        action="store_true",
        help="Skip LLM explanation generation (faster, useful for testing).",
    )
    args = parser.parse_args()

    df = rank_resumes(
        resumes_dir=args.resumes_dir,
        job_description_path=args.job_description,
        shortlist_size=args.shortlist_size,
        score_threshold=args.score_threshold,
        generate_explanations=not args.no_explanations,
    )

    csv_path, json_path = save_results(df, args.output_dir)

    print(f"\nRanked {len(df)} candidates. Top {args.shortlist_size} shortlisted.\n")
    print(df[["rank", "candidate_name", "final_score", "shortlisted"]].to_string(index=False))
    print(f"\nSaved results to:\n  {csv_path}\n  {json_path}")


if __name__ == "__main__":
    main()
