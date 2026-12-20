from datetime import datetime, timedelta

import pytest

from src.matcher.data_gen import (
    REFERENCE_DATE,
    WINDOW_DAYS,
    canonical_skill,
    generate_dataset,
)

FILES = ["candidates.jsonl", "jobs.jsonl", "applications.jsonl"]


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    """One generated dataset (in a temp dir) shared by the tests below."""
    out = tmp_path_factory.mktemp("synthetic")
    return generate_dataset(seed=42, output_dir=out)


def test_dataset_counts(dataset):
    candidates, jobs, applications = dataset

    assert len(candidates) == 300
    assert len(jobs) == 60
    assert len(applications) == 1200


def test_dataset_reproducibility(tmp_path):
    """Two runs with seed=42: same objects AND byte-identical files."""
    run1_dir, run2_dir = tmp_path / "run1", tmp_path / "run2"

    run1 = generate_dataset(seed=42, output_dir=run1_dir)
    run2 = generate_dataset(seed=42, output_dir=run2_dir)

    assert run1 == run2
    for name in FILES:
        assert (run1_dir / name).read_bytes() == (run2_dir / name).read_bytes()


def test_different_seed_changes_data(tmp_path, dataset):
    other = generate_dataset(seed=7, output_dir=tmp_path)

    assert other != dataset


def test_application_pairs_are_unique(dataset):
    _, _, applications = dataset
    pairs = [(a["candidate_id"], a["job_id"]) for a in applications]

    assert len(pairs) == len(set(pairs))


def test_shortlisted_values_are_binary(dataset):
    _, _, applications = dataset

    assert all(a["shortlisted"] in (0, 1) for a in applications)


def test_applications_reference_existing_ids(dataset):
    candidates, jobs, applications = dataset
    candidate_ids = {c["candidate_id"] for c in candidates}
    job_ids = {j["job_id"] for j in jobs}

    for app in applications:
        assert app["candidate_id"] in candidate_ids
        assert app["job_id"] in job_ids


def test_nobody_applies_before_job_exists(dataset):
    _, jobs, applications = dataset
    created = {j["job_id"]: datetime.fromisoformat(j["created_at"]) for j in jobs}

    for app in applications:
        assert datetime.fromisoformat(app["applied_at"]) >= created[app["job_id"]]


def test_all_dates_inside_six_month_window(dataset):
    _, jobs, applications = dataset
    start = REFERENCE_DATE - timedelta(days=WINDOW_DAYS)
    stamps = [j["created_at"] for j in jobs] + [a["applied_at"] for a in applications]

    for stamp in stamps:
        assert start <= datetime.fromisoformat(stamp) <= REFERENCE_DATE


def test_skill_data_is_messy_on_purpose(dataset):
    candidates, _, _ = dataset
    raw = [skill for c in candidates for skill in c["raw_skills"]]

    assert any(s != s.strip() for s in raw)                    # stray whitespace
    assert any(s.islower() for s in raw)                       # lower-case
    assert any(s.isupper() for s in raw)                       # UPPER-case
    assert "Node.js" in raw and "NodeJS" in raw                # alias pair


def test_every_raw_skill_maps_back_to_a_clean_skill(dataset):
    candidates, _, _ = dataset

    for c in candidates:
        mapped = [canonical_skill(s) for s in c["raw_skills"]]
        assert None not in mapped
        assert len(mapped) == len(set(mapped))   # no duplicate skills per person


def test_sparse_fresh_grad_profiles_exist(dataset):
    candidates, _, _ = dataset
    sparse = [c for c in candidates if c["years_exp"] <= 1 and len(c["raw_skills"]) <= 3]

    assert len(sparse) >= 10


def test_resume_text_is_not_one_single_template(dataset):
    candidates, _, _ = dataset
    openings = {c["resume_text"][:12] for c in candidates}

    assert len(openings) >= 4


def test_shortlisting_depends_on_skill_overlap(dataset):
    candidates, jobs, applications = dataset
    skills = {c["candidate_id"]: {canonical_skill(s) for s in c["raw_skills"]} for c in candidates}
    required = {j["job_id"]: set(j["required_skills"]) for j in jobs}

    low, high = [], []
    for app in applications:
        overlap = len(skills[app["candidate_id"]] & required[app["job_id"]])
        (high if overlap >= 2 else low).append(app["shortlisted"])

    assert len(high) > 20
    assert sum(high) / len(high) > sum(low) / len(low) + 0.2
