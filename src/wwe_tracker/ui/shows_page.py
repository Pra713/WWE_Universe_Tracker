"""Page 1: Shows & Matches — view history, start shows, and add/edit/reorder matches."""

from dataclasses import dataclass

import streamlit as st

from wwe_tracker.models import Match, ResultStatus, ShowEvent
from wwe_tracker.services import (
    add_match,
    delete_match,
    delete_show_event,
    move_match,
    start_new_show,
    update_match,
)
from wwe_tracker.storage import BaseRepository
from wwe_tracker.ui.components import (
    RESULT_MODE_OPTIONS,
    format_match_result_badge,
    format_show_header,
    format_team_label,
    move_button_state,
    render_flash,
    result_status_to_mode,
    set_flash,
    today_iso,
    validate_team_selections,
)


@dataclass
class _MatchFormValues:
    show_event_id: str
    match_type: str
    num_teams: int
    wrestlers_per_team: int
    teams: list[list[str]]
    reward: str
    result_status: ResultStatus
    winner_team: int | None
    note: str


@dataclass(frozen=True)
class _ReferenceLists:
    shows: list[str]
    wrestlers: list[str]
    match_types: list[str]
    titles: list[str]


def render_shows_page(repo: BaseRepository) -> None:
    """Render Page 1: Start New Show, Add Match, and editable Show & Match History."""
    st.header("Shows & Matches")

    refs = _ReferenceLists(
        shows=[s.name for s in repo.load_shows()],
        wrestlers=[w.character for w in repo.load_roster()],
        match_types=[m.name for m in repo.load_match_types()],
        titles=[t.name for t in repo.load_titles()],
    )
    show_events = repo.load_show_events()
    matches = repo.load_matches()

    _render_start_show_section(repo, refs.shows)
    st.divider()
    _render_add_match_section(repo=repo, show_events=show_events, refs=refs)
    st.divider()
    _render_show_history_section(
        repo=repo,
        show_events=show_events,
        matches=matches,
        refs=refs,
    )


def _render_start_show_section(repo: BaseRepository, show_names: list[str]) -> None:
    render_flash("shows_start_flash")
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
            set_flash(
                f"Started #{created.show_order}: {created.show_name}",
                key="shows_start_flash",
            )
            st.rerun()


def _render_add_match_section(
    repo: BaseRepository,
    show_events: list[ShowEvent],
    refs: _ReferenceLists,
) -> None:
    st.subheader("Add Match")
    render_flash("shows_add_match_flash")
    if not show_events:
        st.info("No shows started yet. Open **Start a New Show** above to create your first show.")
        return

    nonce = st.session_state.get("add_match_nonce", 0)
    latest_show = show_events[-1]

    values = _render_match_fields(
        key_prefix=f"add_{nonce}",
        show_events=show_events,
        refs=refs,
        default_show_id=latest_show.show_event_id,
        allow_show_select=True,
    )

    if st.button("Add Match", type="primary", use_container_width=True, key=f"add_btn_{nonce}"):
        created = _submit_new_match(repo, values.show_event_id, values)
        if created is not None:
            st.session_state["add_match_nonce"] = nonce + 1
            set_flash(
                f"Added match #{created.match_order}: {created.matchup}",
                key="shows_add_match_flash",
            )
            st.rerun()


def _submit_new_match(
    repo: BaseRepository,
    show_event_id: str,
    values: _MatchFormValues,
) -> Match | None:
    error_msg = validate_team_selections(values.teams)
    if error_msg:
        st.error(error_msg)
        return None
    return add_match(
        repo,
        show_event_id=show_event_id,
        match_type=values.match_type,
        num_teams=values.num_teams,
        wrestlers_per_team=values.wrestlers_per_team,
        teams=values.teams,
        reward=values.reward,
        result_status=values.result_status,
        winner_team=values.winner_team,
        note=values.note,
    )


def _render_match_fields(
    *,
    key_prefix: str,
    show_events: list[ShowEvent],
    refs: _ReferenceLists,
    default_show_id: str,
    allow_show_select: bool,
    initial_match: Match | None = None,
) -> _MatchFormValues:
    selected_show_id = default_show_id
    if allow_show_select:
        ordered_desc = list(reversed(show_events))
        show_ids = [event.show_event_id for event in ordered_desc]
        show_labels = {
            event.show_event_id: f"#{event.show_order} — {event.show_name}"
            for event in ordered_desc
        }
        default_show_idx = show_ids.index(default_show_id) if default_show_id in show_ids else 0
        selected_show_id = st.selectbox(
            "Show",
            options=show_ids,
            index=default_show_idx,
            format_func=lambda sid: show_labels[sid],
            key=f"{key_prefix}_show",
        )

    default_match_type = initial_match.match_type if initial_match else "Normal"
    match_type_idx = (
        refs.match_types.index(default_match_type)
        if default_match_type in refs.match_types
        else 0
    )
    default_num_teams = initial_match.num_teams if initial_match else 2
    default_per_team = initial_match.wrestlers_per_team if initial_match else 1

    col_type, col_teams, col_size = st.columns([2, 1, 1])
    with col_type:
        match_type = st.selectbox(
            "Match Type",
            options=refs.match_types,
            index=match_type_idx,
            key=f"{key_prefix}_type",
        )
    with col_teams:
        num_teams = int(
            st.number_input(
                "Teams",
                min_value=2,
                max_value=10,
                value=default_num_teams,
                step=1,
                key=f"{key_prefix}_teams",
            )
        )
    with col_size:
        wrestlers_per_team = int(
            st.number_input(
                "Per Team",
                min_value=1,
                max_value=6,
                value=default_per_team,
                step=1,
                key=f"{key_prefix}_size",
            )
        )

    wrestler_options = ["", *refs.wrestlers]
    initial_teams = initial_match.teams if initial_match else []
    teams: list[list[str]] = []
    for team_idx in range(1, num_teams + 1):
        with st.container(border=True):
            st.markdown(f"**Team {team_idx}**")
            team_members: list[str] = []
            existing_team = initial_teams[team_idx - 1] if team_idx - 1 < len(initial_teams) else []
            for slot_idx in range(1, wrestlers_per_team + 1):
                label = (
                    f"Wrestler {slot_idx}"
                    if wrestlers_per_team > 1
                    else f"Team {team_idx} Wrestler"
                )
                default_member = (
                    existing_team[slot_idx - 1] if slot_idx - 1 < len(existing_team) else ""
                )
                slot_options = (
                    wrestler_options
                    if not default_member or default_member in wrestler_options
                    else [default_member, *wrestler_options]
                )
                default_idx = slot_options.index(default_member) if default_member else 0
                chosen = st.selectbox(
                    label,
                    options=slot_options,
                    index=default_idx,
                    format_func=lambda x: "-- Select Wrestler --" if x == "" else x,
                    key=f"{key_prefix}_t{team_idx}_s{slot_idx}",
                )
                team_members.append(chosen)
            teams.append(team_members)

    default_reward = initial_match.reward if initial_match else ""
    reward_options = ["", *refs.titles]
    if default_reward and default_reward not in reward_options:
        reward_options.append(default_reward)
    reward_idx = reward_options.index(default_reward) if default_reward else 0
    reward = st.selectbox(
        "Reward (Championship or MitB)",
        options=reward_options,
        index=reward_idx,
        format_func=lambda x: "None (Non-Title Match)" if x == "" else x,
        key=f"{key_prefix}_reward",
    )

    default_mode = (
        result_status_to_mode(initial_match.result_status)
        if initial_match
        else "Blank (Scheduled)"
    )
    result_mode = st.radio(
        "Winner / Result",
        options=RESULT_MODE_OPTIONS,
        index=RESULT_MODE_OPTIONS.index(default_mode),
        horizontal=True,
        key=f"{key_prefix}_mode",
    )

    winner_team: int | None = None
    result_status: ResultStatus = "Scheduled"
    if result_mode == "Choose Winner":
        result_status = "Completed"
        team_indices = list(range(1, num_teams + 1))
        default_winner = (
            initial_match.winner_team
            if initial_match and initial_match.winner_team in team_indices
            else 1
        )
        winner_team = st.selectbox(
            "Winning Team",
            options=team_indices,
            index=team_indices.index(default_winner),
            format_func=lambda idx: format_team_label(idx, teams[idx - 1]),
            key=f"{key_prefix}_winner",
        )
    elif result_mode == "Draw / No Contest":
        result_status = "Draw"

    note = st.text_input(
        "Match Note (optional)",
        value=initial_match.note if initial_match else "",
        key=f"{key_prefix}_note",
    )

    return _MatchFormValues(
        show_event_id=selected_show_id,
        match_type=match_type,
        num_teams=num_teams,
        wrestlers_per_team=wrestlers_per_team,
        teams=teams,
        reward=reward,
        result_status=result_status,
        winner_team=winner_team,
        note=note.strip(),
    )


def _render_show_history_section(
    repo: BaseRepository,
    show_events: list[ShowEvent],
    matches: list[Match],
    refs: _ReferenceLists,
) -> None:
    st.subheader("Show & Match History")
    if not show_events:
        st.caption("No historical shows yet.")
        return

    newest_first = st.toggle("Newest show first", value=False, key="history_newest_first")

    matches_by_show: dict[str, list[Match]] = {}
    for match in matches:
        matches_by_show.setdefault(match.show_event_id, []).append(match)
    for show_matches in matches_by_show.values():
        show_matches.sort(key=lambda m: m.match_order)

    total_shows = len(show_events)
    show_indices = (
        list(range(total_shows - 1, -1, -1)) if newest_first else list(range(total_shows))
    )
    latest_show_id = show_events[-1].show_event_id

    for show_idx in show_indices:
        event = show_events[show_idx]
        show_matches = matches_by_show.get(event.show_event_id, [])
        header = format_show_header(event, len(show_matches))
        is_expanded = (
            event.show_event_id == latest_show_id
            or st.session_state.get("inline_add_show_id") == event.show_event_id
            or any(
                m.match_id == st.session_state.get("editing_match_id") for m in show_matches
            )
        )

        with st.expander(header, expanded=is_expanded):
            if event.note:
                st.caption(f"Show note: {event.note}")

            if not show_matches:
                st.info("No matches logged for this show yet.")
                _render_empty_show_actions(repo, event)
            else:
                for match_idx, match in enumerate(show_matches):
                    _render_match_card(
                        repo=repo,
                        match=match,
                        show_events=show_events,
                        show_idx=show_idx,
                        match_idx=match_idx,
                        total_matches=len(show_matches),
                        refs=refs,
                    )

            _render_inline_add_for_show(repo, event, show_events, refs)


def _render_empty_show_actions(repo: BaseRepository, event: ShowEvent) -> None:
    if st.button("🗑️ Delete Empty Show", key=f"del_show_{event.show_event_id}"):
        delete_show_event(repo, event.show_event_id)
        st.rerun()


def _render_inline_add_for_show(
    repo: BaseRepository,
    event: ShowEvent,
    show_events: list[ShowEvent],
    refs: _ReferenceLists,
) -> None:
    active_show_id = st.session_state.get("inline_add_show_id")
    if active_show_id != event.show_event_id:
        if st.button(
            "➕ Add Match to This Show",
            key=f"open_inline_add_{event.show_event_id}",
            use_container_width=True,
        ):
            st.session_state["inline_add_show_id"] = event.show_event_id
            st.rerun()
        return

    with st.container(border=True):
        st.markdown(f"**Add Match to #{event.show_order} — {event.show_name}**")
        values = _render_match_fields(
            key_prefix=f"inline_add_{event.show_event_id}",
            show_events=show_events,
            refs=refs,
            default_show_id=event.show_event_id,
            allow_show_select=False,
        )
        col_save, col_cancel = st.columns(2)
        with col_save:
            if st.button(
                "Save Match",
                type="primary",
                key=f"save_inline_{event.show_event_id}",
                use_container_width=True,
            ):
                created = _submit_new_match(repo, event.show_event_id, values)
                if created is not None:
                    st.session_state["inline_add_show_id"] = None
                    st.rerun()
        with col_cancel:
            if st.button(
                "Cancel",
                key=f"cancel_inline_{event.show_event_id}",
                use_container_width=True,
            ):
                st.session_state["inline_add_show_id"] = None
                st.rerun()


def _render_match_card(
    *,
    repo: BaseRepository,
    match: Match,
    show_events: list[ShowEvent],
    show_idx: int,
    match_idx: int,
    total_matches: int,
    refs: _ReferenceLists,
) -> None:
    if st.session_state.get("editing_match_id") == match.match_id:
        _render_edit_match_form(repo, match, show_events, refs)
        return

    with st.container(border=True):
        reward_badge = f" • 🏆 **{match.reward}**" if match.reward else ""
        team_sizes = "v".join(str(len(team)) for team in match.teams)
        size_label = team_sizes or f"{match.num_teams} teams × {match.wrestlers_per_team}"
        st.markdown(f"**Match #{match.match_order}:** {match.matchup}")
        st.caption(f"{match.match_type} ({size_label}){reward_badge}")
        st.write(format_match_result_badge(match))
        if match.note:
            st.caption(f"Note: {match.note}")

        up_label, up_disabled, down_label, down_disabled = move_button_state(
            show_idx=show_idx,
            total_shows=len(show_events),
            match_idx=match_idx,
            total_matches=total_matches,
        )

        col_up, col_down, col_edit, col_del = st.columns(4)
        with col_up:
            if st.button(
                up_label,
                key=f"up_{match.match_id}",
                disabled=up_disabled,
                use_container_width=True,
            ):
                move_match(repo, match.match_id, "up")
                st.rerun()
        with col_down:
            if st.button(
                down_label,
                key=f"down_{match.match_id}",
                disabled=down_disabled,
                use_container_width=True,
            ):
                move_match(repo, match.match_id, "down")
                st.rerun()
        with col_edit:
            if st.button(
                "✏️ Edit",
                key=f"edit_{match.match_id}",
                use_container_width=True,
            ):
                st.session_state["editing_match_id"] = match.match_id
                st.session_state["confirm_delete_match_id"] = None
                st.rerun()
        with col_del:
            if st.button(
                "🗑️ Delete",
                key=f"del_{match.match_id}",
                use_container_width=True,
            ):
                st.session_state["confirm_delete_match_id"] = match.match_id
                st.rerun()

        if st.session_state.get("confirm_delete_match_id") == match.match_id:
            st.warning(f"Delete Match #{match.match_order} ({match.matchup})?")
            col_confirm, col_abort = st.columns(2)
            with col_confirm:
                if st.button(
                    "Confirm Delete",
                    type="primary",
                    key=f"confirm_del_{match.match_id}",
                    use_container_width=True,
                ):
                    delete_match(repo, match.match_id)
                    st.session_state["confirm_delete_match_id"] = None
                    st.rerun()
            with col_abort:
                if st.button(
                    "Cancel",
                    key=f"cancel_del_{match.match_id}",
                    use_container_width=True,
                ):
                    st.session_state["confirm_delete_match_id"] = None
                    st.rerun()


def _render_edit_match_form(
    repo: BaseRepository,
    match: Match,
    show_events: list[ShowEvent],
    refs: _ReferenceLists,
) -> None:
    with st.container(border=True):
        st.markdown(f"**Editing Match #{match.match_order}**")
        values = _render_match_fields(
            key_prefix=f"edit_{match.match_id}",
            show_events=show_events,
            refs=refs,
            default_show_id=match.show_event_id,
            allow_show_select=True,
            initial_match=match,
        )

        col_save, col_cancel = st.columns(2)
        with col_save:
            if st.button(
                "Save Changes",
                type="primary",
                key=f"save_edit_{match.match_id}",
                use_container_width=True,
            ):
                error_msg = validate_team_selections(values.teams)
                if error_msg:
                    st.error(error_msg)
                    return

                update_match(
                    repo,
                    match.match_id,
                    show_event_id=values.show_event_id,
                    match_type=values.match_type,
                    num_teams=values.num_teams,
                    wrestlers_per_team=values.wrestlers_per_team,
                    teams=values.teams,
                    reward=values.reward,
                    result_status=values.result_status,
                    winner_team=values.winner_team,
                    clear_winner=(values.winner_team is None),
                    note=values.note,
                )
                st.session_state["editing_match_id"] = None
                st.rerun()
        with col_cancel:
            if st.button(
                "Cancel",
                key=f"cancel_edit_{match.match_id}",
                use_container_width=True,
            ):
                st.session_state["editing_match_id"] = None
                st.rerun()
