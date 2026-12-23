"""Skill normalizer: turn messy resume / job text into canonical skills.

Matching rules (each one exists because of a real failure mode):

* Token boundaries are explicit look-arounds, not ``\\b``. ``\\b`` treats
  ``+``, ``#`` and ``.`` as non-word characters, so ``\\bC\\+\\+\\b`` never
  matches. A skill must not be glued to a letter, digit, ``_``, ``+`` or
  ``#`` on either side, so "Go" is not found in "Google" and "R" not in
  "React".
* A trailing dot is allowed when it ends a sentence ("I know C++.") but not
  when it continues a token ("Node.jsx").
* Longest alias wins ("c++" over "c", "javascript" over "java") and
  overlapping matches are discarded.
* Short ambiguous tokens ("Go", "R", "C", "AI") are case-sensitive and also
  refuse to touch "&" ("R&D"), so "go to the gym" is not a skill.
* Whitespace is collapsed first, so "Vue   3" and line breaks still match.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

from pydantic import ValidationError

from src.matcher.taxonomy.models import ExtractionResult, Taxonomy

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_TAXONOMY_PATH = PROJECT_ROOT / "data" / "taxonomy.json"

_BEFORE = r"(?<![A-Za-z0-9_+#.])"
_AFTER = r"(?![A-Za-z0-9_+#]|\.[A-Za-z0-9])"
_BEFORE_AMBIGUOUS = r"(?<![A-Za-z0-9_+#.&])"
_AFTER_AMBIGUOUS = r"(?![A-Za-z0-9_+#&]|\.[A-Za-z0-9])"

_WHITESPACE = re.compile(r"\s+")


def load_taxonomy(path: Path = DEFAULT_TAXONOMY_PATH) -> Taxonomy:
    """Read and validate the taxonomy JSON file."""

    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return Taxonomy.model_validate(raw)
    except (OSError, json.JSONDecodeError, ValidationError) as error:
        raise ValueError(f"Invalid taxonomy file {path}: {error}") from error


def _compile(
    aliases: list[str], before: str, after: str, ignore_case: bool
) -> re.Pattern[str] | None:
    """One regex for many aliases, longest alias first."""

    if not aliases:
        return None
    ordered = sorted(set(aliases), key=lambda alias: (-len(alias), alias))
    body = "|".join(re.escape(alias) for alias in ordered)
    flags = re.ASCII | (re.IGNORECASE if ignore_case else 0)
    return re.compile(f"{before}(?:{body}){after}", flags)


class SkillNormalizer:
    """Compiled matcher built once from a Taxonomy."""

    def __init__(self, taxonomy: Taxonomy) -> None:
        self._insensitive_map: dict[str, str] = {}
        self._sensitive_map: dict[str, str] = {}

        for canonical, entry in taxonomy.skills.items():
            for alias in entry.aliases:
                self._insensitive_map[alias.lower()] = canonical
            for alias in entry.case_sensitive_aliases:
                self._sensitive_map[alias] = canonical

        self._insensitive = _compile(
            list(self._insensitive_map), _BEFORE, _AFTER, ignore_case=True
        )
        self._sensitive = _compile(
            list(self._sensitive_map),
            _BEFORE_AMBIGUOUS,
            _AFTER_AMBIGUOUS,
            ignore_case=False,
        )

    def extract(self, text: str) -> ExtractionResult:
        """Find canonical skills in ``text``."""

        if not isinstance(text, str):
            raise TypeError(f"text must be str, got {type(text).__name__}")

        cleaned = _WHITESPACE.sub(" ", text).strip()
        if not cleaned:
            return ExtractionResult()

        found: list[tuple[int, int, str, str]] = []
        if self._insensitive:
            for match in self._insensitive.finditer(cleaned):
                canonical = self._insensitive_map[match.group(0).lower()]
                found.append((match.start(), match.end(), canonical, match.group(0)))
        if self._sensitive:
            for match in self._sensitive.finditer(cleaned):
                canonical = self._sensitive_map[match.group(0)]
                found.append((match.start(), match.end(), canonical, match.group(0)))

        # Left to right; at the same start the longer match wins;
        # anything overlapping an accepted match is dropped.
        found.sort(key=lambda item: (item[0], -(item[1] - item[0])))
        skills: set[str] = set()
        aliases: list[str] = []
        last_end = 0
        for start, end, canonical, raw in found:
            if start < last_end:
                continue
            last_end = end
            skills.add(canonical)
            if raw not in aliases:
                aliases.append(raw)

        return ExtractionResult(
            canonical_skills=sorted(skills), matched_aliases=aliases
        )


@lru_cache(maxsize=1)
def get_default_normalizer() -> SkillNormalizer:
    """Load ``data/taxonomy.json`` once and reuse the compiled regexes."""

    return SkillNormalizer(load_taxonomy())


def extract_skills(
    text: str, normalizer: SkillNormalizer | None = None
) -> dict[str, list[str]]:
    """Return ``{"canonical_skills": [...], "matched_aliases": [...]}``.

    ``canonical_skills`` is unique and sorted. ``matched_aliases`` holds the
    raw spellings found in the text, unique, in order of first appearance.
    """

    active = normalizer if normalizer is not None else get_default_normalizer()
    return active.extract(text).model_dump()
