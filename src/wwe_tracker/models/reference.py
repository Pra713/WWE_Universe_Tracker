"""Pydantic models for reference input tables (roster, shows, match types, titles)."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from wwe_tracker.models.validators import clean_optional_int, clean_optional_str, clean_required_str


class Wrestler(BaseModel):
    """Represents a wrestler entry from the roster reference table."""

    model_config = ConfigDict(populate_by_name=True, str_strip_whitespace=True)

    character: str = Field(alias="Character", min_length=1)
    gender: str = Field(alias="Gender", default="")
    team: str = Field(alias="Team", default="")
    team_type: str = Field(alias="Team Type", default="")
    priority: int | None = Field(alias="Priority", default=None)
    play_as: int | None = Field(alias="Play as", default=None)
    play_against: int | None = Field(alias="Play Against", default=None)
    familiarity: int | None = Field(alias="Familiarity", default=None)
    tier: int | None = Field(alias="Tier", default=None)
    note: str = Field(alias="Note", default="")
    variant: str = Field(alias="Variant", default="")
    source: str = Field(alias="Source", default="")

    @field_validator("character", mode="before")
    @classmethod
    def _validate_character(cls, value: Any) -> str:
        return clean_required_str(value, field_name="Character")

    @field_validator("gender", "team", "team_type", "note", "variant", "source", mode="before")
    @classmethod
    def _validate_optional_strings(cls, value: Any) -> str:
        return clean_optional_str(value)

    @field_validator("priority", "play_as", "play_against", "familiarity", "tier", mode="before")
    @classmethod
    def _validate_optional_ints(cls, value: Any) -> int | None:
        return clean_optional_int(value)


class ShowTemplate(BaseModel):
    """Represents an available WWE show name (e.g., RAW, Wrestlemania)."""

    model_config = ConfigDict(populate_by_name=True, str_strip_whitespace=True)

    name: str = Field(alias="Shows", min_length=1)

    @field_validator("name", mode="before")
    @classmethod
    def _validate_name(cls, value: Any) -> str:
        return clean_required_str(value, field_name="Shows")


class MatchType(BaseModel):
    """Represents an available match stipulation (e.g., Normal, Hell in a Cell)."""

    model_config = ConfigDict(populate_by_name=True, str_strip_whitespace=True)

    name: str = Field(alias="match_types", min_length=1)

    @field_validator("name", mode="before")
    @classmethod
    def _validate_name(cls, value: Any) -> str:
        return clean_required_str(value, field_name="match_types")


class Title(BaseModel):
    """Represents a championship or Money in the Bank briefcase from titles.csv."""

    model_config = ConfigDict(populate_by_name=True, str_strip_whitespace=True)

    name: str = Field(alias="Titles", min_length=1)

    @field_validator("name", mode="before")
    @classmethod
    def _validate_name(cls, value: Any) -> str:
        return clean_required_str(value, field_name="Titles")

    @property
    def category(self) -> str:
        """Return 'MitB' for Money in the Bank briefcases, else 'Championship'."""
        return "MitB" if "mitb" in self.name.lower() else "Championship"
