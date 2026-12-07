"""Unit tests for GoogleSheetsRepository using an in-memory gspread fake."""

from typing import Any

from wwe_tracker.config import DATA_DIR
from wwe_tracker.services import (
    add_match,
    add_title_adjustment,
    delete_match,
    start_new_show,
    sync_derived_tables,
)
from wwe_tracker.storage import ALL_TABLES, GoogleSheetsRepository, extract_spreadsheet_id


class _FakeWorksheet:
    def __init__(self, title: str) -> None:
        self.title = title
        self.rows: list[list[str]] = []
        self.read_calls = 0
        self.write_calls = 0
        self.clear_calls = 0

    def get_all_values(self) -> list[list[str]]:
        self.read_calls += 1
        return [list(row) for row in self.rows]

    def clear(self) -> None:
        self.clear_calls += 1
        self.rows = []

    def update(self, values: list[list[Any]], *, value_input_option: str = "RAW") -> None:
        assert value_input_option == "RAW"
        self.write_calls += 1
        self.rows = [["" if cell is None else str(cell) for cell in row] for row in values]


class _FakeSpreadsheet:
    def __init__(self) -> None:
        self._sheets: dict[str, _FakeWorksheet] = {}

    def worksheets(self) -> list[_FakeWorksheet]:
        return list(self._sheets.values())

    def add_worksheet(self, title: str, rows: int, cols: int) -> _FakeWorksheet:
        del rows, cols
        ws = _FakeWorksheet(title)
        self._sheets[title] = ws
        return ws


def test_extract_spreadsheet_id_handles_id_and_full_url() -> None:
    """Both raw IDs and full Google Sheets URLs resolve to the spreadsheet key."""
    assert extract_spreadsheet_id("1AbCdEfG_12345") == "1AbCdEfG_12345"
    url = "https://docs.google.com/spreadsheets/d/1AbCdEfG_12345/edit#gid=0"
    assert extract_spreadsheet_id(url) == "1AbCdEfG_12345"


def test_gsheets_auto_seeds_reference_tabs_and_caches_reads() -> None:
    """Missing reference tabs seed from data/*.csv and repeated reads use cache."""
    fake_sheet = _FakeSpreadsheet()
    repo = GoogleSheetsRepository(fake_sheet, seed_dir=DATA_DIR)

    roster = repo.load_roster()
    assert len(roster) == 113
    assert "roster" in fake_sheet._sheets
    ws = fake_sheet._sheets["roster"]
    assert ws.write_calls == 1

    # Second read uses in-memory cache without re-reading worksheet
    reads_before = ws.read_calls
    assert len(repo.load_roster()) == 113
    assert ws.read_calls == reads_before


def test_gsheets_round_trip_after_cache_refresh() -> None:
    """Shows, matches, adjustments, champions, and stats survive string-cell round-trips."""
    fake_sheet = _FakeSpreadsheet()
    repo = GoogleSheetsRepository(fake_sheet, seed_dir=DATA_DIR)

    repo.ensure_all_tabs()
    assert set(ALL_TABLES).issubset(set(fake_sheet._sheets.keys()))

    add_title_adjustment(
        repo,
        title_name="World Heavyweight Championship",
        action="Set",
        holders=["Gunther"],
        after_show_event_id="",
    )
    show1 = start_new_show(repo, "RAW", date="2026-12-06")
    add_match(
        repo,
        show_event_id=show1.show_event_id,
        teams=[["Cody Rhodes"], ["Roman Reigns"]],
        reward="Undisputed WWE Championship",
        result_status="Completed",
        winner_team=1,
        note="Main event",
    )

    # Clear cache so loads must parse raw stringified rows from fake worksheets
    repo.refresh_cache()

    shows = repo.load_show_events()
    matches = repo.load_matches()
    champions = {c.title_name: c for c in repo.load_current_champions()}
    stats = {s.character: s for s in repo.load_roster_stats()}

    assert len(shows) == 1
    assert shows[0].show_name == "RAW"
    assert len(matches) == 1
    assert matches[0].winning_members == ["Cody Rhodes"]
    assert champions["World Heavyweight Championship"].holders == ["Gunther"]
    assert champions["Undisputed WWE Championship"].holders == ["Cody Rhodes"]
    assert stats["Cody Rhodes"].wins == 1
    assert stats["Roman Reigns"].losses == 1


def test_gsheets_skips_unchanged_writes_and_clears_only_when_shrinking() -> None:
    """Scheduled matches skip unchanged derived writes and only shrinking clears."""
    fake_sheet = _FakeSpreadsheet()
    repo = GoogleSheetsRepository(fake_sheet, seed_dir=DATA_DIR)
    repo.ensure_all_tabs()
    sync_derived_tables(repo)

    show1 = start_new_show(repo, "RAW")
    champs_ws = fake_sheet._sheets["current_champions"]
    stats_ws = fake_sheet._sheets["roster_stats"]
    matches_ws = fake_sheet._sheets["matches"]

    champs_writes_before = champs_ws.write_calls
    stats_writes_before = stats_ws.write_calls
    matches_clears_before = matches_ws.clear_calls

    # Adding a Scheduled match only writes `matches` (not champions or stats)
    m1 = add_match(
        repo,
        show_event_id=show1.show_event_id,
        teams=[["John Cena"], ["The Rock"]],
        result_status="Scheduled",
    )
    assert champs_ws.write_calls == champs_writes_before
    assert stats_ws.write_calls == stats_writes_before
    assert matches_ws.clear_calls == matches_clears_before

    # Deleting that match shrinks `matches`, triggering clear()
    delete_match(repo, m1.match_id)
    assert matches_ws.clear_calls == matches_clears_before + 1
