"""
explainer.py
------------
Generates a short, human-readable "AI recruiter" explanation for why a
candidate received the score they did.

    ... -> Weighted Scoring -> Ranking -> [LLM Explanation] -> CSV/JSON + Dashboard

Design notes
------------
- The LLM is given the *already-computed* score breakdown (matched
  skills, missing skills, similarity numbers) rather than being asked to
  invent a judgment from scratch. This keeps the explanation grounded in
  the deterministic scoring logic instead of letting the model
  hallucinate a different opinion than the numbers actually say.
- If no ANTHROPIC_API_KEY is set (or the `anthropic` package isn't
  installed), the module falls back to a template-based explanation
  built from the same score breakdown, so the pipeline never hard-fails
  just because an API key is missing — useful for offline demos and CI.
"""

from __future__ import annotations

import os

from .scorer import ScoreBreakdown

_SYSTEM_PROMPT = (
    "You are an AI recruiting assistant. You are given a candidate's "
    "computed match score breakdown against a job description. Write a "
    "concise, professional 2-3 sentence explanation of the match for a "
    "hiring manager. Reference specific matched and missing skills by "
    "name. Be honest about gaps -- do not oversell a weak match. Do not "
    "invent information that is not present in the provided breakdown."
)


def _build_user_prompt(breakdown: ScoreBreakdown, job_title: str) -> str:
    return f"""
Job title: {job_title}

Candidate: {breakdown.candidate_name}
Final match score: {breakdown.final_score}/100

Required skills matched: {', '.join(breakdown.required_skills.matched) or 'none'}
Required skills missing: {', '.join(breakdown.required_skills.missing) or 'none'}
Preferred skills matched: {', '.join(breakdown.preferred_skills.matched) or 'none'}
Preferred skills missing: {', '.join(breakdown.preferred_skills.missing) or 'none'}
Estimated years of experience: {breakdown.experience_years}
Highest education degree: {breakdown.education_degree}
Education fields: {', '.join(breakdown.education_fields) or 'none'}
Text similarity to job description (TF-IDF): {breakdown.tfidf_similarity}
Semantic similarity to job description: {breakdown.semantic_similarity}

Write the explanation now.
""".strip()


def _template_explanation(breakdown: ScoreBreakdown) -> str:
    """Deterministic fallback explanation, used when no LLM is available."""
    req = breakdown.required_skills
    pref = breakdown.preferred_skills

    if breakdown.final_score >= 75:
        opener = f"{breakdown.candidate_name} is a strong match"
    elif breakdown.final_score >= 50:
        opener = f"{breakdown.candidate_name} is a moderate match"
    else:
        opener = f"{breakdown.candidate_name} is a weak match"

    parts = [f"{opener} ({breakdown.final_score}/100)."]

    if req.matched:
        parts.append(f"Covers required skills: {', '.join(req.matched)}.")
    if req.missing:
        parts.append(f"Missing required skills: {', '.join(req.missing)}.")
    if pref.matched:
        parts.append(f"Also brings preferred skills: {', '.join(pref.matched)}.")
    if breakdown.experience_years:
        parts.append(f"Reports {breakdown.experience_years} years of experience.")
    if breakdown.education_degree != "None":
        field_str = f" in {', '.join(breakdown.education_fields)}" if breakdown.education_fields else ""
        parts.append(f"Holds a {breakdown.education_degree} degree{field_str}.")

    return " ".join(parts)


def explain_candidate(
    breakdown: ScoreBreakdown,
    job_title: str = "this role",
    model: str = "claude-sonnet-4-6",
) -> str:
    """
    Return a 2-3 sentence recruiter-style explanation for a candidate's
    score. Uses the Anthropic API if ANTHROPIC_API_KEY is set and the
    `anthropic` package is installed; otherwise falls back to a
    deterministic template built from the same score breakdown.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return _template_explanation(breakdown)

    try:
        import anthropic
    except ImportError:
        return _template_explanation(breakdown)

    try:
        client = anthropic.Anthropic(api_key=api_key)
        response = client.messages.create(
            model=model,
            max_tokens=200,
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": _build_user_prompt(breakdown, job_title)}],
        )
        text_blocks = [b.text for b in response.content if getattr(b, "type", None) == "text"]
        return "".join(text_blocks).strip() or _template_explanation(breakdown)
    except Exception as exc:  # noqa: BLE001 - never let an API hiccup break the pipeline
        print(f"[explainer] LLM call failed, using template fallback: {exc}")
        return _template_explanation(breakdown)
