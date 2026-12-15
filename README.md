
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
│       ├── data_gen.py
│       ├── taxonomy/
│       ├── ranking/
│       ├── safety/
│       └── api/
├── tests/
│   └── test_data_gen.py
├── data/
│   └── synthetic/
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Requirements

- Python 3.12 or newer
- pip
- Git

## Setup Instructions

### Step 1: Clone the repository

```bash
git clone https://github.com/aygul-salahli/resume-matcher-ai.git
cd resume-matcher-ai
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

Activate on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```bash
python -m pip install -r requirements.txt
```

## Generate Synthetic Data

Run:

```bash
python -m src.matcher.data_gen
```

The generator creates:

| Dataset | Records |
|---|---:|
| Candidates | 300 |
| Jobs | 60 |
| Applications | 1,200 |

Output files:

- `data/synthetic/candidates.jsonl`
- `data/synthetic/jobs.jsonl`
- `data/synthetic/applications.jsonl`

## Reproducibility

The generator uses a fixed random seed (`42`) and a fixed
UTC reference date.

Repeated executions with the same seed produce
byte-identical JSONL files.

## Run Tests

```bash
python -m pytest -v
```

## Current Features

- Deterministic synthetic dataset generation
- Candidate profile generation
- Job posting generation
- Application outcome generation
- JSONL data export
- Automated reproducibility tests

## Future Development

- Skill taxonomy normalization
- Hybrid candidate ranking
- Fairness and safety checks
- FastAPI integration

## License

To be determined.