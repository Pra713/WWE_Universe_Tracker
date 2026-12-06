"""Integration tests for LocalFileRepository in CSV and Excel modes."""

import shutil
from pathlib import Path

import pandas as pd

from wwe_tracker.config import DATA_DIR, REFERENCE_FILES
from wwe_tracker.models import (
    ChampionRecord,
    Match,
    RosterStat,
    ShowEvent,
    TitleAdjustment,
)
from wwe_tracker.storage import ALL_TABLES, LocalFileRepository


def _copy_reference_csvs(target_dir: Path) -> None:
    for filename in REFERENCE_FILES.values():
        shutil.copy(DATA_DIR / filename, target_dir / filename)


def test_loads_real_reference_data_from_data_dir() -> None:
    """Repository reads the user's actual CSV files in data/ accurately."""
    repo = LocalFileRepository(DATA_DIR, file_format="csv")

    roster = repo.load_roster()
    shows = repo.load_shows()
    match_types = repo.load_match_types()
    titles = repo.load_titles()

    assert len(roster) == 113
    assert roster[0].character == "Batista"
    assert len(shows) == 11
    assert shows[0].name == "RAW"
    assert len(match_types) == 19
    assert match_types[0].name == "Normal"
    assert len(titles) == 8
    assert {t.name for t in titles if t.category == "MitB"} == {"Men's MitB", "Women's MitB"}


def test_csv_round_trip_persistence(tmp_path: Path) -> None:
    """Operational and derived tables round-trip cleanly in CSV mode."""
    _copy_reference_csvs(tmp_path)
    repo = LocalFileRepository(tmp_path, file_format="csv")

    # Uninitialized operational tables return empty lists without failing
    assert repo.load_show_events() == []
    assert repo.load_matches() == []

    show1 = ShowEvent(show_event_id="show_001", show_order=1, show_name="RAW", date="2026-12-06")
    repo.save_show_events([show1])

    matches = [
        Match(
            match_id="m_1",
            show_event_id="show_001",
            match_order=1,
            teams=[["Cody Rhodes"], ["Roman Reigns"]],
            reward="Undisputed WWE Championship",
            result_status="Completed",
            winner_team=1,
            note="Main event",
        ),
        Match(
            match_id="m_2",
            show_event_id="show_001",
            match_order=2,
            teams=[["CM Punk"], ["Seth Rollins"]],
            result_status="Draw",
        ),
        Match(
            match_id="m_3",
            show_event_id="show_001",
            match_order=3,
            teams=[["Rhea Ripley"], ["Liv Morgan"]],
            result_status="Scheduled",
        ),
    ]
    repo.save_matches(matches)

    adjustments = [
        TitleAdjustment(
            adjustment_id="adj_1",
            title_name="World Heavyweight Championship",
            action="Set",
            holders=["Gunther"],
            after_show_event_id="",
            note="Initial champion",
        )
    ]
    repo.save_title_adjustments(adjustments)

    champions = [
        ChampionRecord(
            title_name="Undisputed WWE Championship",
            category="Championship",
            holders=["Cody Rhodes"],
            won_on_show="RAW (#1)",
            defenses=0,
        )
    ]
    repo.save_current_champions(champions)

    stats = [
        RosterStat(
            character="Cody Rhodes",
            gender="Male",
            team="The Dashing Ones",
            tier=4,
            wins=1,
            losses=0,
            draws=0,
            matches=1,
            win_pct=100.0,
        )
    ]
    repo.save_roster_stats(stats)

    reloaded_shows = repo.load_show_events()
    reloaded_matches = repo.load_matches()
    reloaded_adj = repo.load_title_adjustments()
    reloaded_champs = repo.load_current_champions()
    reloaded_stats = repo.load_roster_stats()

    assert reloaded_shows == [show1]
    assert len(reloaded_matches) == 3
    assert reloaded_matches[0].winning_members == ["Cody Rhodes"]
    assert reloaded_matches[1].result_status == "Draw"
    assert reloaded_matches[2].result_status == "Scheduled"
    assert reloaded_adj == adjustments
    assert reloaded_champs == champions
    assert reloaded_stats == stats


def test_excel_round_trip_and_sheet_preservation(tmp_path: Path) -> None:
    """Excel mode seeds reference tables from CSVs and preserves sheets across writes."""
    _copy_reference_csvs(tmp_path)
    repo = LocalFileRepository(tmp_path, file_format="excel", excel_filename="universe.xlsx")

    # Reference tables seed from CSVs before the Excel workbook exists
    assert len(repo.load_roster()) == 113

    show1 = ShowEvent(show_event_id="show_001", show_order=1, show_name="SummerSlam")
    repo.save_show_events([show1])

    match1 = Match(
        match_id="m_1",
        show_event_id="show_001",
        match_order=1,
        teams=[["John Cena"], ["Randy Orton"]],
        result_status="Completed",
        winner_team=2,
    )
    repo.save_matches([match1])

    # Updating matches must NOT overwrite the show_events sheet
    assert repo.load_show_events() == [show1]
    assert repo.load_matches() == [match1]

    export_path = tmp_path / "full_export.xlsx"
    repo.export_to_excel(export_path)
    with pd.ExcelFile(export_path, engine="openpyxl") as workbook:
        assert set(ALL_TABLES).issubset(set(workbook.sheet_names))
