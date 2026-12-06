"""Page 3 placeholder (implemented in Step 6)."""

import streamlit as st

from wwe_tracker.services import compute_roster_stats
from wwe_tracker.storage import BaseRepository


def render_stats_page(repo: BaseRepository) -> None:
    """Render a simple Roster Statistics preview until Step 6."""
    st.header("Roster Statistics")
    st.info("Search, gender/tier/team filters, and detailed leaderboard arrive in Step 6.")
    stats = compute_roster_stats(roster=repo.load_roster(), matches=repo.load_matches())
    rows = [stat.model_dump(by_alias=True) for stat in stats]
    st.dataframe(rows, use_container_width=True, hide_index=True)
