"""Streamlit entry point for the WWE Universe Tracker."""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from wwe_tracker import __version__  # noqa: E402
from wwe_tracker.config import DATA_DIR, REFERENCE_FILES  # noqa: E402


def main() -> None:
    """Render the Step 1 setup verification page."""
    st.set_page_config(
        page_title="WWE Universe Tracker",
        page_icon="🏆",
        layout="centered",
    )
    st.title("WWE Universe Tracker")
    st.caption(f"v{__version__} — Step 1 Environment & Data Check")

    counts: dict[str, int] = {}
    for table_name, filename in REFERENCE_FILES.items():
        file_path = DATA_DIR / filename
        df = pd.read_csv(file_path)
        counts[table_name] = len(df)

    cols = st.columns(4)
    cols[0].metric("Roster", counts["roster"])
    cols[1].metric("Shows", counts["shows"])
    cols[2].metric("Match Types", counts["match_types"])
    cols[3].metric("Titles & MitB", counts["titles"])

    st.success("Project setup and reference data verified. Ready for Step 2!")


if __name__ == "__main__":
    main()
