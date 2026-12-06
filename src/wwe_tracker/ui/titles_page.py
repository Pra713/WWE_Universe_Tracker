"""Page 2 placeholder (implemented in Step 6)."""

import streamlit as st

from wwe_tracker.services import compute_current_champions
from wwe_tracker.storage import BaseRepository


def render_titles_page(repo: BaseRepository) -> None:
    """Render a read-only preview of Championships & MitB until Step 6."""
    st.header("Championships & MitB")
    st.info("Full editing, initial champions, vacate, and cash-in controls arrive in Step 6.")
    records = compute_current_champions(
        titles=repo.load_titles(),
        show_events=repo.load_show_events(),
        matches=repo.load_matches(),
        title_adjustments=repo.load_title_adjustments(),
    )
    for record in records:
        holder_text = ", ".join(record.holders) if record.holders else "Vacant"
        with st.container(border=True):
            st.markdown(f"**{record.title_name}** ({record.category})")
            st.write(f"Current Holder: **{holder_text}**")
