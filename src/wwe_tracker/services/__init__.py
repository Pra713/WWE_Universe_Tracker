"""Pure business logic services for matches, titles, and statistics."""

from wwe_tracker.services.backup_service import (
    export_universe_csv_zip_bytes,
    export_universe_excel_bytes,
    import_universe_csv_zip_bytes,
    import_universe_excel_bytes,
    reset_universe,
)
from wwe_tracker.services.match_service import (
    add_match,
    delete_match,
    delete_show_event,
    move_match,
    move_match_to_show,
    start_new_show,
    update_match,
)
from wwe_tracker.services.stats_service import compute_roster_stats, filter_roster_stats
from wwe_tracker.services.sync_service import sync_derived_tables
from wwe_tracker.services.title_service import (
    add_title_adjustment,
    cash_in_mitb,
    compute_current_champions,
    delete_title_adjustment,
    sync_current_champions,
)

__all__ = [
    "add_match",
    "add_title_adjustment",
    "cash_in_mitb",
    "compute_current_champions",
    "compute_roster_stats",
    "delete_match",
    "delete_show_event",
    "delete_title_adjustment",
    "export_universe_csv_zip_bytes",
    "export_universe_excel_bytes",
    "filter_roster_stats",
    "import_universe_csv_zip_bytes",
    "import_universe_excel_bytes",
    "move_match",
    "move_match_to_show",
    "reset_universe",
    "start_new_show",
    "sync_current_champions",
    "sync_derived_tables",
    "update_match",
]
