"""Unit tests for Pydantic domain models and validation rules."""

import math

import pytest
from pydantic import ValidationError

from wwe_tracker.models import (
    ChampionRecord,
    Match,
    ShowEvent,
    Title,
    TitleAdjustment,
    Wrestler,
)


def test_wrestler_handles_nan_and_float_ints() -> None:
    """Optional numeric fields tolerate NaN and float-formatted values from pandas."""
    wrestler = Wrestler.model_validate(
        {
            "Character": "Roman Reigns",
            "Gender": "Male",
            "Team": "The Shield",
            "Team Type": "Faction",
            "Priority": 4.0,
            "Play as": math.nan,
            "Play Against": 2.0,
            "Familiarity": 4.0,
            "Tier": 5.0,
            "Note": math.nan,
            "Variant": "Roman Reigns",
            "Source": "Normal",
        }
    )
    assert wrestler.character == "Roman Reigns"
    assert wrestler.priority == 4
    assert wrestler.play_as is None
    assert wrestler.note == ""


def test_title_category_detection() -> None:
    """MitB titles are categorized as MitB while belts are Championship."""
    assert Title(Titles="Men's MitB").category == "MitB"
    assert Title(Titles="Women's MitB").category == "MitB"
    assert Title(Titles="Undisputed WWE Championship").category == "Championship"


def test_match_defaults_and_three_winner_states() -> None:
    """Match supports Scheduled (blank), Completed, and Draw states with defaults."""
    scheduled = Match(
        show_event_id="show_1",
        match_order=1,
        teams=[["John Cena"], ["The Rock"]],
    )
    assert scheduled.match_type == "Normal"
    assert scheduled.num_teams == 2
    assert scheduled.wrestlers_per_team == 1
    assert scheduled.result_status == "Scheduled"
    assert scheduled.matchup == "John Cena vs. The Rock"
    assert scheduled.winner_team is None
    assert scheduled.winners == ""

    completed = Match(
        show_event_id="show_1",
        match_order=2,
        match_type="Tag Team",
        num_teams=2,
        wrestlers_per_team=2,
        teams=[["Jeff Hardy", "Matt Hardy"], ["Bubba Ray Dudley", "D-Von Dudley"]],
        reward="Tag Team Championship",
        result_status="Completed",
        winner_team=1,
    )
    assert completed.matchup == "Jeff Hardy & Matt Hardy vs. Bubba Ray Dudley & D-Von Dudley"
    assert completed.winners == "Jeff Hardy, Matt Hardy"
    assert completed.winning_members == ["Jeff Hardy", "Matt Hardy"]

    draw = Match(
        show_event_id="show_1",
        match_order=3,
        teams=[["CM Punk"], ["Seth Rollins"]],
        result_status="Draw",
        winner_team=1,
    )
    assert draw.winner_team is None
    assert draw.winners == ""


def test_match_completed_requires_valid_winner_team() -> None:
    """Completed matches reject missing or out-of-range winner_team."""
    with pytest.raises(ValidationError):
        Match(
            show_event_id="show_1",
            match_order=1,
            teams=[["John Cena"], ["The Rock"]],
            result_status="Completed",
        )

    with pytest.raises(ValidationError):
        Match(
            show_event_id="show_1",
            match_order=1,
            teams=[["John Cena"], ["The Rock"]],
            result_status="Completed",
            winner_team=3,
        )


def test_title_adjustment_and_champion_record_sync() -> None:
    """Vacate clears holders and ChampionRecord derives Held vs Vacant status."""
    vacated = TitleAdjustment(
        title_name="World Heavyweight Championship",
        action="Vacate",
        holders=["Gunther"],
    )
    assert vacated.holders == []

    held_record = ChampionRecord(
        title_name="Tag Team Championship",
        holders="Jeff Hardy, Matt Hardy",
    )
    assert held_record.status == "Held"
    assert held_record.holders == ["Jeff Hardy", "Matt Hardy"]

    vacant_record = ChampionRecord(title_name="Men's MitB", holders="")
    assert vacant_record.status == "Vacant"


def test_show_event_generates_id() -> None:
    """ShowEvent automatically assigns a prefixed ID when omitted."""
    event = ShowEvent(show_order=1, show_name="RAW")
    assert event.show_event_id.startswith("show_")
