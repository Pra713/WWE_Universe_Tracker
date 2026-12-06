"""Canonical table names and column schemas shared across CSV, Excel, and Google Sheets."""

REFERENCE_TABLES = ("roster", "shows", "match_types", "titles")
OPERATIONAL_TABLES = (
    "show_events",
    "matches",
    "title_adjustments",
    "current_champions",
    "roster_stats",
)
ALL_TABLES = REFERENCE_TABLES + OPERATIONAL_TABLES

TABLE_COLUMNS: dict[str, list[str]] = {
    "roster": [
        "Character",
        "Gender",
        "Team",
        "Team Type",
        "Priority",
        "Play as",
        "Play Against",
        "Familiarity",
        "Tier",
        "Note",
        "Variant",
        "Source",
    ],
    "shows": ["Shows"],
    "match_types": ["match_types"],
    "titles": ["Titles"],
    "show_events": ["Show Event ID", "Show Order", "Show Name", "Date", "Note"],
    "matches": [
        "Match ID",
        "Show Event ID",
        "Match Order",
        "Match Type",
        "Num Teams",
        "Wrestlers Per Team",
        "Teams JSON",
        "Matchup",
        "Reward",
        "Result Status",
        "Winner Team",
        "Winners",
        "Note",
    ],
    "title_adjustments": [
        "Adjustment ID",
        "Title Name",
        "Action",
        "Holders",
        "After Show Event ID",
        "Note",
    ],
    "current_champions": [
        "Title Name",
        "Category",
        "Holders",
        "Status",
        "Won On Show",
        "Defenses",
    ],
    "roster_stats": [
        "Character",
        "Gender",
        "Team",
        "Tier",
        "Wins",
        "Losses",
        "Draws",
        "Matches",
        "Win %",
    ],
}
