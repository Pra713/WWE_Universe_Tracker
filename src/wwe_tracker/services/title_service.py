"""Championship and Money in the Bank chronological computation service."""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field

from wwe_tracker.models import (
    ChampionRecord,
    Match,
    ShowEvent,
    Title,
    TitleAction,
    TitleAdjustment,
)
from wwe_tracker.storage.base import BaseRepository


@dataclass
class _TitleState:
    holders: list[str] = field(default_factory=list)
    won_on_show: str = ""
    defenses: int = 0


def compute_current_champions(
    titles: Sequence[Title],
    show_events: Sequence[ShowEvent],
    matches: Sequence[Match],
    title_adjustments: Sequence[TitleAdjustment],
) -> list[ChampionRecord]:
    """Deterministically replay initial titles, match history, and manual adjustments."""
    ordered_shows = sorted(show_events, key=lambda event: event.show_order)

    matches_by_show: dict[str, list[Match]] = defaultdict(list)
    for match in matches:
        matches_by_show[match.show_event_id].append(match)
    for show_matches in matches_by_show.values():
        show_matches.sort(key=lambda match: match.match_order)

    adjustments_by_after_show: dict[str, list[TitleAdjustment]] = defaultdict(list)
    for adj in title_adjustments:
        adjustments_by_after_show[adj.after_show_event_id].append(adj)

    title_categories = {title.name: title.category for title in titles}
    state: dict[str, _TitleState] = {title.name: _TitleState() for title in titles}

    def apply_adjustment(adj: TitleAdjustment, show_label: str) -> None:
        if adj.title_name not in state:
            return
        if adj.action == "Vacate":
            state[adj.title_name] = _TitleState()
        elif adj.action == "Cash-In":
            label = f"{show_label} (Cash-In)" if show_label else "Initial (Cash-In)"
            state[adj.title_name] = _TitleState(
                holders=list(adj.holders),
                won_on_show=label,
            )
        else:
            state[adj.title_name] = _TitleState(
                holders=list(adj.holders),
                won_on_show=show_label or "Initial",
            )

    # 1. Apply pre-Show #1 initial holders
    for adj in adjustments_by_after_show.get("", []):
        apply_adjustment(adj, "")

    # 2. Replay each show chronologically, followed by any post-show adjustments
    for event in ordered_shows:
        show_label = f"{event.show_name} (#{event.show_order})"
        for match in matches_by_show.get(event.show_event_id, []):
            if (
                match.result_status != "Completed"
                or not match.reward
                or match.reward not in state
            ):
                continue

            winners = match.winning_members
            current_entry = state[match.reward]
            if current_entry.holders and set(winners) == set(current_entry.holders):
                current_entry.defenses += 1
            else:
                state[match.reward] = _TitleState(holders=winners, won_on_show=show_label)

        for adj in adjustments_by_after_show.get(event.show_event_id, []):
            apply_adjustment(adj, show_label)

    records: list[ChampionRecord] = []
    for title in titles:
        entry = state[title.name]
        records.append(
            ChampionRecord(
                title_name=title.name,
                category=title_categories[title.name],
                holders=list(entry.holders),
                won_on_show=entry.won_on_show,
                defenses=entry.defenses,
            )
        )
    return records


def add_title_adjustment(
    repo: BaseRepository,
    title_name: str,
    action: TitleAction,
    holders: Sequence[str] = (),
    after_show_event_id: str | None = None,
    note: str = "",
) -> TitleAdjustment:
    """Append a title adjustment (initial before Show #1 or after the latest/given show)."""
    known_titles = {title.name for title in repo.load_titles()}
    if title_name not in known_titles:
        raise ValueError(f"Unknown title: '{title_name}'")

    show_events = repo.load_show_events()
    if after_show_event_id is None:
        resolved_after = show_events[-1].show_event_id if show_events else ""
    else:
        if after_show_event_id != "" and after_show_event_id not in {
            event.show_event_id for event in show_events
        }:
            raise ValueError(f"Unknown Show Event ID: '{after_show_event_id}'")
        resolved_after = after_show_event_id

    cleaned_holders = [h.strip() for h in holders if h.strip()]
    if action in ("Set", "Cash-In") and not cleaned_holders:
        raise ValueError(f"At least one holder is required for action '{action}'")

    adjustment = TitleAdjustment(
        title_name=title_name,
        action=action,
        holders=cleaned_holders,
        after_show_event_id=resolved_after,
        note=note,
    )
    adjustments = repo.load_title_adjustments()
    adjustments.append(adjustment)
    repo.save_title_adjustments(adjustments)
    sync_current_champions(repo)
    return adjustment


def delete_title_adjustment(repo: BaseRepository, adjustment_id: str) -> None:
    """Remove a manual title adjustment and recompute current champions."""
    adjustments = repo.load_title_adjustments()
    remaining = [adj for adj in adjustments if adj.adjustment_id != adjustment_id]
    if len(remaining) == len(adjustments):
        raise ValueError(f"Adjustment ID '{adjustment_id}' not found")
    repo.save_title_adjustments(remaining)
    sync_current_champions(repo)


def sync_current_champions(repo: BaseRepository) -> list[ChampionRecord]:
    """Recompute and persist the current_champions table from storage."""
    records = compute_current_champions(
        titles=repo.load_titles(),
        show_events=repo.load_show_events(),
        matches=repo.load_matches(),
        title_adjustments=repo.load_title_adjustments(),
    )
    repo.save_current_champions(records)
    return records


def cash_in_mitb(
    repo: BaseRepository,
    mitb_title_name: str,
    target_title_name: str,
    cash_in_holder: str,
    after_show_event_id: str | None = None,
    note: str = "",
) -> tuple[TitleAdjustment, TitleAdjustment]:
    """Record a Money in the Bank cash-in on a championship and vacate the briefcase."""
    cash_in_adj = add_title_adjustment(
        repo=repo,
        title_name=target_title_name,
        action="Cash-In",
        holders=[cash_in_holder],
        after_show_event_id=after_show_event_id,
        note=note or f"Cashed in {mitb_title_name}",
    )
    vacate_adj = add_title_adjustment(
        repo=repo,
        title_name=mitb_title_name,
        action="Vacate",
        holders=[],
        after_show_event_id=cash_in_adj.after_show_event_id,
        note=f"Cashed in on {target_title_name}",
    )
    return cash_in_adj, vacate_adj
