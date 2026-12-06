"""Orchestrates recomputation of derived tables (current_champions and roster_stats)."""

from wwe_tracker.models import ChampionRecord, RosterStat
from wwe_tracker.services.stats_service import compute_roster_stats
from wwe_tracker.services.title_service import compute_current_champions
from wwe_tracker.storage.base import BaseRepository


def sync_derived_tables(
    repo: BaseRepository,
) -> tuple[list[ChampionRecord], list[RosterStat]]:
    """Recompute and persist current_champions and roster_stats from source tables."""
    titles = repo.load_titles()
    roster = repo.load_roster()
    show_events = repo.load_show_events()
    matches = repo.load_matches()
    adjustments = repo.load_title_adjustments()

    champions = compute_current_champions(
        titles=titles,
        show_events=show_events,
        matches=matches,
        title_adjustments=adjustments,
    )
    stats = compute_roster_stats(roster=roster, matches=matches)

    repo.save_current_champions(champions)
    repo.save_roster_stats(stats)
    return champions, stats
