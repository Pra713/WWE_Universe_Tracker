"""Match History table page: full chronological match log with wrestler filtering."""

import streamlit as st

from wwe_tracker.services import build_match_history, filter_match_history
from wwe_tracker.storage import BaseRepository

RESULT_FILTERS = ["All", "Completed", "Scheduled", "Draw"]


def render_history_page(repo: BaseRepository) -> None:
    """Render the tabular Match History page with multi-wrestler filtering."""
    st.header("Match History")

    roster = repo.load_roster()
    show_events = repo.load_show_events()
    matches = repo.load_matches()

    history_rows = build_match_history(show_events=show_events, matches=matches)
    if not history_rows:
        st.info("No matches recorded yet. Add matches on **Shows & Matches** to see them here.")
        return

    roster_names = [wrestler.character for wrestler in roster]
    participant_names = {
        name for row in history_rows for name in row.participants if name not in roster_names
    }
    wrestler_options = [*roster_names, *sorted(participant_names)]

    selected_wrestlers = st.multiselect(
        "Filter by Wrestler(s)",
        options=wrestler_options,
        default=[],
        placeholder="Choose one or more wrestlers...",
        key="history_wrestler_filter",
    )

    match_all_wrestlers = False
    if len(selected_wrestlers) >= 2:
        match_mode = st.radio(
            "When multiple wrestlers are selected",
            options=["Any selected wrestler", "All selected wrestlers (same match)"],
            index=0,
            horizontal=True,
            key="history_wrestler_mode",
        )
        match_all_wrestlers = match_mode == "All selected wrestlers (same match)"

    show_options = ["All", *dict.fromkeys(row.show_name for row in history_rows)]
    col_show, col_result, col_order = st.columns([2, 1, 1])
    with col_show:
        selected_show = st.selectbox(
            "Show",
            options=show_options,
            index=0,
            key="history_table_show",
        )
    with col_result:
        selected_result = st.selectbox(
            "Result",
            options=RESULT_FILTERS,
            index=0,
            key="history_table_result",
        )
    with col_order:
        st.write("")
        newest_first = st.toggle(
            "Newest first",
            value=False,
            key="history_table_newest_first",
        )

    filtered = filter_match_history(
        history_rows,
        wrestlers=selected_wrestlers,
        match_all_wrestlers=match_all_wrestlers,
        show_name=selected_show,
        result_status=selected_result,
        newest_first=newest_first,
    )

    m_cols = st.columns(3)
    m_cols[0].metric("Total Matches", len(history_rows))
    m_cols[1].metric("Showing", len(filtered))
    m_cols[2].metric(
        "Title Matches",
        sum(1 for row in filtered if row.reward),
    )

    if not filtered:
        st.warning("No matches match the current filters.")
        return

    table_data = [row.to_table_row() for row in filtered]
    st.dataframe(
        table_data,
        use_container_width=True,
        hide_index=True,
    )
