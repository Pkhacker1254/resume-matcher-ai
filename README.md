# resume-matcher-ai

Matches resumes to job postings. Week 1 sets up the repository and a seeded
synthetic dataset. It runs on a normal laptop CPU and needs no API keys.

## Setup

You need Python 3.11 or newer. Run everything from the repo root.

**1. Create and activate a virtual environment**

```bash
python -m venv .venv
source .venv/bin/activate      # Mac / Linux
.venv\Scripts\activate         # Windows
```

**2. Install the pinned packages**

```bash
pip install -r requirements.txt
```

**3. Generate the data and run the tests**

```bash
python src/matcher/data_gen.py
python -m pytest
```

After step 3, `git status` should show no changes: the files you just generated
are byte-identical to the ones in the repo.

## Dataset

Written to `data/synthetic/`, one JSON object per line. Default seed: 42.

| File | Rows | Fields |
|---|---|---|
| `candidates.jsonl` | 300 | `candidate_id`, `city`, `years_exp`, `raw_skills`, `resume_text` |
| `jobs.jsonl` | 60 | `job_id`, `title`, `required_skills`, `preferred_skills`, `created_at` |
| `outcomes.jsonl` | 1,200 | `candidate_id`, `job_id`, `applied_at`, `shortlisted` |

- Applications run from January to June 2026, and never come before the job was posted.
- Candidate skills are messy on purpose: mixed casing, stray spaces, aliases
  (`Node.js` / `NodeJS`), duplicates, and fresh graduates with few or no skills.
- Job skills use clean names, so they are the target for the Week 2 normalizer.
- `shortlisted` depends on skill match and experience, plus randomness.
  City is not used.

The data is invented. Good scores on it do not show how a model would do on
real hiring decisions.

## Layout

```
src/matcher/data_gen.py   synthetic data generator
src/matcher/taxonomy/     skill normalizer (Week 2)
src/matcher/ranking/      hybrid matcher (Week 3)
src/matcher/api/          FastAPI routes (Week 3)
src/matcher/safety/       fairness and prompt guardrails (Week 4)
tests/                    pytest tests
data/synthetic/           generated JSONL files
```
