"""Page 3: Roster Statistics — wins, losses, draws, win %, search, and filters."""

import streamlit as st

from wwe_tracker.services import compute_roster_stats, filter_roster_stats
from wwe_tracker.storage import BaseRepository

SORT_OPTIONS = ["Wins", "Win %", "Matches", "Losses", "Name (A-Z)"]


def render_stats_page(repo: BaseRepository) -> None:
    """Render Page 3: Searchable, filterable Roster Statistics leaderboard."""
    st.header("Roster Statistics")

    roster = repo.load_roster()
    matches = repo.load_matches()
    stats = compute_roster_stats(roster=roster, matches=matches)

    active_count = sum(1 for item in stats if item.matches > 0)
    leader = max(stats, key=lambda s: (s.wins, s.win_pct), default=None)
    leader_text = (
        f"{leader.character} ({leader.wins}W)"
        if leader and leader.wins > 0
        else "None yet"
    )

    m_cols = st.columns(3)
    m_cols[0].metric("Roster Size", len(stats))
    m_cols[1].metric("Active Wrestlers", active_count)
    m_cols[2].metric("Most Wins", leader_text)

    st.divider()

    genders = ["All", *sorted({s.gender for s in stats if s.gender})]
    tier_nums = sorted({s.tier for s in stats if s.tier is not None}, reverse=True)
    tiers = ["All", *[str(t) for t in tier_nums]]
    if any(s.tier is None for s in stats):
        tiers.append("Unranked")
    teams = ["All", *sorted({s.team for s in stats if s.team})]

    col_search, col_sort = st.columns([2, 1])
    with col_search:
        search = st.text_input(
            "Search Wrestler",
            placeholder="Type a wrestler name...",
            key="stats_search",
        )
    with col_sort:
        sort_by = st.selectbox("Sort By", options=SORT_OPTIONS, index=0, key="stats_sort")

    col_gender, col_tier = st.columns(2)
    with col_gender:
        gender = st.selectbox("Gender", options=genders, index=0, key="stats_gender")
    with col_tier:
        tier = st.selectbox("Tier", options=tiers, index=0, key="stats_tier")

    col_team, col_active = st.columns([2, 1])
    with col_team:
        team = st.selectbox("Team / Faction", options=teams, index=0, key="stats_team")
    with col_active:
        st.write("")
        active_only = st.toggle("Active only", value=False, key="stats_active_only")

    filtered = filter_roster_stats(
        stats,
        search=search,
        gender=gender,
        tier=tier,
        team=team,
        active_only=active_only,
        sort_by=sort_by,
    )

    st.caption(f"Showing {len(filtered)} of {len(stats)} wrestlers")
    rows = [item.model_dump(by_alias=True) for item in filtered]
    st.dataframe(
        rows,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Win %": st.column_config.NumberColumn("Win %", format="%.1f%%"),
        },
    )
