"""Seeded synthetic data generator: candidates, jobs and application outcomes.

Run from the repo root:

    python src/matcher/data_gen.py

The same seed always writes byte-identical JSONL files. To keep that true:
  * all randomness comes from one local ``random.Random(seed)``;
  * dates start from a fixed constant, never from the current time;
  * we never loop over a ``set`` (its order can change between runs);
  * files are written as UTF-8 with "\\n" line endings on every OS.

All people and jobs are made up. No names, gender, age or other personal
details are generated, and ``city`` is never used to decide ``shortlisted``.
"""

import argparse
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

DEFAULT_SEED = 42
N_CANDIDATES = 300
N_JOBS = 60
N_OUTCOMES = 1200

# Six-month window: 1 Jan 2026 up to (not including) 1 Jul 2026.
START = datetime(2026, 1, 1)
END = datetime(2026, 7, 1)

DEFAULT_OUT_DIR = Path(__file__).resolve().parents[2] / "data" / "synthetic"

CITIES = [
    "Lahore", "Karachi", "Islamabad", "Rawalpindi",
    "Faisalabad", "Multan", "Peshawar", "Remote",
]

# Clean skill name -> other ways people write it on a resume.
# Week 2's skill normalizer has to map these back to the clean name.
SKILL_ALIASES = {
    "Python": ["Python3", "Python 3"],
    "JavaScript": ["JS", "Java Script"],
    "TypeScript": ["TS", "Type Script"],
    "Node.js": ["NodeJS", "Node JS", "Node"],
    "React": ["ReactJS", "React.js"],
    "HTML": ["HTML5"],
    "CSS": ["CSS3"],
    "FastAPI": ["Fast API"],
    "Django": ["Django Framework"],
    "PostgreSQL": ["Postgres", "Postgre SQL"],
    "SQL": ["Structured Query Language"],
    "MongoDB": ["Mongo", "Mongo DB"],
    "Docker": ["Docker Containers"],
    "Kubernetes": ["K8s"],
    "AWS": ["Amazon Web Services"],
    "Linux": ["GNU/Linux"],
    "CI/CD": ["CICD", "CI-CD"],
    "Terraform": ["Terraform IaC"],
    "Git": ["GitHub", "Git/GitHub"],
    "Machine Learning": ["ML", "Machine-Learning"],
    "scikit-learn": ["sklearn", "Scikit Learn"],
    "PyTorch": ["Torch", "Py Torch"],
    "NLP": ["Natural Language Processing"],
    "Pandas": ["pandas library"],
    "Excel": ["MS Excel", "Microsoft Excel"],
    "Power BI": ["PowerBI"],
    "Tableau": ["Tableau Desktop"],
    "Statistics": ["Stats"],
}

# Job family -> (job title, skills used in that family).
TRACKS = {
    "backend": ("Backend Engineer", [
        "Python", "Node.js", "FastAPI", "Django", "PostgreSQL",
        "SQL", "MongoDB", "Docker", "Git"]),
    "frontend": ("Frontend Developer", [
        "JavaScript", "TypeScript", "React", "HTML", "CSS", "Node.js", "Git"]),
    "ml": ("Machine Learning Engineer", [
        "Python", "Machine Learning", "scikit-learn", "PyTorch", "NLP",
        "Pandas", "SQL", "Docker", "Git"]),
    "data": ("Data Analyst", [
        "SQL", "Excel", "Power BI", "Tableau", "Python", "Pandas",
        "Statistics"]),
    "devops": ("DevOps Engineer", [
        "Docker", "Kubernetes", "AWS", "Linux", "CI/CD", "Terraform",
        "Python", "Git"]),
}

# Title prefix -> years of experience the employer hopes for.
LEVELS = {"Junior": 0, "": 2, "Senior": 5}


def _iso(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _random_time(rng, start, end):
    """Random whole second in [start, end)."""
    return start + timedelta(seconds=rng.randrange(int((end - start).total_seconds())))


def _messy(rng, skill):
    """Write a clean skill the way a real applicant might type it."""
    text = skill
    if rng.random() < 0.35:
        text = rng.choice(SKILL_ALIASES[skill])
    roll = rng.random()
    if roll < 0.20:
        text = text.lower()
    elif roll < 0.30:
        text = text.upper()
    roll = rng.random()
    if roll < 0.10:
        text = text + " "
    elif roll < 0.15:
        text = " " + text
    return text


def _resume_text(rng, title, years, raw_skills):
    skills = ", ".join(s.strip() for s in raw_skills)
    if years == 0:
        if not raw_skills:
            return "Fresh graduate looking for a first role. Quick learner."
        return rng.choice([
            f"Fresh graduate seeking a {title} role. Coursework in {skills}.",
            f"Recent graduate. Final year project used {skills}.",
            f"Entry level candidate. Skills: {skills}",
        ])
    unit = "year" if years == 1 else "years"
    return rng.choice([
        f"{title} with {years} {unit} of experience. Worked with {skills}.",
        f"{years} {unit} as a {title}. Key skills: {skills}. Comfortable in small teams.",
        f"Experienced {title} ({years} {unit}). Built and maintained projects using {skills}.",
    ])


def _make_candidates(rng):
    """Return public rows plus hidden facts used only to label outcomes."""
    rows, hidden = [], []
    for i in range(1, N_CANDIDATES + 1):
        track = rng.choice(list(TRACKS))
        title, pool = TRACKS[track]
        is_fresh = rng.random() < 0.25

        if is_fresh:
            years = 0
            skills = rng.sample(pool, rng.randint(0, 3))  # sparse, maybe empty
        else:
            years = rng.randint(1, 12)
            skills = rng.sample(pool, rng.randint(3, len(pool)))
            others = [s for s in SKILL_ALIASES if s not in pool]
            skills += rng.sample(others, rng.randint(0, 2))

        raw = [_messy(rng, s) for s in skills]
        if raw and rng.random() < 0.10:
            raw.append(_messy(rng, skills[0]))  # same skill listed twice

        rows.append({
            "candidate_id": f"C{i:04d}",
            "city": rng.choice(CITIES),
            "years_exp": years,
            "raw_skills": raw,
            "resume_text": _resume_text(rng, title, years, raw),
        })
        hidden.append({"track": track, "skills": skills})
    return rows, hidden


def _make_jobs(rng):
    rows, hidden = [], []
    tracks = list(TRACKS)
    for i in range(1, N_JOBS + 1):
        track = tracks[(i - 1) % len(tracks)]  # 12 jobs per family
        title, pool = TRACKS[track]
        level = rng.choice(list(LEVELS))
        n_required = rng.randint(2, 4)
        n_preferred = rng.randint(1, 3)
        picked = rng.sample(pool, n_required + n_preferred)
        # Leave at least a week before the window closes for applications.
        created = _random_time(rng, START, END - timedelta(days=7))
        rows.append({
            "job_id": f"J{i:03d}",
            "title": f"{level} {title}".strip(),
            "required_skills": picked[:n_required],
            "preferred_skills": picked[n_required:],
            "created_at": _iso(created),
        })
        hidden.append({"track": track, "created": created, "min_years": LEVELS[level]})
    return rows, hidden


def _shortlist_probability(job, job_info, candidate, skills):
    """Better skill and experience fit -> higher chance, but never certain."""
    required = job["required_skills"]
    preferred = job["preferred_skills"]
    required_fit = sum(s in skills for s in required) / len(required)
    preferred_fit = sum(s in skills for s in preferred) / len(preferred)
    enough_years = candidate["years_exp"] >= job_info["min_years"]
    return 0.03 + 0.50 * required_fit + 0.17 * preferred_fit + 0.15 * enough_years


def _make_outcomes(rng, candidates, cand_hidden, jobs, job_hidden):
    by_track = {
        t: [i for i, h in enumerate(cand_hidden) if h["track"] == t] for t in TRACKS
    }
    seen = set()  # only for "already applied?" checks, never looped over
    rows = []
    while len(rows) < N_OUTCOMES:
        j = rng.randrange(N_JOBS)
        info = job_hidden[j]
        # Most people apply inside their own field; some apply anywhere.
        if rng.random() < 0.75:
            c = rng.choice(by_track[info["track"]])
        else:
            c = rng.randrange(N_CANDIDATES)
        if (c, j) in seen:
            continue
        seen.add((c, j))

        closes = min(info["created"] + timedelta(days=45), END)
        chance = _shortlist_probability(
            jobs[j], info, candidates[c], cand_hidden[c]["skills"])
        rows.append({
            "candidate_id": candidates[c]["candidate_id"],
            "job_id": jobs[j]["job_id"],
            "applied_at": _iso(_random_time(rng, info["created"], closes)),
            "shortlisted": int(rng.random() < chance),
        })
    # Oldest first, which makes a time-based train/test split easy later.
    rows.sort(key=lambda r: (r["applied_at"], r["candidate_id"], r["job_id"]))
    return rows


def generate(seed=DEFAULT_SEED):
    """Build the full dataset in memory."""
    rng = random.Random(seed)
    candidates, cand_hidden = _make_candidates(rng)
    jobs, job_hidden = _make_jobs(rng)
    outcomes = _make_outcomes(rng, candidates, cand_hidden, jobs, job_hidden)
    return {"candidates": candidates, "jobs": jobs, "outcomes": outcomes}


def write_dataset(out_dir=DEFAULT_OUT_DIR, seed=DEFAULT_SEED):
    """Write one JSONL file per table and return the paths."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, rows in generate(seed).items():
        path = out_dir / f"{name}.jsonl"
        with path.open("w", encoding="utf-8", newline="\n") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        paths.append(path)
    return paths


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic dataset.")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_DIR)
    args = parser.parse_args()
    for path in write_dataset(args.out, args.seed):
        with path.open(encoding="utf-8") as f:
            print(f"{path}: {sum(1 for _ in f)} rows")


if __name__ == "__main__":
    main()
