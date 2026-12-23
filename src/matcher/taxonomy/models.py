"""Typed data models for the skill taxonomy and extraction results.

The taxonomy itself lives in ``data/taxonomy.json`` so it can be edited
without touching code. These models validate that file when it is loaded.
"""

import re

from pydantic import BaseModel, Field, field_validator, model_validator

_CANONICAL_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class SkillEntry(BaseModel):
    """One canonical skill and every spelling that maps to it.

    ``aliases`` are matched case-insensitively and must be lower-case.
    ``case_sensitive_aliases`` are matched exactly as written. They are for
    short or ambiguous tokens ("Go", "R", "C", "AI") that are also ordinary
    English words or letters when written in lower case.
    """

    category: str
    aliases: list[str] = Field(default_factory=list)
    case_sensitive_aliases: list[str] = Field(default_factory=list)

    @field_validator("aliases", "case_sensitive_aliases")
    @classmethod
    def _aliases_are_clean(cls, values: list[str]) -> list[str]:
        for alias in values:
            if not alias or alias != alias.strip():
                raise ValueError(f"alias {alias!r} is empty or has stray whitespace")
            if "  " in alias:
                raise ValueError(f"alias {alias!r} has repeated spaces")
        return values

    @field_validator("aliases")
    @classmethod
    def _case_insensitive_aliases_are_lowercase(cls, values: list[str]) -> list[str]:
        for alias in values:
            if alias != alias.lower():
                raise ValueError(
                    f"case-insensitive alias {alias!r} must be lower-case"
                )
        return values

    @model_validator(mode="after")
    def _has_at_least_one_alias(self) -> "SkillEntry":
        if not (self.aliases or self.case_sensitive_aliases):
            raise ValueError("a skill needs at least one alias")
        return self


class Taxonomy(BaseModel):
    """The whole alias dictionary: canonical id -> SkillEntry."""

    version: str
    skills: dict[str, SkillEntry]

    @field_validator("skills")
    @classmethod
    def _canonical_ids_are_slugs(
        cls, skills: dict[str, SkillEntry]
    ) -> dict[str, SkillEntry]:
        for canonical in skills:
            if not _CANONICAL_ID.match(canonical):
                raise ValueError(f"canonical id {canonical!r} is not a lower-case slug")
        return skills

    @model_validator(mode="after")
    def _no_alias_belongs_to_two_skills(self) -> "Taxonomy":
        owner: dict[str, str] = {}
        for canonical, entry in self.skills.items():
            for alias in entry.aliases + entry.case_sensitive_aliases:
                key = alias.lower()
                if key in owner and owner[key] != canonical:
                    raise ValueError(
                        f"alias {alias!r} maps to both {owner[key]!r} and {canonical!r}"
                    )
                if key in owner:
                    raise ValueError(f"alias {alias!r} is listed twice in {canonical!r}")
                owner[key] = canonical
        return self

    @property
    def alias_count(self) -> int:
        return sum(
            len(e.aliases) + len(e.case_sensitive_aliases)
            for e in self.skills.values()
        )


class ExtractionResult(BaseModel):
    """What ``extract_skills`` finds in one piece of text."""

    canonical_skills: list[str] = Field(default_factory=list)
    matched_aliases: list[str] = Field(default_factory=list)
