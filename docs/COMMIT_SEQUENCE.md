# Suggested commit sequence

A clean, incremental history reads much better in review than one giant
commit. Suggested order below — each commit should leave the repo in a
working state. Copy-paste-friendly.

```bash
git init
git branch -M main

# 1. Skeleton + job description config
git add README.md .gitignore requirements.txt data/job_description.json
git commit -m "Initial project skeleton, requirements, and job description config"

# 2. Parser
git add src/__init__.py src/parser.py
git commit -m "Add resume parser for PDF, DOCX, and TXT formats"

# 3. Skill extraction
git add src/skill_extractor.py
git commit -m "Add skill extraction with alias normalization and experience parsing"

# 4. Scoring (TF-IDF + semantic + weighted)
git add src/scorer.py
git commit -m "Add TF-IDF and semantic similarity scoring with required/preferred skill weighting"

# 5. LLM explanation
git add src/explainer.py
git commit -m "Add AI recruiter explanation via Claude, with template fallback"

# 6. Ranking + CLI + CSV/JSON export
git add src/ranker.py
git commit -m "Add pipeline orchestrator with CLI, Top-N shortlist, and CSV/JSON export"

# 7. Sample data for demoing without real resumes
git add data/sample_resumes/
git commit -m "Add synthetic sample resumes for demo and testing"

# 8. Tests
git add tests/
git commit -m "Add pytest tests for skill extraction, scoring, and ranking"

# 9. Dashboard
git add dashboard/
git commit -m "Add Streamlit dashboard with ranking table, shortlist, and comparison view"

# 10. Docs / evaluation prep
git add docs/
git commit -m "Add evaluation notes and screenshots folder"

# 11. Screenshots + final README polish (do this LAST, after a real run)
git add docs/screenshots/ README.md
git commit -m "Add dashboard screenshots and finalize README"

git remote add origin https://github.com/your-github-username/resume-screener.git
git push -u origin main
```

## Notes

- Commit 11 should happen *after* you've run the pipeline with a real
  `ANTHROPIC_API_KEY` at least once and captured screenshots of the real
  (non-template) LLM explanation — don't screenshot the fallback template.
- If you already have uncommitted work, `git log --oneline` before your
  evaluation and be ready to narrate 2-3 commits in this sequence — it
  demonstrates you built this iteratively rather than dumping one commit.
- Keep `output/*.csv` and `*.json` out of git (already handled by
  `.gitignore`) — generated artifacts shouldn't be versioned; the
  evaluator should generate their own by running the pipeline.
