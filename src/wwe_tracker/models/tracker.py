"""Pydantic models for operational and derived tracker tables."""

import json
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from wwe_tracker.models.validators import (
    clean_float,
    clean_int,
    clean_optional_int,
    clean_optional_str,
    clean_required_str,
)

ResultStatus = Literal["Scheduled", "Completed", "Draw"]
TitleAction = Literal["Set", "Vacate", "Cash-In"]
ChampionStatus = Literal["Held", "Vacant"]


def new_id(prefix: str) -> str:
    """Generate a short, readable unique identifier with a domain prefix."""
    return f"{prefix}_{uuid4().hex[:8]}"


def format_matchup(teams: list[list[str]]) -> str:
    """Build a human-readable matchup string like 'Team A vs. Team B'."""
    rendered_teams = [" & ".join(member for member in team if member) for team in teams]
    non_empty = [team for team in rendered_teams if team]
    return " vs. ".join(non_empty)


def parse_str_list(value: Any) -> list[str]:
    """Parse a comma-separated string, JSON list, or Python list into clean strings."""
    if value is None:
        return []
    if isinstance(value, float):
        # NaN from pandas
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip()
    if not text:
        return []
    if text.startswith("["):
        parsed = json.loads(text)
        return [str(item).strip() for item in parsed if str(item).strip()]
    return [part.strip() for part in text.split(",") if part.strip()]


class ShowEvent(BaseModel):
    """Represents a single show occurrence in the Universe timeline."""

    model_config = ConfigDict(populate_by_name=True, str_strip_whitespace=True)

    show_event_id: str = Field(alias="Show Event ID", default_factory=lambda: new_id("show"))
    show_order: int = Field(alias="Show Order", ge=1)
    show_name: str = Field(alias="Show Name", min_length=1)
    date: str = Field(alias="Date", default="")
    note: str = Field(alias="Note", default="")

    @field_validator("show_event_id", mode="before")
    @classmethod
    def _validate_id(cls, value: Any) -> str:
        cleaned = clean_optional_str(value)
        return cleaned or new_id("show")

    @field_validator("show_order", mode="before")
    @classmethod
    def _validate_order(cls, value: Any) -> int:
        return clean_int(value, default=1)

    @field_validator("show_name", mode="before")
    @classmethod
    def _validate_show_name(cls, value: Any) -> str:
        return clean_required_str(value, field_name="Show Name")

    @field_validator("date", "note", mode="before")
    @classmethod
    def _validate_optional_strings(cls, value: Any) -> str:
        return clean_optional_str(value)


class Match(BaseModel):
    """Represents a match inside a ShowEvent with dynamic team sizes and 3-state results."""

    model_config = ConfigDict(populate_by_name=True, str_strip_whitespace=True)

    match_id: str = Field(alias="Match ID", default_factory=lambda: new_id("match"))
    show_event_id: str = Field(alias="Show Event ID", min_length=1)
    match_order: int = Field(alias="Match Order", ge=1)
    match_type: str = Field(alias="Match Type", default="Normal")
    num_teams: int = Field(alias="Num Teams", ge=2, default=2)
    wrestlers_per_team: int = Field(alias="Wrestlers Per Team", ge=1, default=1)
    teams: list[list[str]] = Field(alias="Teams JSON", default_factory=list)
    matchup: str = Field(alias="Matchup", default="")
    reward: str = Field(alias="Reward", default="")
    result_status: ResultStatus = Field(alias="Result Status", default="Scheduled")
    winner_team: int | None = Field(alias="Winner Team", default=None)
    winners: str = Field(alias="Winners", default="")
    note: str = Field(alias="Note", default="")

    @field_validator("match_id", mode="before")
    @classmethod
    def _validate_match_id(cls, value: Any) -> str:
        cleaned = clean_optional_str(value)
        return cleaned or new_id("match")

    @field_validator("show_event_id", mode="before")
    @classmethod
    def _validate_show_event_id(cls, value: Any) -> str:
        return clean_required_str(value, field_name="Show Event ID")

    @field_validator("match_order", mode="before")
    @classmethod
    def _validate_match_order(cls, value: Any) -> int:
        return clean_int(value, default=1)

    @field_validator("match_type", mode="before")
    @classmethod
    def _validate_match_type(cls, value: Any) -> str:
        cleaned = clean_optional_str(value)
        return cleaned or "Normal"

    @field_validator("num_teams", mode="before")
    @classmethod
    def _validate_num_teams(cls, value: Any) -> int:
        return clean_int(value, default=2)

    @field_validator("wrestlers_per_team", mode="before")
    @classmethod
    def _validate_wrestlers_per_team(cls, value: Any) -> int:
        return clean_int(value, default=1)

    @field_validator("teams", mode="before")
    @classmethod
    def _validate_teams(cls, value: Any) -> list[list[str]]:
        if value is None or (isinstance(value, float)):
            return []
        if isinstance(value, str):
            text = value.strip()
            if not text:
                return []
            value = json.loads(text)
        if not isinstance(value, list):
            raise ValueError("Teams JSON must be a list of teams")
        return [[str(member).strip() for member in team if str(member).strip()] for team in value]

    @field_validator("matchup", "reward", "winners", "note", mode="before")
    @classmethod
    def _validate_optional_strings(cls, value: Any) -> str:
        return clean_optional_str(value)

    @field_validator("result_status", mode="before")
    @classmethod
    def _validate_result_status(cls, value: Any) -> str:
        cleaned = clean_optional_str(value)
        return cleaned or "Scheduled"

    @field_validator("winner_team", mode="before")
    @classmethod
    def _validate_winner_team(cls, value: Any) -> int | None:
        return clean_optional_int(value)

    @model_validator(mode="after")
    def _sync_derived_fields(self) -> "Match":
        if not self.matchup and self.teams:
            self.matchup = format_matchup(self.teams)

        if self.result_status in ("Scheduled", "Draw"):
            self.winner_team = None
            self.winners = ""
        elif self.result_status == "Completed":
            if self.winner_team is None:
                raise ValueError("Winner Team is required when Result Status is Completed")
            team_count = len(self.teams) if self.teams else self.num_teams
            if not (1 <= self.winner_team <= team_count):
                raise ValueError(
                    f"Winner Team ({self.winner_team}) must be between 1 and {team_count}"
                )
            if self.teams and not self.winners:
                self.winners = ", ".join(self.teams[self.winner_team - 1])
        return self

    @property
    def teams_json(self) -> str:
        """Serialize teams list to a compact JSON string for tabular storage."""
        return json.dumps(self.teams, ensure_ascii=False)

    @property
    def winning_members(self) -> list[str]:
        """Return the winning wrestlers for Completed matches, else empty list."""
        if self.result_status != "Completed" or self.winner_team is None:
            return []
        if 1 <= self.winner_team <= len(self.teams):
            return list(self.teams[self.winner_team - 1])
        return parse_str_list(self.winners)


class TitleAdjustment(BaseModel):
    """Represents a pre-Show #1 initial champion assignment or mid-universe title change."""

    model_config = ConfigDict(populate_by_name=True, str_strip_whitespace=True)

    adjustment_id: str = Field(alias="Adjustment ID", default_factory=lambda: new_id("adj"))
    title_name: str = Field(alias="Title Name", min_length=1)
    action: TitleAction = Field(alias="Action", default="Set")
    holders: list[str] = Field(alias="Holders", default_factory=list)
    after_show_event_id: str = Field(alias="After Show Event ID", default="")
    note: str = Field(alias="Note", default="")

    @field_validator("adjustment_id", mode="before")
    @classmethod
    def _validate_id(cls, value: Any) -> str:
        cleaned = clean_optional_str(value)
        return cleaned or new_id("adj")

    @field_validator("title_name", mode="before")
    @classmethod
    def _validate_title_name(cls, value: Any) -> str:
        return clean_required_str(value, field_name="Title Name")

    @field_validator("action", mode="before")
    @classmethod
    def _validate_action(cls, value: Any) -> str:
        cleaned = clean_optional_str(value)
        return cleaned or "Set"

    @field_validator("holders", mode="before")
    @classmethod
    def _validate_holders(cls, value: Any) -> list[str]:
        return parse_str_list(value)

    @field_validator("after_show_event_id", "note", mode="before")
    @classmethod
    def _validate_optional_strings(cls, value: Any) -> str:
        return clean_optional_str(value)

    @model_validator(mode="after")
    def _sync_vacate(self) -> "TitleAdjustment":
        if self.action == "Vacate":
            self.holders = []
        return self


class ChampionRecord(BaseModel):
    """Derived current state of a championship or MitB briefcase."""

    model_config = ConfigDict(populate_by_name=True, str_strip_whitespace=True)

    title_name: str = Field(alias="Title Name", min_length=1)
    category: str = Field(alias="Category", default="Championship")
    holders: list[str] = Field(alias="Holders", default_factory=list)
    status: ChampionStatus = Field(alias="Status", default="Vacant")
    won_on_show: str = Field(alias="Won On Show", default="")
    defenses: int = Field(alias="Defenses", ge=0, default=0)

    @field_validator("title_name", mode="before")
    @classmethod
    def _validate_title_name(cls, value: Any) -> str:
        return clean_required_str(value, field_name="Title Name")

    @field_validator("category", "won_on_show", mode="before")
    @classmethod
    def _validate_optional_strings(cls, value: Any) -> str:
        return clean_optional_str(value)

    @field_validator("holders", mode="before")
    @classmethod
    def _validate_holders(cls, value: Any) -> list[str]:
        return parse_str_list(value)

    @field_validator("status", mode="before")
    @classmethod
    def _validate_status(cls, value: Any) -> str:
        cleaned = clean_optional_str(value)
        return cleaned or "Vacant"

    @field_validator("defenses", mode="before")
    @classmethod
    def _validate_defenses(cls, value: Any) -> int:
        return clean_int(value, default=0)

    @model_validator(mode="after")
    def _sync_status(self) -> "ChampionRecord":
        self.status = "Held" if self.holders else "Vacant"
        return self


class RosterStat(BaseModel):
    """Derived win/loss/draw record for a single wrestler."""

    model_config = ConfigDict(populate_by_name=True, str_strip_whitespace=True)

    character: str = Field(alias="Character", min_length=1)
    gender: str = Field(alias="Gender", default="")
    team: str = Field(alias="Team", default="")
    tier: int | None = Field(alias="Tier", default=None)
    wins: int = Field(alias="Wins", ge=0, default=0)
    losses: int = Field(alias="Losses", ge=0, default=0)
    draws: int = Field(alias="Draws", ge=0, default=0)
    matches: int = Field(alias="Matches", ge=0, default=0)
    win_pct: float = Field(alias="Win %", ge=0.0, le=100.0, default=0.0)

    @field_validator("character", mode="before")
    @classmethod
    def _validate_character(cls, value: Any) -> str:
        return clean_required_str(value, field_name="Character")

    @field_validator("gender", "team", mode="before")
    @classmethod
    def _validate_optional_strings(cls, value: Any) -> str:
        return clean_optional_str(value)

    @field_validator("tier", mode="before")
    @classmethod
    def _validate_tier(cls, value: Any) -> int | None:
        return clean_optional_int(value)

    @field_validator("wins", "losses", "draws", "matches", mode="before")
    @classmethod
    def _validate_counts(cls, value: Any) -> int:
        return clean_int(value, default=0)

    @field_validator("win_pct", mode="before")
    @classmethod
    def _validate_win_pct(cls, value: Any) -> float:
        return clean_float(value, default=0.0)
