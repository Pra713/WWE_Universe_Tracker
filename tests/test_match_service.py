"""Unit tests for show management, match CRUD, and within/cross-show reordering."""

import shutil
from pathlib import Path

import pytest

from wwe_tracker.config import DATA_DIR, REFERENCE_FILES
from wwe_tracker.services import (
    add_match,
    build_match_history,
    delete_match,
    delete_show_event,
    filter_match_history,
    move_match,
    move_match_to_show,
    start_new_show,
    update_match,
)
from wwe_tracker.storage import LocalFileRepository


def _make_repo(tmp_path: Path) -> LocalFileRepository:
    for filename in REFERENCE_FILES.values():
        shutil.copy(DATA_DIR / filename, tmp_path / filename)
    return LocalFileRepository(tmp_path, file_format="csv")


def test_add_match_requires_existing_show(tmp_path: Path) -> None:
    """Adding a match before starting any show raises a clear error."""
    repo = _make_repo(tmp_path)
    with pytest.raises(ValueError, match="Start a show"):
        add_match(repo, teams=[["John Cena"], ["The Rock"]])


def test_start_show_and_add_match_defaults_and_sync(tmp_path: Path) -> None:
    """Adding a match targets the latest show with defaults and syncs stats/titles."""
    repo = _make_repo(tmp_path)
    show1 = start_new_show(repo, "RAW", date="2026-12-06")
    assert show1.show_order == 1

    m1 = add_match(
        repo,
        teams=[["Cody Rhodes"], ["Roman Reigns"]],
        reward="Undisputed WWE Championship",
        result_status="Completed",
        winner_team=1,
        note="Title match",
    )
    assert m1.show_event_id == show1.show_event_id
    assert m1.match_order == 1
    assert m1.match_type == "Normal"
    assert m1.num_teams == 2
    assert m1.wrestlers_per_team == 1

    champions = {c.title_name: c for c in repo.load_current_champions()}
    assert champions["Undisputed WWE Championship"].holders == ["Cody Rhodes"]

    stats = {s.character: s for s in repo.load_roster_stats()}
    assert stats["Cody Rhodes"].wins == 1
    assert stats["Roman Reigns"].losses == 1


def test_rejects_duplicate_wrestler_in_same_match(tmp_path: Path) -> None:
    """A wrestler cannot appear twice in the same match."""
    repo = _make_repo(tmp_path)
    start_new_show(repo, "RAW")

    with pytest.raises(ValueError, match="multiple times"):
        add_match(repo, teams=[["John Cena"], ["John Cena"]])


def test_update_and_delete_match_renumbers_and_resyncs(tmp_path: Path) -> None:
    """Editing or deleting a match updates matchup, order, and derived stats/titles."""
    repo = _make_repo(tmp_path)
    show1 = start_new_show(repo, "RAW")
    m1 = add_match(
        repo,
        teams=[["John Cena"], ["Randy Orton"]],
        result_status="Completed",
        winner_team=1,
    )
    m2 = add_match(
        repo,
        teams=[["CM Punk"], ["Seth Rollins"]],
        reward="World Heavyweight Championship",
        result_status="Completed",
        winner_team=1,
    )

    updated = update_match(
        repo,
        m1.match_id,
        teams=[["John Cena"], ["Edge"]],
        result_status="Draw",
    )
    assert updated.matchup == "John Cena vs. Edge"
    assert updated.result_status == "Draw"
    assert updated.winner_team is None

    stats = {s.character: s for s in repo.load_roster_stats()}
    assert stats["John Cena"].draws == 1
    assert stats["John Cena"].wins == 0
    assert stats["Randy Orton"].matches == 0

    delete_match(repo, m1.match_id)
    remaining = repo.load_matches()
    assert [m.match_id for m in remaining] == [m2.match_id]
    assert remaining[0].show_event_id == show1.show_event_id
    assert remaining[0].match_order == 1


def test_move_match_within_and_across_shows(tmp_path: Path) -> None:
    """Matches move up/down within a show and across show boundaries seamlessly."""
    repo = _make_repo(tmp_path)
    show1 = start_new_show(repo, "RAW")
    show2 = start_new_show(repo, "SummerSlam")

    m1 = add_match(repo, show_event_id=show1.show_event_id, teams=[["John Cena"], ["The Rock"]])
    m2 = add_match(repo, show_event_id=show1.show_event_id, teams=[["CM Punk"], ["Seth Rollins"]])
    m3 = add_match(repo, show_event_id=show2.show_event_id, teams=[["Gunther"], ["AJ Styles"]])

    # Cannot move first match of Show 1 any higher
    assert move_match(repo, m1.match_id, "up") is False

    # Move m2 up inside Show 1 -> [m2, m1]
    assert move_match(repo, m2.match_id, "up") is True
    s1_matches = [m for m in repo.load_matches() if m.show_event_id == show1.show_event_id]
    assert [m.match_id for m in s1_matches] == [m2.match_id, m1.match_id]
    assert [m.match_order for m in s1_matches] == [1, 2]

    # Move m3 up from top of Show 2 -> bottom of Show 1
    assert move_match(repo, m3.match_id, "up") is True
    s1_matches = [m for m in repo.load_matches() if m.show_event_id == show1.show_event_id]
    s2_matches = [m for m in repo.load_matches() if m.show_event_id == show2.show_event_id]
    assert [m.match_id for m in s1_matches] == [m2.match_id, m1.match_id, m3.match_id]
    assert s2_matches == []

    # Move m3 down from bottom of Show 1 -> top of Show 2
    assert move_match(repo, m3.match_id, "down") is True
    s2_matches = [m for m in repo.load_matches() if m.show_event_id == show2.show_event_id]
    assert [m.match_id for m in s2_matches] == [m3.match_id]
    assert s2_matches[0].match_order == 1

    # Direct move across shows
    show3 = start_new_show(repo, "Wrestlemania")
    moved = move_match_to_show(repo, m2.match_id, show3.show_event_id, position="start")
    assert moved.show_event_id == show3.show_event_id
    assert moved.match_order == 1


def test_delete_empty_and_non_empty_show(tmp_path: Path) -> None:
    """Deleting a non-empty show requires delete_matches=True and renumbers remaining shows."""
    repo = _make_repo(tmp_path)
    show1 = start_new_show(repo, "RAW")
    show2 = start_new_show(repo, "Backlash")
    add_match(repo, show_event_id=show1.show_event_id, teams=[["John Cena"], ["The Rock"]])

    with pytest.raises(ValueError, match="still has matches"):
        delete_show_event(repo, show1.show_event_id)

    delete_show_event(repo, show1.show_event_id, delete_matches=True)
    events = repo.load_show_events()
    assert len(events) == 1
    assert events[0].show_event_id == show2.show_event_id
    assert events[0].show_order == 1


def test_build_and_filter_match_history_by_wrestlers(tmp_path: Path) -> None:
    """History orders matches start-to-end and filters by one or multiple wrestlers."""
    repo = _make_repo(tmp_path)
    s1 = start_new_show(repo, "RAW", date="2026-12-06", note="Season opener")
    s2 = start_new_show(repo, "SummerSlam", date="2026-12-07")

    add_match(
        repo,
        show_event_id=s1.show_event_id,
        teams=[["John Cena"], ["The Rock"]],
        result_status="Completed",
        winner_team=1,
        note="Opener",
    )
    add_match(
        repo,
        show_event_id=s1.show_event_id,
        teams=[["CM Punk"], ["Seth Rollins"]],
        result_status="Draw",
    )
    add_match(
        repo,
        show_event_id=s2.show_event_id,
        match_type="Extreme Rules",
        teams=[["John Cena", "Cody Rhodes"], ["Roman Reigns", "The Rock"]],
        num_teams=2,
        wrestlers_per_team=2,
        reward="Tag Team Championship",
        result_status="Completed",
        winner_team=1,
    )

    rows = build_match_history(repo.load_show_events(), repo.load_matches())
    assert [(r.show_order, r.match_order) for r in rows] == [(1, 1), (1, 2), (2, 1)]
    table_row = rows[0].to_table_row()
    for hidden in ("Date", "Teams", "Per Team", "Show Note"):
        assert hidden not in table_row
    assert rows[2].to_table_row()["Format"] == "2v2"

    # Single wrestler filter
    punk_rows = filter_match_history(rows, wrestlers=["CM Punk"])
    assert [r.matchup for r in punk_rows] == ["CM Punk vs. Seth Rollins"]

    # Multiple wrestlers: OR mode (any selected)
    any_rows = filter_match_history(rows, wrestlers=["CM Punk", "Roman Reigns"])
    assert len(any_rows) == 2

    # Multiple wrestlers: AND mode (all selected in same match)
    both_rows = filter_match_history(
        rows,
        wrestlers=["John Cena", "The Rock"],
        match_all_wrestlers=True,
    )
    assert len(both_rows) == 2

    co_tag_rows = filter_match_history(
        rows,
        wrestlers=["John Cena", "Cody Rhodes"],
        match_all_wrestlers=True,
    )
    assert len(co_tag_rows) == 1
    assert co_tag_rows[0].show_name == "SummerSlam"

    # Reverse chronological order
    rev_rows = filter_match_history(rows, newest_first=True)
    assert [(r.show_order, r.match_order) for r in rev_rows] == [(2, 1), (1, 2), (1, 1)]
