"""Roster win/loss/draw statistics aggregation service."""

from collections.abc import Sequence

from wwe_tracker.models import Match, RosterStat, Wrestler


def compute_roster_stats(
    roster: Sequence[Wrestler],
    matches: Sequence[Match],
) -> list[RosterStat]:
    """Compute Wins, Losses, Draws, Matches, and Win % for every wrestler."""
    counters: dict[str, dict[str, int]] = {
        wrestler.character: {"wins": 0, "losses": 0, "draws": 0} for wrestler in roster
    }
    metadata: dict[str, Wrestler] = {wrestler.character: wrestler for wrestler in roster}

    for match in matches:
        if match.result_status == "Scheduled":
            continue

        participants = _unique_participants(match.teams)
        if not participants:
            continue

        for name in participants:
            if name not in counters:
                counters[name] = {"wins": 0, "losses": 0, "draws": 0}

        if match.result_status == "Draw":
            for name in participants:
                counters[name]["draws"] += 1
            continue

        winning_set = set(match.winning_members)
        for name in participants:
            if name in winning_set:
                counters[name]["wins"] += 1
            else:
                counters[name]["losses"] += 1

    stats: list[RosterStat] = []
    for character, counts in counters.items():
        wins = counts["wins"]
        losses = counts["losses"]
        draws = counts["draws"]
        total = wins + losses + draws
        win_pct = round((wins / total) * 100, 1) if total > 0 else 0.0
        wrestler = metadata.get(character)
        stats.append(
            RosterStat(
                character=character,
                gender=wrestler.gender if wrestler else "",
                team=wrestler.team if wrestler else "",
                tier=wrestler.tier if wrestler else None,
                wins=wins,
                losses=losses,
                draws=draws,
                matches=total,
                win_pct=win_pct,
            )
        )

    stats.sort(key=lambda item: (-item.wins, item.losses, -item.draws, item.character.lower()))
    return stats


def filter_roster_stats(
    stats: Sequence[RosterStat],
    *,
    search: str = "",
    gender: str = "All",
    tier: str = "All",
    team: str = "All",
    active_only: bool = False,
    sort_by: str = "Wins",
) -> list[RosterStat]:
    """Filter and sort RosterStat entries for the Roster Statistics page."""
    query = search.strip().lower()
    filtered: list[RosterStat] = []

    for stat in stats:
        if query and query not in stat.character.lower():
            continue
        if gender != "All" and stat.gender != gender:
            continue
        if tier != "All":
            if tier == "Unranked" and stat.tier is not None:
                continue
            if tier != "Unranked" and str(stat.tier) != tier:
                continue
        if team != "All" and stat.team != team:
            continue
        if active_only and stat.matches == 0:
            continue
        filtered.append(stat)

    if sort_by == "Win %":
        filtered.sort(key=lambda s: (-s.win_pct, -s.wins, -s.matches, s.character.lower()))
    elif sort_by == "Matches":
        filtered.sort(key=lambda s: (-s.matches, -s.wins, s.character.lower()))
    elif sort_by == "Losses":
        filtered.sort(key=lambda s: (-s.losses, s.wins, s.character.lower()))
    elif sort_by == "Name (A-Z)":
        filtered.sort(key=lambda s: s.character.lower())
    else:
        filtered.sort(key=lambda s: (-s.wins, s.losses, -s.draws, s.character.lower()))

    return filtered


def _unique_participants(teams: Sequence[Sequence[str]]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for team in teams:
        for member in team:
            if member and member not in seen:
                seen.add(member)
                ordered.append(member)
    return ordered
