# Resume Matcher AI

An AI-powered resume matching system designed to connect
candidate profiles with relevant job opportunities.

## Project Overview

Resume Matcher AI generates synthetic candidate profiles,
job postings, and application outcomes for developing and
testing an intelligent resume-matching pipeline.

## Project Structure

```text
resume-matcher-ai/
├── src/
│   └── matcher/
│       ├── __init__.py
│       ├── data_gen.py          # seeded synthetic data generator
│       ├── taxonomy/
│       │   ├── __init__.py
│       │   ├── models.py        # Pydantic models: Taxonomy, SkillEntry, ExtractionResult
│       │   └── normalizer.py    # extract_skills(): messy text -> canonical skills
│       ├── ranking/             # planned (Week 3), empty placeholder
│       ├── safety/              # planned (Week 4), empty placeholder
│       └── api/                 # planned (Week 3), empty placeholder
├── tests/
│   ├── test_data_gen.py
│   └── test_normalizer.py
├── data/
│   ├── taxonomy.json            # canonical skills and their aliases
│   └── synthetic/               # generated JSONL files
├── sql/
│   └── skill_supply_demand.sql
├── pyproject.toml               # pytest configuration
├── requirements.txt             # pinned dependencies
├── .env.example                 # placeholder config only
├── .gitattributes               # keeps JSONL line endings as LF
├── .gitignore
└── README.md
```

## Requirements

- Python 3.12 or newer (developed on 3.14)
- pip
- Git

## Setup Instructions

### Step 1: Clone the repository

```bash
git clone https://github.com/aygul-salahli/resume-matcher-ai.git
cd resume-matcher-ai
```

### Step 2: Create and activate a virtual environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
source .venv/bin/activate
```

### Step 3: Install dependencies

```bash
python -m pip install -r requirements.txt
```

## Generate Synthetic Data

```bash
python -m src.matcher.data_gen
```

Expected output counts:

| Dataset | Records |
|---|---:|
| Candidates | 300 |
| Jobs | 60 |
| Applications | 1,200 |

Output files (written to `data/synthetic/`):

- `candidates.jsonl`: `candidate_id, city, years_exp, raw_skills, resume_text`
- `jobs.jsonl`: `job_id, title, required_skills, preferred_skills, created_at`
- `applications.jsonl`: `candidate_id, job_id, applied_at, shortlisted`

## Data Design

- Each profile is built from clean skill names first. The saved
  `raw_skills` / `resume_text` are then made messy on purpose:
  mixed casing (`python`, `PYTHON`), stray whitespace (`"Python "`),
  and aliases (`Node.js` / `NodeJS`, `Postgres`, `sklearn`, `K8s`).
- About 15% of candidates are sparse fresh-graduate profiles
  (0 to 1 years of experience, 0 to 3 skills).
- Jobs are created in the first part of the six-month window and
  nobody applies before a job exists.
- `shortlisted` is probabilistic and depends on the overlap between
  a candidate's clean skills and the job's required/preferred skills.
  About 36% of applications are shortlisted.

## Reproducibility

The generator uses a local `random.Random(42)` and a fixed UTC
reference date (no `datetime.now()`), writes JSON with
`sort_keys=True`, UTF-8 and LF line endings. Repeated runs with the
same seed produce identical objects and byte-identical files.

SHA-256 of the committed files (for comparison, PowerShell:
`Get-FileHash data\synthetic\*.jsonl -Algorithm SHA256`):

```text
c0b5615a053ade2c9f819bb9975d0c546ae4a7160ae89732f170333e0ce63a16  applications.jsonl
4529d1dfbeb7e90f762128175ca59e56c65934b2026d65f5a846ca4d9c07bb3f  candidates.jsonl
2adf15c56b1e438b596476e0fccfc33972f31c440ce904b25ca6369ae9779b56  jobs.jsonl
```

## Skill Normalizer

`extract_skills(text)` turns messy resume or job text into canonical skills,
using the alias dictionary in `data/taxonomy.json`.

```python
from src.matcher.taxonomy.normalizer import extract_skills

extract_skills("NodeJS, Vue 3, C++, sklearn")
# {'canonical_skills': ['cpp', 'nodejs', 'scikit-learn', 'vue'],
#  'matched_aliases': ['NodeJS', 'Vue 3', 'C++', 'sklearn']}
```

- `canonical_skills`: unique and sorted. `matched_aliases`: the raw spellings
  found, unique, in order of first appearance.
- The taxonomy lives in JSON (79 skills, 145 aliases across language, ml,
  data, database, backend, frontend and devops) and is validated by Pydantic
  models on load (no alias may belong to two skills).
- Boundaries use explicit look-arounds instead of `\b`, so `C++`, `C#`,
  `.NET` and `Node.js` match, while "Go" is not found in "Google" and "R" is
  not found in "React". A sentence-ending dot is allowed (`I know C++.`).
- Short ambiguous tokens (`Go`, `R`, `C`, `AI`, `Swift`, `Spark`, `Excel`)
  are case-sensitive, and `R&D` is not `R`. `golang` matches in any case.
- Longest alias wins (`c++` over `c`, `javascript` over `java`).

Known limitations: a sentence that starts with a capitalised "Go" ("Go to
market...") or a hyphenated phrase like "Go-to-market" still matches Go, and a
skill written only in lower case ("python, go, rust") finds `go` only as
`golang`. Both are accepted trade-offs of the case-sensitive rule.

## Run Tests

```bash
pytest -v
```

Tests write to a temporary directory, so they never modify
`data/synthetic/`.

## Current Features

- Deterministic synthetic dataset generation
- Intentionally messy skill data with aliases and sparse profiles
- JSONL data export
- Automated tests (reproducibility, integrity, date logic, messiness)
- Boundary-safe skill normalizer with a JSON alias taxonomy

## Future Development

- Hybrid candidate ranking
- Fairness and safety checks
- FastAPI integration

## License

To be determined.
