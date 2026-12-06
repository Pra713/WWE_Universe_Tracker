"""Unit tests for universe reset, Excel export/import, and CSV ZIP export/import."""

import io
import shutil
import zipfile
from pathlib import Path

import pandas as pd
import pytest

from wwe_tracker.config import DATA_DIR, REFERENCE_FILES
from wwe_tracker.services import (
    add_match,
    add_title_adjustment,
    export_universe_csv_zip_bytes,
    export_universe_excel_bytes,
    import_universe_csv_zip_bytes,
    import_universe_excel_bytes,
    reset_universe,
    start_new_show,
)
from wwe_tracker.storage import LocalFileRepository


def _make_populated_repo(tmp_path: Path) -> LocalFileRepository:
    for filename in REFERENCE_FILES.values():
        shutil.copy(DATA_DIR / filename, tmp_path / filename)

    repo = LocalFileRepository(tmp_path, file_format="csv")
    add_title_adjustment(
        repo,
        title_name="World Heavyweight Championship",
        action="Set",
        holders=["Gunther"],
        after_show_event_id="",
    )
    show = start_new_show(repo, "RAW", date="2026-12-06")
    add_match(
        repo,
        show_event_id=show.show_event_id,
        teams=[["Cody Rhodes"], ["Roman Reigns"]],
        reward="Undisputed WWE Championship",
        result_status="Completed",
        winner_team=1,
    )
    return repo


def test_reset_universe_clears_progress_and_keeps_reference_data(tmp_path: Path) -> None:
    """reset_universe wipes shows/matches/adjustments while keeping reference CSVs."""
    repo = _make_populated_repo(tmp_path)

    reset_universe(repo)

    assert repo.load_show_events() == []
    assert repo.load_matches() == []
    assert repo.load_title_adjustments() == []
    assert all(c.status == "Vacant" for c in repo.load_current_champions())
    assert all(s.matches == 0 for s in repo.load_roster_stats())

    # Reference data remains intact
    assert len(repo.load_roster()) == 113
    assert len(repo.load_titles()) == 8


def test_excel_export_and_import_round_trip(tmp_path: Path) -> None:
    """Exporting to .xlsx, resetting, and importing restores full universe state."""
    repo = _make_populated_repo(tmp_path)
    excel_bytes = export_universe_excel_bytes(repo)

    reset_universe(repo)
    assert repo.load_matches() == []

    counts = import_universe_excel_bytes(repo, excel_bytes)
    assert counts == {"show_events": 1, "matches": 1, "title_adjustments": 1}

    champions = {c.title_name: c for c in repo.load_current_champions()}
    assert champions["World Heavyweight Championship"].holders == ["Gunther"]
    assert champions["Undisputed WWE Championship"].holders == ["Cody Rhodes"]

    stats = {s.character: s for s in repo.load_roster_stats()}
    assert stats["Cody Rhodes"].wins == 1
    assert stats["Roman Reigns"].losses == 1


def test_csv_zip_export_and_import_round_trip(tmp_path: Path) -> None:
    """Exporting to .zip CSV bundle, resetting, and importing restores full universe state."""
    repo = _make_populated_repo(tmp_path)
    zip_bytes = export_universe_csv_zip_bytes(repo)

    reset_universe(repo)
    counts = import_universe_csv_zip_bytes(repo, zip_bytes)
    assert counts == {"show_events": 1, "matches": 1, "title_adjustments": 1}
    assert len(repo.load_matches()) == 1


def test_invalid_import_does_not_overwrite_existing_universe(tmp_path: Path) -> None:
    """Uploading an unrelated archive raises ValueError without wiping current data."""
    repo = _make_populated_repo(tmp_path)

    bad_zip = io.BytesIO()
    with zipfile.ZipFile(bad_zip, mode="w") as archive:
        archive.writestr("random.csv", pd.DataFrame({"a": [1]}).to_csv(index=False))

    with pytest.raises(ValueError, match="show_events"):
        import_universe_csv_zip_bytes(repo, bad_zip.getvalue())

    assert len(repo.load_matches()) == 1
