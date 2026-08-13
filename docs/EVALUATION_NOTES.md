# Evaluation talking points

Notes to walk through with Rooman. Organized so you can speak to
**functionality** and **approach/design reasoning** first, since those
carry the most weight (30 + 25 of 100), then cover the rest.

---

## 1. One-line pitch (say this first)

"It's an end-to-end resume screening pipeline: parse resumes, extract
skills, score candidates against a job description using both keyword
and semantic similarity, rank them with a Top-5 shortlist, and generate
a plain-English AI recruiter explanation for each score — all wrapped in
a Streamlit dashboard with a candidate comparison view."

Then walk the pipeline diagram in the README, left to right, pointing at
the actual file for each stage (`src/parser.py` → `src/skill_extractor.py`
→ `src/scorer.py` → `src/ranker.py` → `src/explainer.py` →
`dashboard/app.py`). Having the code open while you say this is more
convincing than describing it abstractly.

---

## 2. Functionality (what to demo, in order)

1. **Run the CLI live:**
   `python -m src.ranker --resumes-dir data/sample_resumes --job-description data/job_description.json`
   — show it parsing 5 different resumes (including a marketing resume
   that should clearly score lowest) and printing a ranked table.
2. **Open `output/ranked_candidates.csv`** — show the required/preferred
   skill columns are populated per-candidate, not just a single opaque score.
3. **Launch the dashboard** (`streamlit run dashboard/app.py`) and:
   - Show the ranked table with the shortlist highlighted in green.
   - Click into one candidate and read out the AI explanation.
   - Select 2-3 candidates in the comparison view and show the radar chart.
4. If asked "does it work on a real PDF?" — have one real (or realistic
   synthetic) `.pdf` resume ready to drag in live. This is the single
   best way to prove the parser isn't just reading the sample `.txt` files.

**If something breaks live:** say what should have happened and show the
relevant test in `tests/test_pipeline.py` passing instead. A calm recovery
reads better than pretending nothing went wrong.

---

## 3. Approach / design reasoning (the "why", not just the "what")

Be ready to explain these five decisions — this is where the 25-point
"approach" bucket is actually won or lost:

- **Why both TF-IDF and semantic embeddings?**
  TF-IDF is fast, deterministic, and rewards exact terminology overlap
  with the job description. It has a blind spot: it can't tell that
  "built predictive models for churn" means the same thing as "machine
  learning experience." Sentence embeddings catch that paraphrase. Using
  both and blending them is more robust than picking one.

- **Why separate required vs. preferred skill weighting?**
  A resume with 0/6 required skills but great preferred-skill overlap
  should not outrank a resume with 5/6 required skills. Weighting required
  skills at ~35% vs. preferred at ~10% (and education at 10%) mirrors how
  a recruiter actually screens: required skills gate the candidate,
  preferred skills and education break ties.

- **Why is the LLM only explaining, not scoring?**
  The LLM is handed the *already-computed* breakdown (matched/missing
  skills, similarity numbers) and asked to summarize it in plain English —
  it isn't asked to invent its own judgment. This keeps scores
  deterministic, reproducible, and auditable, while still getting the
  benefit of natural-language explanations for a human reviewer. It also
  means the explanation can never contradict the number next to it.

- **Why does everything degrade gracefully instead of hard-failing?**
  No `sentence-transformers` installed → falls back to TF-IDF-only
  (weight redistributed automatically). No `ANTHROPIC_API_KEY` set → falls
  back to a template explanation built from the same breakdown. This was
  a deliberate reliability choice: a screening tool that crashes because
  of a missing optional API key is worse than one that quietly degrades.

- **Why alias-based skill matching instead of a giant NLP/NER model?**
  It's explainable and auditable — you can point at exactly which regex
  matched and why a skill was or wasn't credited. For a bounded domain
  (a specific job's required/preferred skill list) that's more reliable
  than a general-purpose NER model, and it's trivial to extend
  (`SKILL_ALIASES` in `skill_extractor.py`) for a new job family.

---

## 4. Known limitations (say these proactively — it reads as maturity, not weakness)

- Experience-years extraction is regex-based ("X years of experience")
  and won't catch experience implied only by date ranges — a deliberate
  choice to avoid overclaiming precision from guesswork.
- The skill taxonomy (`SKILL_ALIASES`) is hand-curated for one job family
  (ML/data roles) and would need extension for, say, a legal or sales role.
- TF-IDF and semantic similarity are computed against the whole resume
  text; a more advanced version could section-weight (e.g. weight the
  "Skills" and "Experience" sections higher than "Education").
- Semantic similarity uses a small, fast sentence-embedding model
  (`all-MiniLM-L6-v2`) for speed; a larger model would likely improve
  accuracy at the cost of latency.

## 5. If asked "what would you add next?"

Have 2-3 ready, tied to the limitations above: section-aware weighting,
a larger/fine-tuned embedding model, and a small labeled validation set
(actual hire/no-hire outcomes) to calibrate the scoring weights instead
of the current hand-picked defaults.
