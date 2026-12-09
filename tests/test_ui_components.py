"""Unit tests for UI formatting, validation helpers, and Streamlit app smoke run."""

import shutil
from pathlib import Path

from pytest import MonkeyPatch
from streamlit.testing.v1 import AppTest

from wwe_tracker.config import DATA_DIR, PROJECT_ROOT, REFERENCE_FILES
from wwe_tracker.models import Match, ShowEvent
from wwe_tracker.services import add_match, start_new_show
from wwe_tracker.storage import LocalFileRepository
from wwe_tracker.ui.components import (
    format_match_result_badge,
    format_show_header,
    format_team_label,
    move_button_state,
    result_status_to_mode,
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


def test_format_match_result_badge_and_mode_mapping() -> None:
    """All three winner states format clearly and map to radio mode labels."""
    scheduled = Match(show_event_id="s1", match_order=1, teams=[["A"], ["B"]])
    assert format_match_result_badge(scheduled) == "Status: Scheduled (Winner Blank)"
    assert result_status_to_mode("Scheduled") == "Blank (Scheduled)"

    completed = Match(
        show_event_id="s1",
        match_order=1,
        teams=[["A"], ["B"]],
        result_status="Completed",
        winner_team=2,
    )
    assert format_match_result_badge(completed) == "Winner: B"
    assert result_status_to_mode("Completed") == "Choose Winner"

    draw = Match(
        show_event_id="s1",
        match_order=1,
        teams=[["A"], ["B"]],
        result_status="Draw",
    )
    assert format_match_result_badge(draw) == "Result: Draw / No Contest"
    assert result_status_to_mode("Draw") == "Draw / No Contest"


def test_move_button_state_within_and_across_shows() -> None:
    """Boundary matches label cross-show moves and disable outer endpoints."""
    # Show 1 of 2, match 1 of 2: top disabled, down within show
    assert move_button_state(0, 2, 0, 2) == ("⬆️ Up", True, "⬇️ Down", False)
    # Show 1 of 2, match 2 of 2: down crosses to next show
    assert move_button_state(0, 2, 1, 2) == ("⬆️ Up", False, "⬇️ Next Show", False)
    # Show 2 of 2, match 1 of 1: up crosses to prev show, down disabled
    assert move_button_state(1, 2, 0, 1) == ("⬆️ Prev Show", False, "⬇️ Down", True)


def test_validate_team_selections() -> None:
    """Each team requires at least one wrestler; blank extra slots allow handicap matches."""
    assert validate_team_selections([["John Cena"], ["The Rock"]]) is None
    assert (
        validate_team_selections([["Andre The Giant", ""], ["Rey Mysterio", "Eddie Gurrero"]])
        is None
    )
    assert "at least one wrestler for Team 2" in (
        validate_team_selections([["John Cena", ""], ["", ""]]) or ""
    )
    assert "more than once" in (
        validate_team_selections([["John Cena"], ["John Cena"]]) or ""
    )


def test_app_renders_cleanly_with_existing_shows_and_matches(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    """Main Streamlit app boots cleanly with empty and populated show/match history."""
    for filename in REFERENCE_FILES.values():
        shutil.copy(DATA_DIR / filename, tmp_path / filename)

    repo = LocalFileRepository(tmp_path, file_format="csv")
    s1 = start_new_show(repo, "RAW", date="2026-12-06")
    s2 = start_new_show(repo, "SummerSlam", date="2026-12-07")
    add_match(repo, show_event_id=s1.show_event_id, teams=[["John Cena"], ["The Rock"]])
    add_match(
        repo,
        show_event_id=s2.show_event_id,
        teams=[["Cody Rhodes"], ["Roman Reigns"]],
        reward="Undisputed WWE Championship",
        result_status="Completed",
        winner_team=1,
    )

    monkeypatch.setenv("WWE_TRACKER_DATA_DIR", str(tmp_path))
    app_test = AppTest.from_file(PROJECT_ROOT / "app.py", default_timeout=10)
    app_test.run()
    assert not app_test.exception

    for render_fn in (
        "render_history_page",
        "render_titles_page",
        "render_stats_page",
        "render_data_page",
    ):
        page_script = (
            "from wwe_tracker.ui import get_repository, "
            f"{render_fn}\n"
            f"{render_fn}(get_repository())\n"
        )
        page_test = AppTest.from_string(page_script, default_timeout=10)
        page_test.run()
        assert not page_test.exception
