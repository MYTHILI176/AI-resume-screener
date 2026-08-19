# 🧠 AI Resume Screener

An end-to-end AI-assisted resume screening and ranking pipeline that
parses resumes, extracts skills, scores candidates against a job
description using a blend of lexical and semantic similarity, and
produces an AI-generated recruiter explanation for every candidate —
with an interactive Streamlit dashboard on top.

Built by **Mythili**

---

## Architecture

```
Resume (.pdf / .docx / .txt)
        │
        ▼
   ┌─────────┐
   │ Parser  │  src/parser.py — extracts and normalizes raw text
   └────┬────┘
        ▼
┌────────────────┐
│ Skill Extraction│ src/skill_extractor.py — alias-normalized skill/keyword
└────────┬────────┘  matching + years-of-experience extraction
         ▼
┌─────────────────────────────┐
│ TF-IDF + Semantic Similarity │ src/scorer.py — lexical overlap (TF-IDF/
└────────────┬─────────────────┘ cosine) AND meaning overlap (sentence
             ▼                    embeddings), computed independently
   ┌───────────────────┐
   │  Weighted Scoring  │  Required skills, preferred skills, TF-IDF sim,
   └─────────┬──────────┘  semantic sim, and experience combined via
             ▼             configurable weights (data/job_description.json)
       ┌───────────┐
       │  Ranking  │  src/ranker.py — sorts candidates, flags a
       └─────┬─────┘  Top-N shortlist based on minimum score thresholds
             ▼
   ┌───────────────────┐
   │  LLM Explanation   │  src/explainer.py — Claude explains the *already
   └─────────┬──────────┘  computed* score in plain English (falls back to
             ▼             a deterministic template with no API key set)
   ┌────────────────────────┐
   │ CSV / JSON + Dashboard  │  output/ranked_candidates.{csv,json}
   └────────────────────────┘  dashboard/app.py — Streamlit UI
```

### Why this design

- **TF-IDF *and* semantic embeddings, not just one.** TF-IDF rewards
  resumes that reuse the job description's exact terminology; sentence
  embeddings catch paraphrased matches TF-IDF would miss (e.g. "built
  predictive models for churn" ↔ "machine learning experience"). Blending
  both is more robust than either alone.
- **Required vs. preferred skills are scored separately**, with required
  skills weighted far more heavily. This mirrors how a human recruiter
  actually screens: preferred skills are a bonus/tie-breaker, required
  skills are closer to a gate. See `data/job_description.json` → `weights`.
- **Dynamic Shortlisting**. Candidates are shortlisted not just by being in
  the Top-N, but by passing a configurable minimum score threshold. This prevents
  weak candidates from being shortlisted just because they were the "best of the worst".
- **The LLM explains a score it didn't compute.** The explanation model
  is given the already-computed breakdown (matched/missing skills,
  similarity numbers) and asked to summarize it, not to freelance a
  separate opinion. This keeps the explanation grounded and avoids the
  LLM contradicting the deterministic score.
- **Every optional dependency degrades gracefully.** No `sentence-transformers`?
  The pipeline falls back to TF-IDF-only scoring (weight is redistributed
  automatically). No `ANTHROPIC_API_KEY`? Explanations fall back to a
  template built from the same score breakdown. The pipeline never
  hard-fails because of a missing API key.

### Design Tradeoffs

1. **Deterministic Scoring vs. Pure LLM Evaluation:** We chose a deterministic approach (TF-IDF + embeddings + regex skill extraction) for the core score, rather than asking an LLM to rate the resume. **Tradeoff:** This requires maintaining a skill taxonomy (`skill_extractor.py`), but the benefit is massive: scores are 100% reproducible, mathematically explainable, and run orders of magnitude faster (and cheaper) than zero-shot LLM evaluations.
2. **Local Sentence Embeddings vs. Cloud API:** We default to a small `sentence-transformers` model (`all-MiniLM-L6-v2`) running locally. **Tradeoff:** This adds a hefty dependency (`torch`) and a slight startup delay to download weights. However, it ensures the pipeline can run entirely offline without leaking PII (candidate resumes) to a third-party embedding provider like OpenAI.
3. **Threshold-based Shortlisting vs. Fixed Top-N:** We added a hard score threshold (default 50/100) on top of the Top-N ranking. **Tradeoff:** The recruiter might see fewer than N candidates shortlisted if the applicant pool is weak. This is a deliberate design choice to prevent the system from endorsing poor fits just to fill a quota.

---

## Project structure

```
resume-screener/
├── src/
│   ├── parser.py          # PDF/DOCX/TXT → normalized text
│   ├── skill_extractor.py # skill taxonomy + alias matching, experience parsing
│   ├── scorer.py          # TF-IDF + semantic similarity + weighted score
│   ├── explainer.py        # LLM (Claude) recruiter explanation, with fallback
│   └── ranker.py           # pipeline orchestrator, CLI, CSV/JSON export
├── dashboard/
│   └── app.py               # Streamlit dashboard (ranking, shortlist, compare)
├── data/
│   ├── job_description.json # required/preferred skills + weights
│   └── sample_resumes/      # 5 synthetic demo resumes
├── output/                  # generated ranked_candidates.csv / .json
├── tests/
│   └── test_pipeline.py     # pytest tests for extraction/scoring/ranking
├── docs/
│   ├── screenshots/          # dashboard screenshots (add your own)
│   ├── EVALUATION_NOTES.md   # talking points for the evaluation
│   └── COMMIT_SEQUENCE.md    # suggested git commit plan
├── requirements.txt
└── README.md
```

---

## Setup

```bash
git clone https://github.com/your-github-username/resume-screener.git
cd resume-screener
python3 -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt
```

Semantic embeddings and LLM explanations are optional — the pipeline
runs without them, just with a lower-fidelity score / template explanation.
To enable them fully:

```bash
export ANTHROPIC_API_KEY="sk-ant-..."   # enables real LLM explanations
```

## Usage

**Run the pipeline from the command line:**

```bash
python -m src.ranker \
  --resumes-dir data/sample_resumes \
  --job-description data/job_description.json \
  --output-dir output \
  --shortlist-size 5
```

This prints a ranked table and writes `output/ranked_candidates.csv` and
`.json`.

**Launch the dashboard:**

```bash
streamlit run dashboard/app.py
```

Then either load `output/ranked_candidates.json` (generated above) or
run the pipeline directly from the sidebar.

**Run tests:**

```bash
pytest tests/
```

---

## Scoring methodology

Final score (0–100) is a weighted sum of six components, each normalized
to 0–1 before weighting (weights configurable in `data/job_description.json`):

| Component | Default weight | What it measures |
|---|---|---|
| Required skill coverage | 35% | Fraction of required skills found in the resume |
| Preferred skill coverage | 10% | Fraction of preferred/nice-to-have skills found |
| TF-IDF similarity | 20% | Lexical/keyword overlap with the job description |
| Semantic similarity | 20% | Meaning-level overlap via sentence embeddings |
| Experience match | 5% | Estimated years of experience vs. minimum required |
| Education match | 10% | Highest degree obtained and field of study match |

### Education Scoring breakdown
The Education match (0-1 score, 10% weight) is calculated as:
1. **Degree Match (up to 70%)**:
   - **70%** if the candidate holds a degree equal to or higher than the `preferred_degree` (e.g. Master's).
   - **50%** if the candidate holds a degree equal to or higher than the `min_degree` (e.g. Bachelor's).
   - **20%** for other/associate degrees.
   - **0%** if no degree is identified.
2. **Major/Field Match (up to 30%)**:
   - **30%** if any extracted major field of study matches the job's `preferred_fields` list.
   - **0%** otherwise.

If `sentence-transformers` isn't installed, the semantic weight is
automatically redistributed to TF-IDF so scores stay comparable and the
pipeline still runs end to end.

---

## Screenshots

> Add real screenshots here before submitting. Suggested shots:
> 1. Ranked candidate table with shortlist highlighted
> 2. Candidate detail view with AI explanation
> 3. Candidate comparison radar chart

<!--
![Ranked candidates](docs/screenshots/ranked_table.png)
![Candidate detail](docs/screenshots/candidate_detail.png)
![Comparison view](docs/screenshots/comparison_view.png)
-->

---

## Prep checklist before you submit

- [ ] Replace `[Your Name]` and the GitHub link at the top of this README
- [ ] Add 2-3 real dashboard screenshots to `docs/screenshots/` and uncomment the image links above
- [ ] Set `ANTHROPIC_API_KEY` and re-run once to capture a real (non-template) LLM explanation in a screenshot
- [ ] Skim `docs/EVALUATION_NOTES.md` before the walkthrough
- [ ] Follow `docs/COMMIT_SEQUENCE.md` for a clean, readable commit history

---

## License

MIT — feel free to adapt for your own screening projects.
