"""Storage repository abstractions and backends."""

from wwe_tracker.storage.base import BaseRepository
from wwe_tracker.storage.gsheets_repo import GoogleSheetsRepository, extract_spreadsheet_id
from wwe_tracker.storage.local_repo import LocalFileRepository
from wwe_tracker.storage.schemas import (
    ALL_TABLES,
    OPERATIONAL_TABLES,
    REFERENCE_TABLES,
    TABLE_COLUMNS,
)

__all__ = [
    "ALL_TABLES",
    "BaseRepository",
    "GoogleSheetsRepository",
    "LocalFileRepository",
    "OPERATIONAL_TABLES",
    "REFERENCE_TABLES",
    "TABLE_COLUMNS",
    "extract_spreadsheet_id",
]
