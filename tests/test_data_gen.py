
from src.matcher.data_gen import generate_dataset, OUTPUT_DIR


def test_dataset_counts():
    """Check that all datasets have the required sizes."""
    candidates, jobs, applications = generate_dataset(seed=42)

    assert len(candidates) == 300
    assert len(jobs) == 60
    assert len(applications) == 1200


def test_dataset_reproducibility():
    """Check that repeated runs produce identical files."""
    generate_dataset(seed=42)

    first_run = {
        filename: (OUTPUT_DIR / filename).read_bytes()
        for filename in [
            "candidates.jsonl",
            "jobs.jsonl",
            "applications.jsonl",
        ]
    }

    generate_dataset(seed=42)

    second_run = {
        filename: (OUTPUT_DIR / filename).read_bytes()
        for filename in [
            "candidates.jsonl",
            "jobs.jsonl",
            "applications.jsonl",
        ]
    }

    assert first_run == second_run


def test_application_pairs_are_unique():
    """Check that candidate-job pairs are unique."""
    _, _, applications = generate_dataset(seed=42)

    pairs = [
        (app["candidate_id"], app["job_id"])
        for app in applications
    ]

    assert len(pairs) == len(set(pairs))


def test_shortlisted_values_are_binary():
    """Check that shortlisted contains only 0 or 1."""
    _, _, applications = generate_dataset(seed=42)

    assert all(
        app["shortlisted"] in (0, 1)
        for app in applications
    )