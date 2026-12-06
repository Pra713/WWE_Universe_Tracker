"""Smoke tests verifying project setup and reference CSV integrity."""

import pandas as pd

from wwe_tracker import __version__
from wwe_tracker.config import DATA_DIR, REFERENCE_FILES


def test_package_version_defined() -> None:
    """Package exposes a semantic version string."""
    assert __version__ == "0.1.0"


def test_reference_csvs_exist_and_have_expected_headers() -> None:
    """All four reference CSV files exist, are non-empty, and match agreed headers."""
    expected_headers = {
        "roster": [
            "Character",
            "Gender",
            "Team",
            "Team Type",
            "Priority",
            "Play as",
            "Play Against",
            "Familiarity",
            "Tier",
            "Note",
            "Variant",
            "Source",
        ],
        "shows": ["Shows"],
        "match_types": ["match_types"],
        "titles": ["Titles"],
    }

    for key, filename in REFERENCE_FILES.items():
        path = DATA_DIR / filename
        assert path.exists(), f"Missing reference file: {path}"
        df = pd.read_csv(path)
        assert not df.empty, f"Reference file is empty: {path}"
        assert list(df.columns) == expected_headers[key]
