"""Show event and match management service, including within- and cross-show reordering."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from wwe_tracker.models import Match, ResultStatus, ShowEvent
from wwe_tracker.services.sync_service import sync_derived_tables
from wwe_tracker.storage.base import BaseRepository


def start_new_show(
    repo: BaseRepository,
    show_name: str,
    date: str = "",
    note: str = "",
) -> ShowEvent:
    """Create and persist a new ShowEvent at the end of the universe timeline."""
    events = repo.load_show_events()
    next_order = max((event.show_order for event in events), default=0) + 1
    new_event = ShowEvent(
        show_order=next_order,
        show_name=show_name,
        date=date,
        note=note,
    )
    events.append(new_event)
    repo.save_show_events(events)
    return new_event


def delete_show_event(
    repo: BaseRepository,
    show_event_id: str,
    *,
    delete_matches: bool = False,
) -> None:
    """Delete a show event (optionally cascading its matches) and renumber show orders."""
    events = repo.load_show_events()
    target_idx = next(
        (idx for idx, event in enumerate(events) if event.show_event_id == show_event_id),
        None,
    )
    if target_idx is None:
        raise ValueError(f"Show Event ID '{show_event_id}' not found")

    matches = repo.load_matches()
    has_matches = any(match.show_event_id == show_event_id for match in matches)
    if has_matches and not delete_matches:
        raise ValueError("Cannot delete a show that still has matches")

    previous_show_id = events[target_idx - 1].show_event_id if target_idx > 0 else ""
    remaining_events = [event for event in events if event.show_event_id != show_event_id]
    renumbered_events = [
        event.model_copy(update={"show_order": idx + 1})
        for idx, event in enumerate(remaining_events)
    ]
    repo.save_show_events(renumbered_events)

    if has_matches:
        remaining_matches = [m for m in matches if m.show_event_id != show_event_id]
        repo.save_matches(remaining_matches)

    adjustments = repo.load_title_adjustments()
    updated_adjustments = [
        adj.model_copy(update={"after_show_event_id": previous_show_id})
        if adj.after_show_event_id == show_event_id
        else adj
        for adj in adjustments
    ]
    if updated_adjustments != adjustments:
        repo.save_title_adjustments(updated_adjustments)

    sync_derived_tables(repo)


def add_match(
    repo: BaseRepository,
    *,
    show_event_id: str | None = None,
    match_type: str = "Normal",
    num_teams: int = 2,
    wrestlers_per_team: int = 1,
    teams: Sequence[Sequence[str]] = (),
    reward: str = "",
    result_status: ResultStatus = "Scheduled",
    winner_team: int | None = None,
    note: str = "",
) -> Match:
    """Add a new match to the latest show (or a specified show) and sync derived tables."""
    events = repo.load_show_events()
    if not events:
        raise ValueError("Start a show before adding a match")

    target_show_id = show_event_id or events[-1].show_event_id
    if target_show_id not in {event.show_event_id for event in events}:
        raise ValueError(f"Unknown Show Event ID: '{target_show_id}'")

    clean_teams = _normalize_teams(teams)
    _validate_unique_participants(clean_teams)

    matches = repo.load_matches()
    next_order = (
        max(
            (match.match_order for match in matches if match.show_event_id == target_show_id),
            default=0,
        )
        + 1
    )

    new_match = Match(
        show_event_id=target_show_id,
        match_order=next_order,
        match_type=match_type,
        num_teams=num_teams,
        wrestlers_per_team=wrestlers_per_team,
        teams=clean_teams,
        reward=reward,
        result_status=result_status,
        winner_team=winner_team,
        note=note,
    )
    matches.append(new_match)
    repo.save_matches(_renumber_matches(events, matches))
    sync_derived_tables(repo)
    return new_match


def update_match(
    repo: BaseRepository,
    match_id: str,
    *,
    show_event_id: str | None = None,
    match_type: str | None = None,
    num_teams: int | None = None,
    wrestlers_per_team: int | None = None,
    teams: Sequence[Sequence[str]] | None = None,
    reward: str | None = None,
    result_status: ResultStatus | None = None,
    winner_team: int | None = None,
    clear_winner: bool = False,
    note: str | None = None,
) -> Match:
    """Update an existing match, renumber if moved across shows, and sync derived tables."""
    events = repo.load_show_events()
    known_show_ids = {event.show_event_id for event in events}
    matches = repo.load_matches()

    target_idx = next((idx for idx, m in enumerate(matches) if m.match_id == match_id), None)
    if target_idx is None:
        raise ValueError(f"Match ID '{match_id}' not found")

    existing = matches[target_idx]
    resolved_show_id = show_event_id if show_event_id is not None else existing.show_event_id
    if resolved_show_id not in known_show_ids:
        raise ValueError(f"Unknown Show Event ID: '{resolved_show_id}'")

    resolved_teams = _normalize_teams(teams) if teams is not None else existing.teams
    _validate_unique_participants(resolved_teams)

    resolved_status = result_status if result_status is not None else existing.result_status
    if clear_winner or resolved_status in ("Scheduled", "Draw"):
        resolved_winner = None
    elif winner_team is not None:
        resolved_winner = winner_team
    else:
        resolved_winner = existing.winner_team

    resolved_order = existing.match_order
    if resolved_show_id != existing.show_event_id:
        resolved_order = (
            max((m.match_order for m in matches if m.show_event_id == resolved_show_id), default=0)
            + 1
        )

    updated_match = Match(
        match_id=existing.match_id,
        show_event_id=resolved_show_id,
        match_order=resolved_order,
        match_type=match_type if match_type is not None else existing.match_type,
        num_teams=num_teams if num_teams is not None else existing.num_teams,
        wrestlers_per_team=(
            wrestlers_per_team if wrestlers_per_team is not None else existing.wrestlers_per_team
        ),
        teams=resolved_teams,
        matchup="",
        reward=reward if reward is not None else existing.reward,
        result_status=resolved_status,
        winner_team=resolved_winner,
        winners="",
        note=note if note is not None else existing.note,
    )

    matches[target_idx] = updated_match
    normalized = _renumber_matches(events, matches)
    repo.save_matches(normalized)
    sync_derived_tables(repo)
    return next(m for m in normalized if m.match_id == match_id)


def delete_match(repo: BaseRepository, match_id: str) -> None:
    """Remove a match, close match_order gaps, and recompute derived tables."""
    events = repo.load_show_events()
    matches = repo.load_matches()
    remaining = [match for match in matches if match.match_id != match_id]
    if len(remaining) == len(matches):
        raise ValueError(f"Match ID '{match_id}' not found")

    repo.save_matches(_renumber_matches(events, remaining))
    sync_derived_tables(repo)


def move_match(
    repo: BaseRepository,
    match_id: str,
    direction: Literal["up", "down"],
) -> bool:
    """Move a match up or down within its show, or across into an adjacent show."""
    events = repo.load_show_events()
    matches = repo.load_matches()

    grouped = _group_matches_by_show(events, matches)
    show_ids = [event.show_event_id for event in events]

    location = _locate_match(grouped, show_ids, match_id)
    if location is None:
        raise ValueError(f"Match ID '{match_id}' not found")
    show_idx, match_idx = location
    current_show_id = show_ids[show_idx]
    current_list = grouped[current_show_id]

    if direction == "up":
        if match_idx > 0:
            current_list[match_idx - 1], current_list[match_idx] = (
                current_list[match_idx],
                current_list[match_idx - 1],
            )
        elif show_idx > 0:
            moved = current_list.pop(match_idx)
            prev_show_id = show_ids[show_idx - 1]
            moved = moved.model_copy(update={"show_event_id": prev_show_id})
            grouped[prev_show_id].append(moved)
        else:
            return False
    else:
        if match_idx < len(current_list) - 1:
            current_list[match_idx + 1], current_list[match_idx] = (
                current_list[match_idx],
                current_list[match_idx + 1],
            )
        elif show_idx < len(show_ids) - 1:
            moved = current_list.pop(match_idx)
            next_show_id = show_ids[show_idx + 1]
            moved = moved.model_copy(update={"show_event_id": next_show_id})
            grouped[next_show_id].insert(0, moved)
        else:
            return False

    flattened = _flatten_and_renumber(grouped, show_ids)
    repo.save_matches(flattened)
    sync_derived_tables(repo)
    return True


def move_match_to_show(
    repo: BaseRepository,
    match_id: str,
    target_show_event_id: str,
    position: Literal["start", "end"] = "end",
) -> Match:
    """Move a match directly to the start or end of any show event."""
    events = repo.load_show_events()
    show_ids = [event.show_event_id for event in events]
    if target_show_event_id not in show_ids:
        raise ValueError(f"Unknown Show Event ID: '{target_show_event_id}'")

    matches = repo.load_matches()
    grouped = _group_matches_by_show(events, matches)
    location = _locate_match(grouped, show_ids, match_id)
    if location is None:
        raise ValueError(f"Match ID '{match_id}' not found")

    show_idx, match_idx = location
    source_show_id = show_ids[show_idx]
    moved = grouped[source_show_id].pop(match_idx)
    moved = moved.model_copy(update={"show_event_id": target_show_event_id})

    if position == "start":
        grouped[target_show_event_id].insert(0, moved)
    else:
        grouped[target_show_event_id].append(moved)

    flattened = _flatten_and_renumber(grouped, show_ids)
    repo.save_matches(flattened)
    sync_derived_tables(repo)
    return next(match for match in flattened if match.match_id == match_id)


@dataclass(frozen=True)
class MatchHistoryRow:
    """Flattened chronological match entry enriched with parent show details."""

    show_order: int
    show_name: str
    date: str
    show_note: str
    match_order: int
    match_type: str
    format_label: str
    num_teams: int
    wrestlers_per_team: int
    matchup: str
    reward: str
    result_status: ResultStatus
    winners: str
    note: str
    participants: tuple[str, ...]

    def to_table_row(self) -> dict[str, object]:
        """Convert row to display-ready dictionary for tabular rendering."""
        return {
            "Show #": self.show_order,
            "Show": self.show_name,
            "Date": self.date,
            "Match #": self.match_order,
            "Match Type": self.match_type,
            "Format": self.format_label,
            "Teams": self.num_teams,
            "Per Team": self.wrestlers_per_team,
            "Matchup": self.matchup,
            "Reward": self.reward,
            "Result": self.result_status,
            "Winner(s)": self.winners,
            "Note": self.note,
            "Show Note": self.show_note,
        }


def build_match_history(
    show_events: Sequence[ShowEvent],
    matches: Sequence[Match],
) -> list[MatchHistoryRow]:
    """Build a chronological list of all matches from start to end."""
    ordered_shows = sorted(show_events, key=lambda event: event.show_order)
    grouped = _group_matches_by_show(ordered_shows, matches)

    history: list[MatchHistoryRow] = []
    for event in ordered_shows:
        for match in grouped.get(event.show_event_id, []):
            participants = tuple(member for team in match.teams for member in team if member)
            team_sizes = "v".join(str(len(team)) for team in match.teams if team)
            format_label = team_sizes or f"{match.num_teams}x{match.wrestlers_per_team}"
            history.append(
                MatchHistoryRow(
                    show_order=event.show_order,
                    show_name=event.show_name,
                    date=event.date,
                    show_note=event.note,
                    match_order=match.match_order,
                    match_type=match.match_type,
                    format_label=format_label,
                    num_teams=match.num_teams,
                    wrestlers_per_team=match.wrestlers_per_team,
                    matchup=match.matchup,
                    reward=match.reward,
                    result_status=match.result_status,
                    winners=match.winners,
                    note=match.note,
                    participants=participants,
                )
            )
    return history


def filter_match_history(
    rows: Sequence[MatchHistoryRow],
    *,
    wrestlers: Sequence[str] = (),
    match_all_wrestlers: bool = False,
    show_name: str = "All",
    result_status: str = "All",
    newest_first: bool = False,
) -> list[MatchHistoryRow]:
    """Filter chronological match history by wrestlers, show, result, and order."""
    selected_wrestlers = {name for name in wrestlers if name}
    filtered: list[MatchHistoryRow] = []

    for row in rows:
        if selected_wrestlers:
            participant_set = set(row.participants)
            if match_all_wrestlers:
                if not selected_wrestlers.issubset(participant_set):
                    continue
            elif not selected_wrestlers.intersection(participant_set):
                continue

        if show_name != "All" and row.show_name != show_name:
            continue
        if result_status != "All" and row.result_status != result_status:
            continue

        filtered.append(row)

    if newest_first:
        filtered.reverse()
    return filtered


def _normalize_teams(teams: Sequence[Sequence[str]]) -> list[list[str]]:
    return [[member.strip() for member in team if member.strip()] for team in teams]


def _validate_unique_participants(teams: Sequence[Sequence[str]]) -> None:
    seen: set[str] = set()
    for team in teams:
        for member in team:
            if member in seen:
                raise ValueError(f"Wrestler '{member}' cannot appear multiple times in one match")
            seen.add(member)


def _group_matches_by_show(
    events: Sequence[ShowEvent],
    matches: Sequence[Match],
) -> dict[str, list[Match]]:
    grouped: dict[str, list[Match]] = {event.show_event_id: [] for event in events}
    for match in matches:
        grouped.setdefault(match.show_event_id, []).append(match)
    for show_matches in grouped.values():
        show_matches.sort(key=lambda match: match.match_order)
    return grouped


def _locate_match(
    grouped: dict[str, list[Match]],
    show_ids: Sequence[str],
    match_id: str,
) -> tuple[int, int] | None:
    for show_idx, show_id in enumerate(show_ids):
        for match_idx, match in enumerate(grouped.get(show_id, [])):
            if match.match_id == match_id:
                return show_idx, match_idx
    return None


def _flatten_and_renumber(
    grouped: dict[str, list[Match]],
    show_ids: Sequence[str],
) -> list[Match]:
    result: list[Match] = []
    for show_id in show_ids:
        for idx, match in enumerate(grouped.get(show_id, []), start=1):
            result.append(match.model_copy(update={"match_order": idx}))
    return result


def _renumber_matches(events: Sequence[ShowEvent], matches: Sequence[Match]) -> list[Match]:
    grouped = _group_matches_by_show(events, matches)
    show_ids = [event.show_event_id for event in events]
    return _flatten_and_renumber(grouped, show_ids)
