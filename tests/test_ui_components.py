"""Unit tests for UI formatting, validation helpers, and Streamlit app smoke run."""

import shutil
from pathlib import Path

from pytest import MonkeyPatch
from streamlit.testing.v1 import AppTest

from wwe_tracker.config import DATA_DIR, PROJECT_ROOT, REFERENCE_FILES
from wwe_tracker.models import Match, ShowEvent
from wwe_tracker.ui.components import (
    format_match_result_badge,
    format_show_header,
    format_team_label,
    validate_team_selections,
)


def test_format_show_header_and_team_labels() -> None:
    """Show headers and team winner labels render cleanly for UI display."""
    event = ShowEvent(show_order=1, show_name="RAW", date="2026-12-06")
    assert format_show_header(event, 1) == "#1 — RAW • 2026-12-06 (1 match)"
    assert format_show_header(event, 3) == "#1 — RAW • 2026-12-06 (3 matches)"

    assert format_team_label(1, ["John Cena"]) == "Team 1: John Cena"
    assert format_team_label(2, ["Jeff Hardy", "Matt Hardy"]) == "Team 2: Jeff Hardy & Matt Hardy"
    assert format_team_label(3, [""]) == "Team 3: Unassigned"


def test_format_match_result_badge_three_states() -> None:
    """All three winner states format clearly."""
    scheduled = Match(show_event_id="s1", match_order=1, teams=[["A"], ["B"]])
    assert format_match_result_badge(scheduled) == "Status: Scheduled (Winner Blank)"

    completed = Match(
        show_event_id="s1",
        match_order=1,
        teams=[["A"], ["B"]],
        result_status="Completed",
        winner_team=2,
    )
    assert format_match_result_badge(completed) == "Winner: B"

    draw = Match(
        show_event_id="s1",
        match_order=1,
        teams=[["A"], ["B"]],
        result_status="Draw",
    )
    assert format_match_result_badge(draw) == "Result: Draw / No Contest"


def test_validate_team_selections() -> None:
    """Blank slots and duplicate wrestlers return helpful validation messages."""
    assert validate_team_selections([["John Cena"], ["The Rock"]]) is None
    assert "Team 2, Slot 1" in (validate_team_selections([["John Cena"], [""]]) or "")
    assert "more than once" in (
        validate_team_selections([["John Cena"], ["John Cena"]]) or ""
    )


def test_app_renders_cleanly_in_apptest(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Main Streamlit app boots cleanly against an isolated temporary data directory."""
    for filename in REFERENCE_FILES.values():
        shutil.copy(DATA_DIR / filename, tmp_path / filename)

    monkeypatch.setenv("WWE_TRACKER_DATA_DIR", str(tmp_path))
    app_test = AppTest.from_file(PROJECT_ROOT / "app.py", default_timeout=10)
    app_test.run()
    assert not app_test.exception
