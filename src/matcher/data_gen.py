"""Generate reproducible synthetic datasets for Resume Matcher AI.

Design: every profile is first built from CLEAN (canonical) skills, which
are the ground truth. The raw text that is saved is then made messy on
purpose (casing, whitespace, aliases) so that later modules (taxonomy,
ranking) have realistic noise to clean up.
"""

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ============================================================
# CONFIGURATION
# ============================================================

SEED = 42
REFERENCE_DATE = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)
WINDOW_DAYS = 180  # "six months" of timestamps

# Anchored to the project root, so output does not depend on the
# directory the script is started from.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "data" / "synthetic"

NUM_CANDIDATES = 300
NUM_JOBS = 60
NUM_APPLICATIONS = 1200

FRESH_GRAD_RATE = 0.15  # share of sparse, entry-level profiles

CITIES = [
    "Baku", "London", "Berlin", "New York", "Toronto",
    "Warsaw", "Amsterdam", "Paris", "Prague", "Stockholm",
]

# Clean, canonical skill names (ground truth). No noise in here.
SKILLS = [
    "Python", "Java", "JavaScript", "Node.js", "SQL", "PostgreSQL",
    "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch",
    "Docker", "Git", "React", "FastAPI", "AWS", "Linux", "Pandas",
    "NumPy", "Scikit-learn", "HTML", "CSS", "MongoDB", "Kubernetes",
]

# Other ways people really write the same skill.
ALIASES = {
    "Node.js": ["NodeJS", "node js"],
    "JavaScript": ["JS", "Javascript"],
    "PostgreSQL": ["Postgres", "PostgresSQL"],
    "Machine Learning": ["ML"],
    "Deep Learning": ["DL"],
    "Scikit-learn": ["sklearn", "scikit learn"],
    "Kubernetes": ["K8s"],
    "TensorFlow": ["Tensorflow"],
    "AWS": ["Amazon Web Services"],
}

JOB_TITLES = [
    "Python Developer", "Machine Learning Engineer", "Data Analyst",
    "Backend Developer", "AI Engineer", "Software Engineer",
    "Data Scientist", "Full Stack Developer", "MLOps Engineer",
    "Frontend Developer",
]

RESUME_TEMPLATES = [
    "Professional candidate with {years} years of experience. "
    "Technical skills include: {skills}.",
    "{years}+ years building software. Hands-on with {skills}.",
    "Engineer, {years} yrs exp. Tools: {skills}. Open to new roles.",
    "Experienced developer ({years} years). Worked with {skills} "
    "in production projects.",
]
FRESH_GRAD_TEMPLATES = [
    "Recent graduate looking for a first role. Familiar with {skills}.",
    "Fresh graduate. Coursework projects in {skills}.",
]
FRESH_GRAD_NO_SKILLS_TEXT = "Recent graduate seeking an entry-level role."


def canonical_skill(raw):
    """Map a messy skill string back to its clean name (or None).

    Only used for checking/testing the generator. The real version of
    this belongs to the Week 2 `taxonomy` module.
    """
    key = raw.strip().lower()
    for clean in SKILLS:
        names = [clean] + ALIASES.get(clean, [])
        if key in (name.lower() for name in names):
            return clean
    return None


# ============================================================
# DATE GENERATION
# ============================================================

def random_datetime(rng, start, end):
    """Deterministic UTC datetime between start and end (inclusive)."""

    timestamp = rng.randint(int(start.timestamp()), int(end.timestamp()))

    return datetime.fromtimestamp(timestamp, tz=timezone.utc)


# ============================================================
# NOISE
# ============================================================

def make_messy(rng, clean_skill):
    """Return a realistic messy spelling of a clean skill."""

    text = clean_skill

    if clean_skill in ALIASES and rng.random() < 0.35:
        text = rng.choice(ALIASES[clean_skill])

    roll = rng.random()
    if roll < 0.15:
        text = text.lower()
    elif roll < 0.22:
        text = text.upper()
    elif roll < 0.32:
        text = text + " "          # trailing space, e.g. "Python "
    elif roll < 0.36:
        text = " " + text          # leading space

    return text


# ============================================================
# CANDIDATE GENERATION
# ============================================================

def generate_candidates(rng):
    """Generate synthetic candidates.

    Returns (candidates, clean_skills) where clean_skills maps
    candidate_id -> list of canonical skills (never saved to disk).
    """

    candidates = []
    clean_skills = {}

    for i in range(1, NUM_CANDIDATES + 1):

        candidate_id = f"C{i:04d}"
        fresh_grad = rng.random() < FRESH_GRAD_RATE

        if fresh_grad:
            years_exp = rng.randint(0, 1)
            skill_count = rng.randint(0, 3)
        else:
            years_exp = rng.randint(2, 15)
            skill_count = rng.randint(3, 8)

        canonical = rng.sample(SKILLS, skill_count)
        raw_skills = [make_messy(rng, skill) for skill in canonical]
        skills_text = ", ".join(raw_skills)

        if fresh_grad and not raw_skills:
            resume_text = FRESH_GRAD_NO_SKILLS_TEXT
        elif fresh_grad:
            template = rng.choice(FRESH_GRAD_TEMPLATES)
            resume_text = template.format(skills=skills_text)
        else:
            template = rng.choice(RESUME_TEMPLATES)
            resume_text = template.format(
                years=years_exp, skills=skills_text
            )

        candidates.append({
            "candidate_id": candidate_id,
            "city": rng.choice(CITIES),
            "years_exp": years_exp,
            "raw_skills": raw_skills,
            "resume_text": resume_text,
        })
        clean_skills[candidate_id] = canonical

    return candidates, clean_skills


# ============================================================
# JOB GENERATION
# ============================================================

def generate_jobs(rng):
    """Generate synthetic job postings (clean skill names)."""

    # Jobs appear early enough that people can still apply afterwards.
    first = REFERENCE_DATE - timedelta(days=WINDOW_DAYS)
    last = REFERENCE_DATE - timedelta(days=14)

    jobs = []

    for i in range(1, NUM_JOBS + 1):

        required_skills = rng.sample(SKILLS, rng.randint(2, 4))

        remaining_skills = [
            skill for skill in SKILLS if skill not in required_skills
        ]
        preferred_skills = rng.sample(remaining_skills, rng.randint(1, 3))

        jobs.append({
            "job_id": f"J{i:03d}",
            "title": rng.choice(JOB_TITLES),
            "required_skills": required_skills,
            "preferred_skills": preferred_skills,
            "created_at": random_datetime(rng, first, last).isoformat(),
        })

    return jobs


# ============================================================
# APPLICATION GENERATION
# ============================================================

def generate_applications(rng, candidates, jobs, clean_skills):
    """Generate unique candidate-job applications with outcomes."""

    all_pairs = [
        (candidate, job)
        for candidate in candidates
        for job in jobs
    ]

    selected_pairs = rng.sample(all_pairs, NUM_APPLICATIONS)

    applications = []

    for candidate, job in selected_pairs:

        # Score on CLEAN skills, so noise in the text cannot hide a match.
        candidate_set = set(clean_skills[candidate["candidate_id"]])

        required_matches = len(candidate_set & set(job["required_skills"]))
        preferred_matches = len(candidate_set & set(job["preferred_skills"]))

        score = required_matches * 2 + preferred_matches
        probability = min(0.90, 0.15 + score * 0.12)
        shortlisted = int(rng.random() < probability)

        # Nobody can apply before the job exists.
        created_at = datetime.fromisoformat(job["created_at"])
        applied_at = random_datetime(rng, created_at, REFERENCE_DATE)

        applications.append({
            "candidate_id": candidate["candidate_id"],
            "job_id": job["job_id"],
            "applied_at": applied_at.isoformat(),
            "shortlisted": shortlisted,
        })

    return applications


# ============================================================
# JSONL EXPORT
# ============================================================

def save_jsonl(output_dir, filename, records):
    """Save records as deterministic JSON Lines (UTF-8, LF)."""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / filename

    with output_path.open("w", encoding="utf-8", newline="\n") as file:
        for record in records:
            file.write(
                json.dumps(record, ensure_ascii=False, sort_keys=True)
                + "\n"
            )

    return output_path


# ============================================================
# MAIN DATASET GENERATOR
# ============================================================

def generate_dataset(seed=SEED, output_dir=OUTPUT_DIR):
    """Generate and save all datasets using a fixed random seed."""

    rng = random.Random(seed)

    candidates, clean_skills = generate_candidates(rng)
    jobs = generate_jobs(rng)
    applications = generate_applications(
        rng, candidates, jobs, clean_skills
    )

    save_jsonl(output_dir, "candidates.jsonl", candidates)
    save_jsonl(output_dir, "jobs.jsonl", jobs)
    save_jsonl(output_dir, "applications.jsonl", applications)

    return candidates, jobs, applications


# ============================================================
# ENTRY POINT
# ============================================================

def main():
    """Run dataset generation and display summary."""

    candidates, jobs, applications = generate_dataset()

    print("\nDataset generation completed!")
    print("--------------------------------")
    print(f"Candidates:   {len(candidates)}")
    print(f"Jobs:         {len(jobs)}")
    print(f"Applications: {len(applications)}")
    print("--------------------------------")
    print(f"Output directory: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
