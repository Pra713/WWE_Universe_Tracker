"""Page 1: Shows & Matches — view history, start a new show, and add matches."""

import streamlit as st

from wwe_tracker.models import Match, ResultStatus, ShowEvent
from wwe_tracker.services import add_match, start_new_show
from wwe_tracker.storage import BaseRepository
from wwe_tracker.ui.components import (
    format_match_result_badge,
    format_show_header,
    format_team_label,
    today_iso,
    validate_team_selections,
)

RESULT_MODE_OPTIONS = [
    "Blank (Scheduled)",
    "Choose Winner",
    "Draw / No Contest",
]


def render_shows_page(repo: BaseRepository) -> None:
    """Render Page 1: Start New Show, Add Match to Latest Show, and Show History."""
    st.header("Shows & Matches")

    shows_ref = repo.load_shows()
    roster_ref = repo.load_roster()
    match_types_ref = repo.load_match_types()
    titles_ref = repo.load_titles()

    show_events = repo.load_show_events()
    matches = repo.load_matches()

    _render_start_show_section(repo, [s.name for s in shows_ref])
    st.divider()
    _render_add_match_section(
        repo=repo,
        show_events=show_events,
        wrestler_names=[w.character for w in roster_ref],
        match_type_names=[m.name for m in match_types_ref],
        title_names=[t.name for t in titles_ref],
    )
    st.divider()
    _render_show_history_section(show_events, matches)


def _render_start_show_section(repo: BaseRepository, show_names: list[str]) -> None:
    with (
        st.expander("Start a New Show", expanded=False),
        st.form("start_new_show_form", clear_on_submit=True),
    ):
            selected_show = st.selectbox("Select Show", options=show_names)
            show_date = st.text_input("Date (optional)", value=today_iso())
            show_note = st.text_input("Show Note (optional)", value="")
            submitted = st.form_submit_button(
                "Start Show",
                type="primary",
                use_container_width=True,
            )

            if submitted:
                created = start_new_show(
                    repo,
                    show_name=selected_show,
                    date=show_date.strip(),
                    note=show_note.strip(),
                )
                st.success(f"Started #{created.show_order}: {created.show_name}")
                st.rerun()


def _render_add_match_section(
    repo: BaseRepository,
    show_events: list[ShowEvent],
    wrestler_names: list[str],
    match_type_names: list[str],
    title_names: list[str],
) -> None:
    st.subheader("Add Match to Latest Show")
    if not show_events:
        st.info("No shows started yet. Open **Start a New Show** above to create your first show.")
        return

    latest_show = show_events[-1]
    st.caption(f"Adding to: **#{latest_show.show_order} — {latest_show.show_name}**")

    nonce = st.session_state.get("add_match_nonce", 0)
    default_match_idx = match_type_names.index("Normal") if "Normal" in match_type_names else 0

    col_type, col_teams, col_size = st.columns([2, 1, 1])
    with col_type:
        match_type = st.selectbox(
            "Match Type",
            options=match_type_names,
            index=default_match_idx,
            key=f"add_match_type_{nonce}",
        )
    with col_teams:
        num_teams = int(
            st.number_input(
                "Teams",
                min_value=2,
                max_value=10,
                value=2,
                step=1,
                key=f"add_num_teams_{nonce}",
            )
        )
    with col_size:
        wrestlers_per_team = int(
            st.number_input(
                "Per Team",
                min_value=1,
                max_value=6,
                value=1,
                step=1,
                key=f"add_per_team_{nonce}",
            )
        )

    wrestler_options = ["", *wrestler_names]
    teams: list[list[str]] = []
    for team_idx in range(1, num_teams + 1):
        with st.container(border=True):
            st.markdown(f"**Team {team_idx}**")
            team_members: list[str] = []
            for slot_idx in range(1, wrestlers_per_team + 1):
                label = (
                    f"Wrestler {slot_idx}"
                    if wrestlers_per_team > 1
                    else f"Team {team_idx} Wrestler"
                )
                chosen = st.selectbox(
                    label,
                    options=wrestler_options,
                    index=0,
                    format_func=lambda x: "-- Select Wrestler --" if x == "" else x,
                    key=f"add_t{team_idx}_s{slot_idx}_{nonce}",
                )
                team_members.append(chosen)
            teams.append(team_members)

    reward_options = ["", *title_names]
    reward = st.selectbox(
        "Reward (Championship or MitB)",
        options=reward_options,
        index=0,
        format_func=lambda x: "None (Non-Title Match)" if x == "" else x,
        key=f"add_reward_{nonce}",
    )

    result_mode = st.radio(
        "Winner / Result",
        options=RESULT_MODE_OPTIONS,
        index=0,
        horizontal=True,
        key=f"add_result_mode_{nonce}",
    )

    winner_team: int | None = None
    result_status: ResultStatus = "Scheduled"
    if result_mode == "Choose Winner":
        result_status = "Completed"
        team_indices = list(range(1, num_teams + 1))
        winner_team = st.selectbox(
            "Winning Team",
            options=team_indices,
            index=0,
            format_func=lambda idx: format_team_label(idx, teams[idx - 1]),
            key=f"add_winner_team_{nonce}",
        )
    elif result_mode == "Draw / No Contest":
        result_status = "Draw"

    note = st.text_input("Match Note (optional)", value="", key=f"add_note_{nonce}")

    if st.button("Add Match", type="primary", use_container_width=True):
        error_msg = validate_team_selections(teams)
        if error_msg:
            st.error(error_msg)
            return

        created = add_match(
            repo,
            show_event_id=latest_show.show_event_id,
            match_type=match_type,
            num_teams=num_teams,
            wrestlers_per_team=wrestlers_per_team,
            teams=teams,
            reward=reward,
            result_status=result_status,
            winner_team=winner_team,
            note=note.strip(),
        )
        st.session_state["add_match_nonce"] = nonce + 1
        st.success(f"Added match #{created.match_order}: {created.matchup}")
        st.rerun()


def _render_show_history_section(
    show_events: list[ShowEvent],
    matches: list[Match],
) -> None:
    st.subheader("Show & Match History")
    if not show_events:
        st.caption("No historical shows yet.")
        return

    matches_by_show: dict[str, list[Match]] = {}
    for match in matches:
        matches_by_show.setdefault(match.show_event_id, []).append(match)
    for show_matches in matches_by_show.values():
        show_matches.sort(key=lambda m: m.match_order)

    latest_show_id = show_events[-1].show_event_id
    for event in reversed(show_events):
        show_matches = matches_by_show.get(event.show_event_id, [])
        header = format_show_header(event, len(show_matches))
        with st.expander(header, expanded=(event.show_event_id == latest_show_id)):
            if event.note:
                st.caption(f"Show note: {event.note}")
            if not show_matches:
                st.info("No matches logged for this show yet.")
                continue

            for match in show_matches:
                _render_match_card(match)


def _render_match_card(match: Match) -> None:
    with st.container(border=True):
        reward_badge = f" • 🏆 **{match.reward}**" if match.reward else ""
        st.markdown(f"**Match #{match.match_order}:** {match.matchup}")
        st.caption(f"{match.match_type} ({match.num_teams} teams × {match.wrestlers_per_team})"
                   f"{reward_badge}")
        st.write(format_match_result_badge(match))
        if match.note:
            st.caption(f"Note: {match.note}")
