"""Unit tests for roster win/loss/draw statistics aggregation."""

import shutil
from pathlib import Path

from wwe_tracker.config import DATA_DIR, REFERENCE_FILES
from wwe_tracker.models import Match, RosterStat, Wrestler
from wwe_tracker.services import compute_roster_stats, filter_roster_stats
from wwe_tracker.storage import LocalFileRepository


def test_stats_counts_wins_losses_draws_and_ignores_scheduled() -> None:
    """Scheduled matches are ignored; Completed & Draw matches update multi-team W/L/D."""
    roster = [
        Wrestler(Character="John Cena", Gender="Male", Tier=5),
        Wrestler(Character="The Rock", Gender="Male", Tier=5),
        Wrestler(Character="Randy Orton", Gender="Male", Tier=4),
        Wrestler(Character="CM Punk", Gender="Male", Tier=4),
    ]
    matches = [
        # 1v1 win for Cena over Rock
        Match(
            show_event_id="s1",
            match_order=1,
            teams=[["John Cena"], ["The Rock"]],
            result_status="Completed",
            winner_team=1,
        ),
        # Triple Threat win for Orton over Cena & Punk
        Match(
            show_event_id="s1",
            match_order=2,
            num_teams=3,
            teams=[["John Cena"], ["Randy Orton"], ["CM Punk"]],
            result_status="Completed",
            winner_team=2,
        ),
        # Draw between Cena & Punk
        Match(
            show_event_id="s1",
            match_order=3,
            teams=[["John Cena"], ["CM Punk"]],
            result_status="Draw",
        ),
        # Scheduled match must NOT count
        Match(
            show_event_id="s1",
            match_order=4,
            teams=[["The Rock"], ["Randy Orton"]],
            result_status="Scheduled",
        ),
    ]

    stats = {item.character: item for item in compute_roster_stats(roster, matches)}

    assert stats["John Cena"].wins == 1
    assert stats["John Cena"].losses == 1
    assert stats["John Cena"].draws == 1
    assert stats["John Cena"].matches == 3
    assert stats["John Cena"].win_pct == 33.3

    assert stats["Randy Orton"].wins == 1
    assert stats["Randy Orton"].losses == 0
    assert stats["Randy Orton"].win_pct == 100.0

    assert stats["The Rock"].wins == 0
    assert stats["The Rock"].losses == 1
    assert stats["The Rock"].matches == 1
    assert stats["The Rock"].win_pct == 0.0

    assert stats["CM Punk"].wins == 0
    assert stats["CM Punk"].losses == 1
    assert stats["CM Punk"].draws == 1
    assert stats["CM Punk"].matches == 2


def test_stats_includes_all_roster_members_even_with_zero_matches(tmp_path: Path) -> None:
    """Every wrestler in roster.csv appears in roster_stats with 0-0-0 initially."""
    for filename in REFERENCE_FILES.values():
        shutil.copy(DATA_DIR / filename, tmp_path / filename)

    repo = LocalFileRepository(tmp_path, file_format="csv")
    roster = repo.load_roster()
    stats = compute_roster_stats(roster, [])
    assert len(stats) == 113
    assert all(item.matches == 0 and item.win_pct == 0.0 for item in stats)


def test_filter_and_sort_roster_stats() -> None:
    """Stats filter by search, gender, tier, team, active_only and sort cleanly."""
    sample = [
        RosterStat(
            character="Roman Reigns",
            gender="Male",
            team="The Shield",
            tier=5,
            wins=3,
            losses=1,
            draws=0,
            matches=4,
            win_pct=75.0,
        ),
        RosterStat(
            character="Seth Rollins",
            gender="Male",
            team="The Shield",
            tier=4,
            wins=1,
            losses=0,
            draws=0,
            matches=1,
            win_pct=100.0,
        ),
        RosterStat(
            character="Rhea Ripley",
            gender="Female",
            team="Liv 4 Brutality",
            tier=5,
            wins=2,
            losses=1,
            draws=0,
            matches=3,
            win_pct=66.7,
        ),
        RosterStat(
            character="Batista",
            gender="Male",
            team="The Evolution",
            tier=None,
            wins=0,
            losses=0,
            draws=0,
            matches=0,
            win_pct=0.0,
        ),
    ]

    assert [s.character for s in filter_roster_stats(sample, search="reigns")] == ["Roman Reigns"]
    assert [s.character for s in filter_roster_stats(sample, gender="Female")] == ["Rhea Ripley"]
    assert [s.character for s in filter_roster_stats(sample, tier="Unranked")] == ["Batista"]
    shield_by_pct = filter_roster_stats(sample, team="The Shield", sort_by="Win %")
    assert [s.character for s in shield_by_pct] == ["Seth Rollins", "Roman Reigns"]
    assert len(filter_roster_stats(sample, active_only=True)) == 3
