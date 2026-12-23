import pytest
from pydantic import ValidationError

from src.matcher.data_gen import generate_dataset
from src.matcher.taxonomy.models import SkillEntry, Taxonomy
from src.matcher.taxonomy.normalizer import (
    extract_skills,
    get_default_normalizer,
    load_taxonomy,
)


def skills(text: str) -> list[str]:
    return extract_skills(text)["canonical_skills"]


# --- taxonomy file ---------------------------------------------------------

def test_taxonomy_has_required_size():
    taxonomy = load_taxonomy()

    assert len(taxonomy.skills) >= 60
    assert taxonomy.alias_count >= 80


def test_taxonomy_covers_required_categories():
    categories = {entry.category for entry in load_taxonomy().skills.values()}

    assert {"ml", "data", "backend", "frontend", "devops"} <= categories


def test_every_alias_round_trips_to_exactly_its_skill():
    """Each alias, written inside a sentence, yields only its own skill."""
    taxonomy = load_taxonomy()

    for canonical, entry in taxonomy.skills.items():
        for alias in entry.aliases + entry.case_sensitive_aliases:
            assert skills(f"Experience with {alias} daily") == [canonical], alias


# --- the cases the task is about ------------------------------------------

def test_resume_and_job_spellings_normalize_to_the_same_skills():
    resume = "NodeJS, Vue 3, C++, sklearn"
    job = "Node.js, Vue.js, C++, scikit-learn"

    assert skills(resume) == skills(job) == ["cpp", "nodejs", "scikit-learn", "vue"]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("C++", "cpp"),
        ("C#", "csharp"),
        (".NET", "dotnet"),
        ("ASP.NET", "dotnet"),
        ("Node.js", "nodejs"),
        ("CI/CD pipelines", "ci-cd"),
        ("C++17", "cpp"),
    ],
)
def test_punctuation_skills_match_cleanly(text, expected):
    assert skills(text) == [expected]


@pytest.mark.parametrize(
    "text",
    [
        "I know C++.",
        "Skills: C++, C#.",
        "Built services in Go.",
        "Backend with Node.js.",
        "Fluent in (C#) and (.NET)",
    ],
)
def test_sentence_ending_punctuation_does_not_block_a_match(text):
    assert skills(text) != []


# --- false-positive traps -----------------------------------------------------

@pytest.mark.parametrize(
    "text",
    [
        "Google Sheets & good leadership",
        "Worked at Google on Gmail",
        "I like to go to the gym",
        "Please go ahead",
        "React experience",          # must not produce R
        "Maintained Airflow",        # must not produce AI
        "Worked in R&D",             # must not produce R
        "Cisco and Cloud basics",    # must not produce C
        "Pythonic style",            # not Python
        "Trust and teamwork",        # 'rust' inside a word
        "Gopher mascot",             # 'go' prefix
    ],
)
def test_short_tokens_do_not_false_match(text):
    result = skills(text)

    assert "go" not in result
    assert "r" not in result
    assert "c" not in result
    assert "artificial-intelligence" not in result
    assert "python" not in result
    assert "rust" not in result


def test_java_and_javascript_are_not_confused():
    assert skills("JavaScript") == ["javascript"]
    assert skills("Java") == ["java"]
    assert skills("Java and JavaScript") == ["java", "javascript"]


def test_c_does_not_swallow_c_plus_plus_or_c_sharp():
    assert skills("C++ and C#") == ["cpp", "csharp"]
    assert skills("C, C++") == ["c", "cpp"]


# --- case rules ---------------------------------------------------------------

@pytest.mark.parametrize(
    "text, expected",
    [("Go", ["go"]), ("GOLANG", ["go"]), ("golang", ["go"]), ("R", ["r"]), ("AI", ["artificial-intelligence"])],
)
def test_ambiguous_tokens_match_in_their_proper_case(text, expected):
    assert skills(text) == expected


@pytest.mark.parametrize("text", ["go", "GO", "r", "ai", "c"])
def test_ambiguous_tokens_do_not_match_in_the_wrong_case(text):
    assert skills(text) == []


# --- messy input, duplicates, output shape --------------------------------------

def test_duplicates_collapse_to_one_canonical_skill():
    result = extract_skills("Python, python, PYTHON and python3")

    assert result["canonical_skills"] == ["python"]
    assert result["matched_aliases"] == ["Python", "python", "PYTHON", "python3"]


def test_aliases_of_one_skill_collapse_together():
    assert skills("Node.js NodeJS node js") == ["nodejs"]


def test_canonical_skills_are_sorted_and_unique():
    result = skills("Vue, Docker, Python, Docker, AWS, Vue.js")

    assert result == sorted(set(result))
    assert result == ["aws", "docker", "python", "vue"]


def test_messy_whitespace_and_line_breaks_still_match():
    assert skills("Vue    3,\n\tScikit   Learn\r\nNode   JS") == ["nodejs", "scikit-learn", "vue"]


def test_punctuation_around_skills_is_ignored():
    assert skills("(Python), [Docker]; 'Linux' - \"Git\"/Kubernetes") == [
        "docker", "git", "kubernetes", "linux", "python",
    ]


@pytest.mark.parametrize("text", ["", "   ", "\n\t\n"])
def test_empty_or_blank_text_returns_empty_result(text):
    assert extract_skills(text) == {"canonical_skills": [], "matched_aliases": []}


@pytest.mark.parametrize("bad_input", [None, 42, ["python"], b"python"])
def test_non_string_input_raises_type_error(bad_input):
    with pytest.raises(TypeError):
        extract_skills(bad_input)


def test_text_with_no_known_skills_returns_empty_result():
    assert skills("Excellent communicator and team player") == []


def test_non_ascii_lookalikes_do_not_crash_or_match():
    assert skills("ſql and K8s") == ["kubernetes"]   # long-s must not match 'sql'
    assert skills("Привет, Python!") == ["python"]


def test_result_shape_is_plain_dict_of_string_lists():
    result = extract_skills("Python")

    assert set(result) == {"canonical_skills", "matched_aliases"}
    assert all(isinstance(v, list) for v in result.values())


def test_extraction_is_deterministic():
    text = "Docker, Python, Go, C++, NodeJS, sklearn"

    assert extract_skills(text) == extract_skills(text)


def test_default_normalizer_is_built_once():
    assert get_default_normalizer() is get_default_normalizer()


# --- taxonomy validation ---------------------------------------------------------

def test_taxonomy_rejects_an_alias_shared_by_two_skills():
    with pytest.raises(ValidationError):
        Taxonomy(
            version="t",
            skills={
                "a": SkillEntry(category="x", aliases=["same"]),
                "b": SkillEntry(category="x", aliases=["same"]),
            },
        )


def test_taxonomy_rejects_bad_aliases_and_ids():
    with pytest.raises(ValidationError):
        SkillEntry(category="x", aliases=["Upper"])        # must be lower-case
    with pytest.raises(ValidationError):
        SkillEntry(category="x", aliases=[" padded "])     # stray whitespace
    with pytest.raises(ValidationError):
        SkillEntry(category="x", aliases=[])               # no alias at all
    with pytest.raises(ValidationError):
        Taxonomy(version="t", skills={"Bad Id": SkillEntry(category="x", aliases=["x1"])})


def test_load_taxonomy_reports_a_clear_error_for_a_bad_file(tmp_path):
    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid taxonomy file"):
        load_taxonomy(broken)


# --- integration with the Week 1 synthetic data -----------------------------------

def test_normalizer_recovers_every_skill_from_synthetic_resumes(tmp_path):
    """Each generated resume lists N messy skills; we must find exactly N."""
    candidates, _, _ = generate_dataset(seed=42, output_dir=tmp_path)

    for candidate in candidates:
        found = skills(candidate["resume_text"])

        assert len(found) == len(candidate["raw_skills"]), candidate["candidate_id"]
