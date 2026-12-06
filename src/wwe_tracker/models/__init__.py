"""Pydantic domain models for reference and tracker data."""

from wwe_tracker.models.reference import MatchType, ShowTemplate, Title, Wrestler
from wwe_tracker.models.tracker import (
    ChampionRecord,
    Match,
    ResultStatus,
    RosterStat,
    ShowEvent,
    TitleAction,
    TitleAdjustment,
    format_matchup,
    new_id,
)

__all__ = [
    "ChampionRecord",
    "Match",
    "MatchType",
    "ResultStatus",
    "RosterStat",
    "ShowEvent",
    "ShowTemplate",
    "Title",
    "TitleAction",
    "TitleAdjustment",
    "Wrestler",
    "format_matchup",
    "new_id",
]
