"""
skill_extractor.py
-------------------
Extracts a normalized set of skills from resume text.

    Resume -> Parser -> [Skill Extraction] -> Scoring -> Ranking

Approach
--------
Skill extraction here is intentionally *lexical*, not statistical: it is
the deterministic, explainable half of the pipeline that the semantic /
TF-IDF stages complement. It works in two steps:

1. Alias normalization: common abbreviations and variant spellings
   ("ML", "sklearn", "tf") are mapped to a single canonical skill name
   ("machine learning", "scikit-learn", "tensorflow") so that a resume
   which says "sklearn" still matches a job requirement written as
   "scikit-learn".
2. Boundary-safe matching: each canonical skill (and its aliases) is
   searched for as a whole word/phrase using regex word boundaries, so
   "r" doesn't match inside "director" and "go" doesn't match inside
   "goal".

The taxonomy below is deliberately small and readable rather than an
exhaustive NLP skills database — it's meant to be edited per job family.
"""

from __future__ import annotations

import re

# canonical_skill -> list of aliases that should also count as a match
SKILL_ALIASES: dict[str, list[str]] = {
    "python": ["python", "python3"],
    "sql": ["sql", "mysql", "postgresql", "postgres", "t-sql"],
    "machine learning": ["machine learning", "ml"],
    "deep learning": ["deep learning", "dl", "neural networks"],
    "scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "pandas": ["pandas"],
    "numpy": ["numpy"],
    "pytorch": ["pytorch", "torch"],
    "tensorflow": ["tensorflow", "tf keras", "keras"],
    "nlp": ["nlp", "natural language processing"],
    "docker": ["docker", "containerization"],
    "aws": ["aws", "amazon web services", "sagemaker", "s3", "ec2", "lambda"],
    "mlops": ["mlops", "ml ops"],
    "airflow": ["airflow", "apache airflow"],
    "git": ["git", "github", "gitlab", "version control"],
    "java": ["java"],
    "spring boot": ["spring boot", "spring"],
    "kafka": ["kafka"],
    "jenkins": ["jenkins", "ci/cd", "ci cd"],
    "statistics": ["statistics", "statistical modeling", "statistical analysis"],
    "a/b testing": ["a/b testing", "ab testing", "experimentation"],
}


def _build_pattern(aliases: list[str]) -> re.Pattern:
    escaped = [re.escape(a) for a in sorted(aliases, key=len, reverse=True)]
    pattern = r"(?<![a-zA-Z0-9])(" + "|".join(escaped) + r")(?![a-zA-Z0-9])"
    return re.compile(pattern, flags=re.IGNORECASE)


_COMPILED_PATTERNS: dict[str, re.Pattern] = {
    skill: _build_pattern(aliases) for skill, aliases in SKILL_ALIASES.items()
}


def extract_skills(text: str) -> set[str]:
    """
    Return the set of canonical skills found in the given text.

    Any skill name passed to `score_candidate` that isn't in the
    taxonomy above falls back to a simple substring/word-boundary
    search against the raw skill string, so job descriptions aren't
    limited to only the pre-defined taxonomy.
    """
    found = set()
    for skill, pattern in _COMPILED_PATTERNS.items():
        if pattern.search(text):
            found.add(skill)
    return found


def extract_required_skill(text: str, skill_name: str) -> bool:
    """
    Check whether a specific skill (which may or may not be in the
    taxonomy) appears in the text. Used for job-description skills
    that aren't pre-registered as canonical skills.
    """
    skill_lower = skill_name.lower().strip()

    if skill_lower in _COMPILED_PATTERNS:
        return bool(_COMPILED_PATTERNS[skill_lower].search(text))

    # Fallback: also check if the requested skill is an alias of a
    # canonical skill (e.g. job description says "sklearn").
    for canonical, aliases in SKILL_ALIASES.items():
        if skill_lower in [a.lower() for a in aliases]:
            return bool(_COMPILED_PATTERNS[canonical].search(text))

    # Last resort: raw word-boundary search for unrecognized skills.
    pattern = re.compile(
        r"(?<![a-zA-Z0-9])" + re.escape(skill_lower) + r"(?![a-zA-Z0-9])",
        flags=re.IGNORECASE,
    )
    return bool(pattern.search(text))


_EXPERIENCE_PATTERN = re.compile(
    r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+(?:of\s+)?experience", flags=re.IGNORECASE
)


def estimate_experience_years(text: str) -> float:
    """
    Best-effort extraction of years of experience from resume text,
    e.g. matches "4 years of experience" or "3+ years experience".
    Returns 0.0 if nothing is found (does not guess from date ranges,
    to avoid overclaiming precision).
    """
    matches = _EXPERIENCE_PATTERN.findall(text)
    if not matches:
        return 0.0
    return max(float(m) for m in matches)


# Degree hierarchy mapping
DEGREE_LEVELS = {
    "phd": 4,
    "ph.d.": 4,
    "doctorate": 4,
    "doctor of philosophy": 4,
    
    "master": 3,
    "masters": 3,
    "m.s.": 3,
    "m.tech": 3,
    "m.sc.": 3,
    "mba": 3,
    "m.b.a.": 3,
    
    "bachelor": 2,
    "bachelors": 2,
    "b.s.": 2,
    "b.tech": 2,
    "b.e.": 2,
    "b.a.": 2,
    "b.sc.": 2,
    
    "associate": 1,
    "associates": 1,
}

# Mapping of degrees to a clean display string
DEGREE_DISPLAY = {
    4: "PhD",
    3: "Master's",
    2: "Bachelor's",
    1: "Associate",
    0: "None"
}

# Common field keywords
EDUCATION_FIELDS = [
    "computer science", "data science", "statistics", "mathematics", "physics", 
    "electrical engineering", "software engineering", "information technology",
    "information systems", "mechanical engineering", "business administration",
    "finance", "marketing"
]

def extract_education(text: str) -> tuple[str, list[str]]:
    """
    Extract the highest degree and fields of study from the resume text.
    Returns:
        highest_degree: String like "PhD", "Master's", "Bachelor's", "Associate", or "None"
        fields_found: List of fields found in the text
    """
    text_lower = text.lower()
    
    # 1. Extract highest degree
    highest_level = 0
    # For PhD
    if re.search(r"\b(ph\.?d\.?|doctorate|doctor of philosophy)\b", text_lower):
        highest_level = 4
    # For Master's
    elif re.search(r"\b(master'?s?|m\.?s\.?|m\.?tech|m\.?sc\.?|mba|m\.?b\.?a\.?)\b", text_lower):
        highest_level = 3
    # For Bachelor's
    elif re.search(r"\b(bachelor'?s?|b\.?s\.?|b\.?tech|b\.?e\.?|b\.?a\.?|b\.?sc\.?)\b", text_lower):
        highest_level = 2
    # For Associate
    elif re.search(r"\b(associate'?s?)\b", text_lower):
        highest_level = 1
        
    highest_degree = DEGREE_DISPLAY[highest_level]
    
    # 2. Extract fields of study
    fields_found = []
    for field in EDUCATION_FIELDS:
        # Boundary-safe check
        pattern = r"\b" + re.escape(field) + r"\b"
        if re.search(pattern, text_lower):
            fields_found.append(field)
            
    return highest_degree, fields_found
