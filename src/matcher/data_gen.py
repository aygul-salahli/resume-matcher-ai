
"""Generate reproducible synthetic datasets for Resume Matcher AI."""

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ============================================================
# CONFIGURATION
# ============================================================

SEED = 42
REFERENCE_DATE = datetime(
    2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc
)

OUTPUT_DIR = Path("data/synthetic")

NUM_CANDIDATES = 300
NUM_JOBS = 60
NUM_APPLICATIONS = 1200

CITIES = [
    "Baku",
    "London",
    "Berlin",
    "New York",
    "Toronto",
    "Warsaw",
    "Amsterdam",
    "Paris",
    "Prague",
    "Stockholm",
]

SKILLS = [
    "Python",
    "python ",
    "Java",
    "JavaScript",
    "Node.js",
    "NodeJS",
    "SQL",
    "PostgreSQL",
    "Machine Learning",
    "Deep Learning",
    "TensorFlow",
    "PyTorch",
    "Docker",
    "Git",
    "React",
    "FastAPI",
    "AWS",
    "Linux",
    "Pandas",
    "NumPy",
    "Scikit-learn",
    "HTML",
    "CSS",
    "MongoDB",
    "Kubernetes",
]

JOB_TITLES = [
    "Python Developer",
    "Machine Learning Engineer",
    "Data Analyst",
    "Backend Developer",
    "AI Engineer",
    "Software Engineer",
    "Data Scientist",
    "Full Stack Developer",
    "MLOps Engineer",
    "Frontend Developer",
]

# ============================================================
# DATE GENERATION
# ============================================================

def random_date(rng):
    """Generate a deterministic UTC timestamp within six months."""

    end_timestamp = int(REFERENCE_DATE.timestamp())

    start_timestamp = int(
        (REFERENCE_DATE - timedelta(days=180)).timestamp()
    )

    timestamp = rng.randint(
        start_timestamp,
        end_timestamp,
    )

    return datetime.fromtimestamp(
        timestamp,
        tz=timezone.utc,
    ).isoformat()

# ============================================================
# CANDIDATE GENERATION
# ============================================================

def generate_candidates(rng):
    """Generate 300 synthetic candidate profiles."""

    candidates = []

    for i in range(1, NUM_CANDIDATES + 1):

        years_exp = rng.randint(0, 15)

        skill_count = rng.randint(2, 8)

        raw_skills = rng.sample(
            SKILLS,
            skill_count,
        )

        resume_text = (
            f"Professional candidate with {years_exp} "
            f"years of experience. "
            f"Technical skills include: "
            f"{', '.join(raw_skills)}."
        )

        candidate = {
            "candidate_id": f"C{i:04d}",
            "city": rng.choice(CITIES),
            "years_exp": years_exp,
            "raw_skills": raw_skills,
            "resume_text": resume_text,
        }

        candidates.append(candidate)

    return candidates

# ============================================================
# JOB GENERATION
# ============================================================

def generate_jobs(rng):
    """Generate 60 synthetic job postings."""

    jobs = []

    for i in range(1, NUM_JOBS + 1):

        required_count = rng.randint(2, 4)
        preferred_count = rng.randint(1, 3)

        required_skills = rng.sample(
            SKILLS,
            required_count,
        )

        remaining_skills = [
            skill
            for skill in SKILLS
            if skill not in required_skills
        ]

        preferred_skills = rng.sample(
            remaining_skills,
            preferred_count,
        )

        job = {
            "job_id": f"J{i:03d}",
            "title": rng.choice(JOB_TITLES),
            "required_skills": required_skills,
            "preferred_skills": preferred_skills,
            "created_at": random_date(rng),
        }

        jobs.append(job)

    return jobs

# ============================================================
# APPLICATION GENERATION
# ============================================================

def generate_applications(rng, candidates, jobs):
    """Generate 1,200 unique candidate-job application outcomes."""

    all_pairs = [
        (candidate, job)
        for candidate in candidates
        for job in jobs
    ]

    selected_pairs = rng.sample(
        all_pairs,
        NUM_APPLICATIONS,
    )

    applications = []

    for candidate, job in selected_pairs:

        candidate_skills = {
            skill.strip().lower()
            for skill in candidate["raw_skills"]
        }

        required_skills = {
            skill.strip().lower()
            for skill in job["required_skills"]
        }

        preferred_skills = {
            skill.strip().lower()
            for skill in job["preferred_skills"]
        }

        required_matches = len(
            candidate_skills & required_skills
        )

        preferred_matches = len(
            candidate_skills & preferred_skills
        )

        # Simple synthetic matching score
        score = (
            required_matches * 2
            + preferred_matches
        )

        # Shortlisting probability
        probability = min(
            0.90,
            0.15 + score * 0.12,
        )

        shortlisted = int(
            rng.random() < probability
        )

        application = {
            "candidate_id": candidate["candidate_id"],
            "job_id": job["job_id"],
            "applied_at": random_date(rng),
            "shortlisted": shortlisted,
        }

        applications.append(application)

    return applications

# ============================================================
# JSONL EXPORT
# ============================================================

def save_jsonl(filename, records):
    """Save records as deterministic JSON Lines."""

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = OUTPUT_DIR / filename

    with output_path.open(
        "w",
        encoding="utf-8",
        newline="\n",
    ) as file:

        for record in records:

            json_line = json.dumps(
                record,
                ensure_ascii=False,
                sort_keys=True,
            )

            file.write(json_line + "\n")

    return output_path

# ============================================================
# MAIN DATASET GENERATOR
# ============================================================

def generate_dataset(seed=SEED):
    """Generate all datasets using a fixed random seed."""

    rng = random.Random(seed)

    candidates = generate_candidates(rng)

    jobs = generate_jobs(rng)

    applications = generate_applications(
        rng,
        candidates,
        jobs,
    )

    save_jsonl(
        "candidates.jsonl",
        candidates,
    )

    save_jsonl(
        "jobs.jsonl",
        jobs,
    )

    save_jsonl(
        "applications.jsonl",
        applications,
    )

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
