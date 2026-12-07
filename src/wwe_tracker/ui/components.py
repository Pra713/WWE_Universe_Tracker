"""Shared UI helpers, formatting utilities, and repository factory."""

import json
import os
from datetime import date
from pathlib import Path
from typing import Any, Literal

import streamlit as st

from wwe_tracker.config import DATA_DIR
from wwe_tracker.models import Match, ResultStatus, ShowEvent
from wwe_tracker.storage import BaseRepository, GoogleSheetsRepository, LocalFileRepository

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
    """Return the configured repository backend (Google Sheets or local CSV)."""
    if data_dir is not None:
        return LocalFileRepository(data_dir=data_dir, file_format="csv")

    env_dir = os.environ.get("WWE_TRACKER_DATA_DIR", "").strip()
    if env_dir:
        return LocalFileRepository(data_dir=Path(env_dir), file_format="csv")

    gsheets_cfg = _read_gsheets_secrets()
    if gsheets_cfg is not None:
        spreadsheet_id, service_account_json = gsheets_cfg
        try:
            return _cached_gsheets_repository(spreadsheet_id, service_account_json)
        except Exception as exc:
            st.error(
                f"Failed to connect to Google Sheets ({type(exc).__name__}: {exc}). "
                "Using Local CSV fallback until resolved."
            )

    return LocalFileRepository(data_dir=DATA_DIR, file_format="csv")


def get_backend_label(repo: BaseRepository) -> str:
    """Return a user-friendly label describing the active storage backend."""
    if isinstance(repo, GoogleSheetsRepository):
        return "Google Drive (Sheets)"
    if isinstance(repo, LocalFileRepository):
        return "Local Excel (.xlsx)" if repo.file_format == "excel" else "Local CSV"
    return type(repo).__name__


def _read_gsheets_secrets() -> tuple[str, str] | None:
    try:
        has_secrets = bool(st.secrets)
    except Exception as exc:
        if "No secrets found" in str(exc) or type(exc).__name__ == "StreamlitSecretNotFoundError":
            return None
        st.error(f"Could not parse .streamlit/secrets.toml ({type(exc).__name__}: {exc})")
        return None

    if not has_secrets:
        return None

    backend = str(st.secrets.get("storage_backend", "local")).strip().lower()
    if backend != "gsheets":
        return None

    try:
        spreadsheet_id = str(st.secrets["gsheets"]["spreadsheet_id"]).strip()
        service_account = dict(st.secrets["gcp_service_account"])
    except KeyError as exc:
        st.error(f"Missing Google Sheets secret key: {exc}. Check .streamlit/secrets.toml.")
        return None

    if not spreadsheet_id or not service_account:
        st.error("Google Sheets spreadsheet_id or gcp_service_account is empty in secrets.toml.")
        return None
    return spreadsheet_id, json.dumps(service_account, sort_keys=True)


@st.cache_resource(show_spinner="Connecting to Google Drive...")
def _cached_gsheets_repository(
    spreadsheet_id: str,
    service_account_json: str,
) -> GoogleSheetsRepository:
    info: dict[str, Any] = json.loads(service_account_json)
    return GoogleSheetsRepository.from_service_account(
        service_account_info=info,
        spreadsheet_id=spreadsheet_id,
        seed_dir=DATA_DIR,
    )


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
