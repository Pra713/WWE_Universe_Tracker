"""Shared UI helpers, formatting utilities, and repository factory."""

import os
from datetime import date
from pathlib import Path
from typing import Literal

import streamlit as st

from wwe_tracker.config import DATA_DIR
from wwe_tracker.models import Match, ResultStatus, ShowEvent
from wwe_tracker.storage import BaseRepository, LocalFileRepository

RESULT_MODE_OPTIONS = [
    "Blank (Scheduled)",
    "Choose Winner",
    "Draw / No Contest",
]

_STATUS_TO_MODE: dict[ResultStatus, str] = {
    "Scheduled": "Blank (Scheduled)",
    "Completed": "Choose Winner",
    "Draw": "Draw / No Contest",
}


def get_repository(data_dir: Path | None = None) -> BaseRepository:
    """Return the configured repository backend for the current session."""
    if data_dir is not None:
        resolved_dir = data_dir
    else:
        env_dir = os.environ.get("WWE_TRACKER_DATA_DIR", "").strip()
        resolved_dir = Path(env_dir) if env_dir else DATA_DIR
    return LocalFileRepository(data_dir=resolved_dir, file_format="csv")


def set_flash(
    message: str,
    *,
    key: str = "app_flash",
    level: Literal["success", "info", "warning", "error"] = "success",
) -> None:
    """Store a one-shot feedback banner in session_state so it survives st.rerun()."""
    st.session_state[key] = (level, message)


def render_flash(key: str = "app_flash") -> None:
    """Render and clear any pending one-shot feedback banner for the given key."""
    payload = st.session_state.pop(key, None)
    if not payload:
        return
    level, message = payload
    if level == "error":
        st.error(message)
    elif level == "warning":
        st.warning(message)
    elif level == "info":
        st.info(message)
    else:
        st.success(message)


def today_iso() -> str:
    """Return today's date as YYYY-MM-DD."""
    return date.today().isoformat()


def format_show_header(event: ShowEvent, match_count: int) -> str:
    """Format a compact show expander header for desktop and mobile."""
    date_part = f" • {event.date}" if event.date else ""
    plural = "match" if match_count == 1 else "matches"
    return f"#{event.show_order} — {event.show_name}{date_part} ({match_count} {plural})"


def format_team_label(team_index: int, members: list[str]) -> str:
    """Format a team option label for winner selection."""
    selected = [member for member in members if member]
    names = " & ".join(selected) if selected else "Unassigned"
    return f"Team {team_index}: {names}"


def format_match_result_badge(match: Match) -> str:
    """Format the 3-state match outcome for display."""
    if match.result_status == "Completed":
        winners = match.winners or f"Team {match.winner_team}"
        return f"Winner: {winners}"
    if match.result_status == "Draw":
        return "Result: Draw / No Contest"
    return "Status: Scheduled (Winner Blank)"


def result_status_to_mode(status: ResultStatus) -> str:
    """Map domain ResultStatus to UI radio option label."""
    return _STATUS_TO_MODE.get(status, "Blank (Scheduled)")


def move_button_state(
    show_idx: int,
    total_shows: int,
    match_idx: int,
    total_matches: int,
) -> tuple[str, bool, str, bool]:
    """Return (up_label, up_disabled, down_label, down_disabled) for match ordering."""
    at_first_match = match_idx == 0
    at_last_match = match_idx == total_matches - 1

    up_label = "⬆️ Prev Show" if at_first_match and show_idx > 0 else "⬆️ Up"
    up_disabled = show_idx == 0 and at_first_match

    down_label = (
        "⬇️ Next Show" if at_last_match and show_idx < total_shows - 1 else "⬇️ Down"
    )
    down_disabled = show_idx == total_shows - 1 and at_last_match

    return up_label, up_disabled, down_label, down_disabled


def validate_team_selections(teams: list[list[str]]) -> str | None:
    """Ensure every team has at least one wrestler and no wrestler is duplicated."""
    seen: set[str] = set()
    for team_idx, team in enumerate(teams, start=1):
        selected = [member for member in team if member]
        if not selected:
            return f"Please select at least one wrestler for Team {team_idx}."
        for member in selected:
            if member in seen:
                return f"'{member}' is selected more than once in this match."
            seen.add(member)
    return None
